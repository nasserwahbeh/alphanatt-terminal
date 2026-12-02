import type { DcaValuation, MarketRegime, VolatilityAdjustedMomentum } from '@alphanatt/market-sdk';

export const REGIME_NAMES: Record<MarketRegime['label'], string> = {
    trending: 'Trending',
    neutral: 'Neutral',
    mean_reverting: 'Mean reverting',
};

export const SIGNAL_NAMES: Record<VolatilityAdjustedMomentum['signal'], string> = {
    bullish: 'Bullish',
    neutral: 'Neutral',
    bearish: 'Bearish',
};

export const VALUATION_NAMES: Record<DcaValuation['label'], string> = {
    undervalued: 'Undervalued',
    fair: 'Fair',
    overvalued: 'Overvalued',
};
