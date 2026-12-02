import type { DailySeries } from './series.ts';
import {
    clamp,
    getCorrelation,
    getDifferences,
    getExponentialMeans,
    fitLine,
    getLogReturns,
    getMean,
    getStandardDeviation,
    sum,
    roundToSignificant,
    getTrueRanges,
    getAt,
    getVariance,
} from './series.ts';

const WARMUP_DAYS = 100;
const NORMALISATION_DAYS = 252;
const MINIMUM_NORMALISATION_DAYS = 10;
const TREND_THRESHOLD = 0.25;
const REVERSION_THRESHOLD = -0.25;
const LONGEST_HALF_LIFE = 200;

const ADX_SPAN = 14;
const VARIANCE_RATIO_HORIZON = 10;
const MACD_FAST_SPAN = 12;
const MACD_SLOW_SPAN = 26;
const CORRELATION_DAYS = 50;
const EFFICIENCY_DAYS = 20;
const FRACTAL_DAYS = 30;
const AUTOCORRELATION_DAYS = 51;
const TREND_DAYS = 50;
const MOMENTUM_DAYS = 20;

export type RegimeLabel = 'trending' | 'neutral' | 'mean_reverting';

export interface RegimeComponent {
    key: string;
    name: string;
    score: number;
    rawValue: number;
}

export interface RegimeDay {
    date: string;
    priceUsd: number;
    signal: number;
    label: RegimeLabel;
}

export interface RegimeResult {
    components: RegimeComponent[];
    history: RegimeDay[];
}

interface ComponentDefinition {
    key: string;
    name: string;
    /** `-1` when a high reading means mean reversion. */
    direction: 1 | -1;
    values: number[];
}

/** Average directional index: strength of directional movement, 0-100. */
export const getDirectionalIndex = (series: DailySeries): number[] => {
    const ranges = getExponentialMeans(getTrueRanges(series).slice(1), ADX_SPAN);
    const upMoves = getDifferences(series.highs);
    const downMoves = getDifferences(series.lows).map((move) => -move);
    const plusMoves = getExponentialMeans(
        upMoves.map((move, index) => (move > getAt(downMoves, index) && move > 0 ? move : 0)),
        ADX_SPAN,
    );
    const minusMoves = getExponentialMeans(
        downMoves.map((move, index) => (move > getAt(upMoves, index) && move > 0 ? move : 0)),
        ADX_SPAN,
    );
    const directional = ranges.map((range, index) => {
        const plus = range > 0 ? getAt(plusMoves, index) / range : 0;
        const minus = range > 0 ? getAt(minusMoves, index) / range : 0;

        return plus + minus > 0 ? (100 * Math.abs(plus - minus)) / (plus + minus) : 0;
    });

    return [Number.NaN, ...getExponentialMeans(directional, ADX_SPAN)];
};

/** Rescaled-range estimate. Above 0.5 returns persist, below they reverse. */
export const getHurstExponent = (closes: readonly number[]): number => {
    const returns = getLogReturns(closes);
    const deviation = getStandardDeviation(returns, 1);
    const center = getMean(returns);
    const path = returns.reduce(
        (walk, value) => {
            const level = walk.level + value - center;

            return {
                level,
                high: Math.max(walk.high, level),
                low: Math.min(walk.low, level),
            };
        },
        { level: 0, high: Number.NEGATIVE_INFINITY, low: Number.POSITIVE_INFINITY },
    );
    const range = path.high - path.low;

    if (deviation === 0 || range === 0) {
        return 0.5;
    }

    return clamp(Math.log(range / deviation) / Math.log(returns.length), 0, 1);
};

/** Variance of multi-day returns over the variance a random walk would give them. */
export const getVarianceRatio = (closes: readonly number[]): number => {
    const returns = getLogReturns(closes);
    const blockCount = Math.floor(returns.length / VARIANCE_RATIO_HORIZON);
    const blocks = Array.from({ length: blockCount }, (_, index) =>
        sum(returns.slice(index * VARIANCE_RATIO_HORIZON, (index + 1) * VARIANCE_RATIO_HORIZON)),
    );
    const dailyVariance = getVariance(returns, 0);

    if (dailyVariance === 0) {
        return 1;
    }

    return clamp(getVariance(blocks, 0) / (VARIANCE_RATIO_HORIZON * dailyVariance), 0.2, 3);
};

/** Days for an Ornstein-Uhlenbeck process fitted to price to close half its gap to the mean. */
export const getHalfLife = (closes: readonly number[]): number => {
    const { slope } = fitLine(closes.slice(0, -1), getDifferences(closes));

    if (!(slope < 0)) {
        return LONGEST_HALF_LIFE;
    }

    return clamp(-Math.LN2 / slope, 1, LONGEST_HALF_LIFE);
};

/** Kaufman efficiency: net move over distance travelled. */
export const getEfficiencyRatio = (closes: readonly number[]): number => {
    const distance = sum(getDifferences(closes).map((step) => Math.abs(step)));

    return distance === 0
        ? 0.5
        : Math.abs(getAt(closes, closes.length - 1) - getAt(closes, 0)) / distance;
};

/** Sevcik fractal dimension. 1 is a line, 2 fills the plane. */
export const getFractalDimension = (closes: readonly number[]): number => {
    const low = Math.min(...closes);
    const range = Math.max(...closes) - low;

    if (range === 0) {
        return 1.5;
    }

    const pathLength = sum(getDifferences(closes).map((step) => Math.abs(step / range)));

    return clamp(1 + Math.log(pathLength) / Math.log(2 * (closes.length - 1)), 1, 2);
};

