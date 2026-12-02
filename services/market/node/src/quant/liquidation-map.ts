import { getAt, clamp, getMean, getQuantile } from './series.ts';

const BUCKET_COUNT = 320;
const PRICE_MARGIN = 0.15;
const BAND_HALF_WIDTH = 3;
const SURVIVING_SHARE = 0.15;
const CONTRAST_EXPONENT = 0.55;
const SATURATION_QUANTILE = 0.995;
const LARGEST_RELATIVE_VOLUME = 5;
const OPEN_INTEREST_SENSITIVITY = 20;
const CLUSTER_LIMIT = 5;
const CLUSTER_SPACING = 2 * BAND_HALF_WIDTH + 1;

/** Share of new positions assumed at each leverage, carried over from the original model. */
const LEVERAGE_WEIGHTS = [
    { leverage: 2, weight: 0.05 },
    { leverage: 3, weight: 0.08 },
    { leverage: 5, weight: 0.15 },
    { leverage: 10, weight: 0.25 },
    { leverage: 15, weight: 0.2 },
    { leverage: 20, weight: 0.25 },
    { leverage: 25, weight: 0.3 },
    { leverage: 50, weight: 0.35 },
    { leverage: 75, weight: 0.2 },
    { leverage: 100, weight: 0.25 },
    { leverage: 125, weight: 0.15 },
].map(({ leverage, weight }) => ({ offset: 1 / leverage, mass: weight * Math.sqrt(leverage) }));

const BAND_WEIGHTS = Array.from({ length: 2 * BAND_HALF_WIDTH + 1 }, (_, index) => ({
    offset: index - BAND_HALF_WIDTH,
    falloff: 1 - (Math.abs(index - BAND_HALF_WIDTH) / (BAND_HALF_WIDTH + 1)) * 0.5,
}));

export interface LiquidationCandle {
    open: number;
    high: number;
    low: number;
    close: number;
    volumeUsd: number;
    /** Open interest when the candle closed, where it was sampled. */
    openInterestUsd: number | null;
}

export interface LiquidationCluster {
    priceUsd: number;
    distancePct: number;
    intensity: number;
}

export interface LiquidationMapResult {
    priceMinUsd: number;
    priceStepUsd: number;
    bucketCount: number;
    /** One byte per cell, a column of `bucketCount` prices per candle. */
    density: Uint8Array;
    profile: number[];
    longClusters: LiquidationCluster[];
    shortClusters: LiquidationCluster[];
}

/** Volume relative to the window's mean, scaled up when open interest grew during the candle. */
const getPositionWeights = (candles: readonly LiquidationCandle[]): number[] => {
    const meanVolume = getMean(candles.map(({ volumeUsd }) => volumeUsd)) || 1;

    return candles.map(({ volumeUsd, openInterestUsd }, index) => {
        const relativeVolume = Math.min(volumeUsd / meanVolume, LARGEST_RELATIVE_VOLUME);
        const previousOpenInterest = candles[index - 1]?.openInterestUsd;

        if (!openInterestUsd || !previousOpenInterest) {
            return relativeVolume;
        }

        const growth = openInterestUsd / previousOpenInterest - 1;

        return relativeVolume * clamp(1 + growth * OPEN_INTEREST_SENSITIVITY, 0.25, 4);
    });
};

const findClusters = (
    levels: Float64Array,
    priceUsd: number,
    getPrice: (bucket: number) => number,
    isCandidate: (bucketPrice: number) => boolean,
): LiquidationCluster[] => {
    const peak = levels.reduce((highest, value) => Math.max(highest, value), 0);

    if (peak === 0) {
        return [];
    }

    return Array.from(levels, (value, bucket) => ({ value, bucket }))
        .filter(
            ({ value, bucket }) =>
                value > 0 &&
                isCandidate(getPrice(bucket)) &&
                value >= (levels[bucket - 1] ?? 0) &&
                value >= (levels[bucket + 1] ?? 0),
        )
        .sort((left, right) => right.value - left.value)
        .reduce<{ value: number; bucket: number }[]>(
            (selected, candidate) =>
                selected.length < CLUSTER_LIMIT &&
                selected.every(
                    ({ bucket }) => Math.abs(bucket - candidate.bucket) >= CLUSTER_SPACING,
                )
                    ? [...selected, candidate]
                    : selected,
            [],
        )
        .map(({ value, bucket }) => ({
            priceUsd: getPrice(bucket),
            distancePct: (getPrice(bucket) / priceUsd - 1) * 100,
            intensity: (value / peak) * 100,
        }));
};

