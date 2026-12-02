import type {
    AssetList,
    CandlePage,
    DcaValuation,
    GammaExposure,
    LiquidationMap,
    MarketBreadth,
    MarketRegime,
    PowerLaw,
    Seasonality,
    VolatilityAdjustedMomentum,
    VolatilitySurface,
    VwapMomentum,
} from '@alphanatt/market-sdk';
import {
    formatCompactUsd,
    formatOrdinal,
    formatPct,
    formatPrice,
    formatSigned,
    formatSignedPct,
} from '~/format';
import { REGIME_NAMES, SIGNAL_NAMES, VALUATION_NAMES } from '../model-names';

const PREVIEW_DAYS = 90;
const PROFILE_CELLS = 80;
const SURFACE_ROW_STEP = 4;

/** Small picture of a chart's latest state. */
export type Miniature =
    | { kind: 'line'; values: number[]; isDirectional: boolean }
    | { kind: 'density'; values: number[]; markerShare: number }
    | { kind: 'grid'; rows: (number | null)[][] }
    | { kind: 'signed'; values: (number | null)[]; currentIndex: number | null };

export interface BoardPreview {
    reading: string;
    detail: string;
    miniature: Miniature;
}

const drawLine = (values: number[], isDirectional = false): Miniature => ({
    kind: 'line',
    values,
    isDirectional,
});

const averageInto = (values: readonly number[], count: number): number[] => {
    const size = values.length / count;

    return Array.from({ length: count }, (_cell, position) => {
        const slice = values.slice(
            Math.floor(position * size),
            Math.max(Math.floor(position * size) + 1, Math.floor((position + 1) * size)),
        );

        return slice.reduce((sum, value) => sum + value, 0) / slice.length;
    });
};

export const previewPrice = (candlePage: CandlePage, assetList: AssetList): BoardPreview => {
    const asset = assetList.assets.find((candidate) => candidate.symbol === candlePage.symbol);

    return {
        reading: formatPrice(asset?.priceUsd ?? candlePage.candles.at(-1)?.close ?? null),
        detail: `Bitcoin, ${formatSignedPct(asset?.change24hPct ?? null)} today`,
        miniature: drawLine(
            candlePage.candles.map((candle) => candle.close),
            true,
        ),
    };
};

export const previewLiquidation = (map: LiquidationMap): BoardPreview => {
    const [heaviest] = [...map.longClusters, ...map.shortClusters].sort(
        (left, right) => right.intensity - left.intensity,
    );
    const spanUsd = map.priceStepUsd * (map.bucketCount - 1);

    return {
        reading: formatPrice(heaviest?.priceUsd ?? null),
        detail: `Heaviest level, ${formatSignedPct(heaviest?.distancePct ?? null)} from price`,
        miniature: {
            kind: 'density',
            values: averageInto(map.profile, PROFILE_CELLS),
            markerShare: (map.priceUsd - map.priceMinUsd) / spanUsd,
        },
    };
};

export const previewVolatility = (surface: VolatilitySurface): BoardPreview => ({
    reading: formatPct(surface.volatilityIndex.at(-1)?.value ?? null),
    detail: `Realised ${formatPct(surface.realizedVolatility30d.at(-1)?.value ?? null)}`,
    miniature: {
        kind: 'grid',
        rows: surface.ivPct.filter((_row, row) => row % SURFACE_ROW_STEP === 0).toReversed(),
    },
});

export const previewGamma = (exposure: GammaExposure): BoardPreview => ({
    reading: formatCompactUsd(exposure.netGammaUsd),
    detail: exposure.netGammaUsd >= 0 ? 'Hedging dampens moves' : 'Hedging amplifies moves',
    miniature: {
        kind: 'signed',
        values: exposure.strikes.map((strike) => strike.netGammaUsd),
        currentIndex: null,
    },
});

export const previewRegime = (regime: MarketRegime): BoardPreview => ({
    reading: REGIME_NAMES[regime.label],
    detail: `Signal ${formatSigned(regime.signal)}`,
    miniature: drawLine(regime.history.slice(-PREVIEW_DAYS).map((day) => day.signal)),
});

export const previewBreadth = (breadth: MarketBreadth): BoardPreview => ({
    reading: formatPct(breadth.aboveEma50Pct, 0),
    detail: `${breadth.aboveEma50Count} of ${breadth.trackedCount} above 50 day average`,
    miniature: drawLine(breadth.history.slice(-PREVIEW_DAYS).map((day) => day.aboveEma50Pct)),
});

export const previewMomentum = (momentum: VolatilityAdjustedMomentum): BoardPreview => ({
    reading: SIGNAL_NAMES[momentum.signal],
    detail: `Score ${formatSigned(momentum.score)}`,
    miniature: drawLine(momentum.history.slice(-PREVIEW_DAYS).map((day) => day.score)),
});

export const previewVwap = (momentum: VwapMomentum): BoardPreview => ({
    reading: formatSigned(momentum.zScore),
    detail: `155 day VWAP ${formatPrice(momentum.vwapUsd)}`,
    miniature: drawLine(momentum.history.slice(-PREVIEW_DAYS).map((day) => day.zScore)),
});

export const previewSeasonality = (seasonality: Seasonality): BoardPreview => {
    const updatedAt = new Date(seasonality.updatedAt);
    const month = updatedAt.getUTCMonth();

    return {
        reading: formatSignedPct(seasonality.months[month]?.medianPct ?? null),
        detail: `Median ${updatedAt.toLocaleString('en-US', { month: 'long', timeZone: 'UTC' })}`,
        miniature: {
            kind: 'signed',
            values: seasonality.months.map((stats) => stats.medianPct),
            currentIndex: month,
        },
    };
};

export const previewPowerLaw = (model: PowerLaw): BoardPreview => ({
    reading: `${formatOrdinal(Math.round(model.percentile))} percentile`,
    detail: `${formatSignedPct((model.priceUsd / model.trendUsd - 1) * 100)} from trend`,
    miniature: drawLine(model.history.map((day) => day.percentile)),
});

export const previewValuation = (valuation: DcaValuation): BoardPreview => ({
    reading: VALUATION_NAMES[valuation.label],
    detail: `Buy ${valuation.multiplier.toFixed(2)}x the usual amount`,
    miniature: drawLine(valuation.history.slice(-PREVIEW_DAYS).map((day) => day.zScore)),
});