const getAutocorrelation = (closes: readonly number[]): number => {
    const returns = getLogReturns(closes);

    return getCorrelation(returns.slice(0, -1), returns.slice(1));
};

const getTrendStrength = (closes: readonly number[]): number =>
    fitLine(
        closes.map((_, index) => index),
        closes,
    ).rSquared;

const getAbsoluteMomentum = (closes: readonly number[]): number =>
    Math.abs(getAt(closes, closes.length - 1) / getAt(closes, 0) - 1) * 100;

const mapWindows = (
    closes: readonly number[],
    size: number,
    measure: (trailing: readonly number[]) => number,
): number[] =>
    closes.map((_, index) =>
        index + 1 < size ? Number.NaN : measure(closes.slice(index + 1 - size, index + 1)),
    );

const getMomentumCorrelation = (closes: readonly number[]): number[] => {
    const slow = getExponentialMeans(closes, MACD_SLOW_SPAN);
    const divergence = getExponentialMeans(closes, MACD_FAST_SPAN).map(
        (value, index) => value - getAt(slow, index),
    );

    return closes.map((_, index) =>
        index + 1 < CORRELATION_DAYS
            ? Number.NaN
            : getCorrelation(
                  closes.slice(index + 1 - CORRELATION_DAYS, index + 1),
                  divergence.slice(index + 1 - CORRELATION_DAYS, index + 1),
              ),
    );
};

const getComponentDefinitions = (series: DailySeries): ComponentDefinition[] => {
    const { closes } = series;

    return [
        { key: 'adx', name: 'ADX', direction: 1, values: getDirectionalIndex(series) },
        {
            key: 'hurst',
            name: 'Hurst exponent',
            direction: 1,
            values: mapWindows(closes, WARMUP_DAYS, getHurstExponent),
        },
        {
            key: 'variance_ratio',
            name: 'Variance ratio',
            direction: 1,
            values: mapWindows(closes, WARMUP_DAYS + 1, getVarianceRatio),
        },
        {
            key: 'half_life',
            name: 'Half-life',
            direction: 1,
            values: mapWindows(closes, WARMUP_DAYS, getHalfLife),
        },
        {
            key: 'momentum_correlation',
            name: 'Momentum correlation',
            direction: 1,
            values: getMomentumCorrelation(closes),
        },
        {
            key: 'efficiency_ratio',
            name: 'Efficiency ratio',
            direction: 1,
            values: mapWindows(closes, EFFICIENCY_DAYS, getEfficiencyRatio),
        },
        {
            key: 'fractal_dimension',
            name: 'Fractal dimension',
            direction: -1,
            values: mapWindows(closes, FRACTAL_DAYS, getFractalDimension),
        },
        {
            key: 'autocorrelation',
            name: 'Autocorrelation',
            direction: 1,
            values: mapWindows(closes, AUTOCORRELATION_DAYS, getAutocorrelation),
        },
        {
            key: 'trend_strength',
            name: 'Trend strength',
            direction: 1,
            values: mapWindows(closes, TREND_DAYS, getTrendStrength),
        },
        {
            key: 'price_momentum',
            name: 'Price momentum',
            direction: 1,
            values: mapWindows(closes, MOMENTUM_DAYS, getAbsoluteMomentum),
        },
    ];
};

const scoreLatest = (trailing: readonly number[]): number => {
    if (trailing.length < MINIMUM_NORMALISATION_DAYS) {
        return 0;
    }

    const deviation = getStandardDeviation(trailing, 0);

    if (deviation === 0) {
        return 0;
    }

    return clamp((getAt(trailing, trailing.length - 1) - getMean(trailing)) / deviation, -2, 2) / 2;
};

/** Classifies an aggregate signal in [-1, 1]. */
export const labelRegime = (signal: number): RegimeLabel => {
    if (signal > TREND_THRESHOLD) {
        return 'trending';
    }

    return signal < REVERSION_THRESHOLD ? 'mean_reverting' : 'neutral';
};

/**
 * Averages ten trend-versus-reversion statistics, each scored against its own trailing year,
 * into one signal per day. Only past values enter a day's score.
 */
export const computeMarketRegime = (series: DailySeries): RegimeResult => {
    const scored = getComponentDefinitions(series).map(({ key, name, direction, values }) => {
        const observed = values.slice(WARMUP_DAYS);

        return {
            key,
            name,
            observed,
            scores: observed.map(
                (_, index) =>
                    direction *
                    scoreLatest(
                        observed.slice(Math.max(0, index + 1 - NORMALISATION_DAYS), index + 1),
                    ),
            ),
        };
    });
    const history = series.dates.slice(WARMUP_DAYS).map((date, index) => {
        const signal = roundToSignificant(
            getMean(scored.map(({ scores }) => getAt(scores, index))),
        );

        return {
            date,
            priceUsd: getAt(series.closes, index + WARMUP_DAYS),
            signal,
            label: labelRegime(signal),
        };
    });

    return {
        history,
        components: scored.map(({ key, name, observed, scores }) => ({
            key,
            name,
            score: getAt(scores, scores.length - 1),
            rawValue: getAt(observed, observed.length - 1),
        })),
    };
};