const encodeDensity = (density: Float64Array): Uint8Array => {
    const contrasted = density.map((value) => value ** CONTRAST_EXPONENT);
    const saturation = getQuantile(contrasted.toSorted(), SATURATION_QUANTILE) || 1;

    return Uint8Array.from(contrasted, (value) =>
        Math.round(Math.min(value / saturation, 1) * 255),
    );
};

/**
 * Places the liquidation prices of positions opened in each candle on a price grid and carries
 * them forward until price trades through them. It is a model of where leverage sits, not a feed
 * of actual positions.
 */
export const computeLiquidationMap = (
    candles: readonly LiquidationCandle[],
): LiquidationMapResult => {
    const priceMinUsd = Math.min(...candles.map(({ low }) => low)) * (1 - PRICE_MARGIN);
    const priceMaxUsd = Math.max(...candles.map(({ high }) => high)) * (1 + PRICE_MARGIN);
    const priceStepUsd = (priceMaxUsd - priceMinUsd) / (BUCKET_COUNT - 1);
    const getPrice = (bucket: number): number => priceMinUsd + bucket * priceStepUsd;
    const weights = getPositionWeights(candles);
    const longLevels = new Float64Array(BUCKET_COUNT);
    const shortLevels = new Float64Array(BUCKET_COUNT);
    const density = new Float64Array(BUCKET_COUNT * candles.length);

    const addLevel = (levels: Float64Array, levelPrice: number, mass: number) => {
        const center = Math.round((levelPrice - priceMinUsd) / priceStepUsd);

        for (const { offset, falloff } of BAND_WEIGHTS) {
            const bucket = center + offset;

            if (bucket >= 0 && bucket < BUCKET_COUNT) {
                levels[bucket] = getAt(levels, bucket) + mass * falloff;
            }
        }
    };

    for (const [column, { open, high, low, close }] of candles.entries()) {
        const entry = (open + close) / 2;

        for (let bucket = 0; bucket < BUCKET_COUNT; bucket += 1) {
            const bucketPrice = getPrice(bucket);

            if (low <= bucketPrice) {
                longLevels[bucket] = getAt(longLevels, bucket) * SURVIVING_SHARE;
            }

            if (high >= bucketPrice) {
                shortLevels[bucket] = getAt(shortLevels, bucket) * SURVIVING_SHARE;
            }
        }

        for (const { offset, mass } of LEVERAGE_WEIGHTS) {
            const weightedMass = mass * getAt(weights, column);

            addLevel(longLevels, entry * (1 - offset), weightedMass);
            addLevel(shortLevels, entry * (1 + offset), weightedMass);
        }

        for (let bucket = 0; bucket < BUCKET_COUNT; bucket += 1) {
            density[column * BUCKET_COUNT + bucket] =
                getAt(longLevels, bucket) + getAt(shortLevels, bucket);
        }
    }

    const priceUsd = candles.at(-1)?.close ?? Number.NaN;
    const openLevels = longLevels.map((value, bucket) =>
        getPrice(bucket) < priceUsd ? value : getAt(shortLevels, bucket),
    );
    const peak = openLevels.reduce((highest, value) => Math.max(highest, value), 0) || 1;

    return {
        priceMinUsd,
        priceStepUsd,
        bucketCount: BUCKET_COUNT,
        density: encodeDensity(density),
        profile: Array.from(openLevels, (value) => (value / peak) * 100),
        longClusters: findClusters(openLevels, priceUsd, getPrice, (level) => level < priceUsd),
        shortClusters: findClusters(openLevels, priceUsd, getPrice, (level) => level >= priceUsd),
    };
};
