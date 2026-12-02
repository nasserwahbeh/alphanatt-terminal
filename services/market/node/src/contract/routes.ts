import { createRoute, z } from '@hono/zod-openapi';
import { AssetList, CandlePage } from './assets.ts';
import { LiquidationMap } from './liquidation-map.ts';
import {
    DcaValuation,
    MarketBreadth,
    MarketRegime,
    PowerLaw,
    Seasonality,
    VolatilityAdjustedMomentum,
    VwapMomentum,
} from './models.ts';
import { GammaExposure, VolatilitySurface } from './options.ts';
import { Overview } from './overview.ts';
import {
    AssetSymbol,
    CandleInterval,
    LiquidationRange,
    OptionCurrency,
    Problem,
} from './primitives.ts';

const describeProblem = (description: string) => ({
    description,
    content: { 'application/problem+json': { schema: Problem } },
});

const describeResponses = <Schema extends z.ZodType>(schema: Schema, description: string) => ({
    200: { description, content: { 'application/json': { schema } } },
    404: describeProblem('The asset or series is not tracked.'),
    422: describeProblem('A parameter failed validation.'),
    503: describeProblem('The series has not finished its first sync.'),
});

const SymbolQuery = z.object({ symbol: AssetSymbol.default('BTC') });
const CurrencyQuery = z.object({ currency: OptionCurrency.default('BTC') });

export const getOverview = createRoute({
    method: 'get',
    path: '/v1/overview',
    operationId: 'getOverview',
    responses: describeResponses(Overview, 'Market-wide headline readings.'),
});

export const listAssets = createRoute({
    method: 'get',
    path: '/v1/assets',
    operationId: 'listAssets',
    responses: describeResponses(AssetList, 'Every tracked asset ordered by market cap.'),
});

export const listCandles = createRoute({
    method: 'get',
    path: '/v1/assets/{symbol}/candles',
    operationId: 'listCandles',
    request: {
        params: z.object({ symbol: AssetSymbol }),
        query: z.object({
            interval: CandleInterval.default('1d'),
            limit: z.coerce.number().int().min(1).max(1000).default(500),
            cursor: z.string().max(256).optional(),
        }),
    },
    responses: describeResponses(CandlePage, 'One page of candles.'),
});

export const getLiquidationMap = createRoute({
    method: 'get',
    path: '/v1/liquidation-map',
    operationId: 'getLiquidationMap',
    request: { query: SymbolQuery.extend({ range: LiquidationRange.default('14d') }) },
    responses: describeResponses(LiquidationMap, 'Modelled liquidation density by price and time.'),
});

export const getVolatilitySurface = createRoute({
    method: 'get',
    path: '/v1/volatility-surface',
    operationId: 'getVolatilitySurface',
    request: { query: CurrencyQuery },
    responses: describeResponses(VolatilitySurface, 'Listed implied volatility by strike, expiry.'),
});

export const getGammaExposure = createRoute({
    method: 'get',
    path: '/v1/gamma-exposure',
    operationId: 'getGammaExposure',
    request: { query: CurrencyQuery },
    responses: describeResponses(GammaExposure, 'Dealer gamma exposure by strike and expiry.'),
});

export const getSeasonality = createRoute({
    method: 'get',
    path: '/v1/seasonality',
    operationId: 'getSeasonality',
    request: { query: SymbolQuery },
    responses: describeResponses(Seasonality, 'Monthly and weekday return distribution.'),
});

export const getMarketRegime = createRoute({
    method: 'get',
    path: '/v1/market-regime',
    operationId: 'getMarketRegime',
    responses: describeResponses(MarketRegime, 'Trending versus mean-reverting classification.'),
});

export const getMarketBreadth = createRoute({
    method: 'get',
    path: '/v1/market-breadth',
    operationId: 'getMarketBreadth',
    responses: describeResponses(MarketBreadth, 'Share of assets above their moving averages.'),
});

export const getVwapMomentum = createRoute({
    method: 'get',
    path: '/v1/vwap-momentum',
    operationId: 'getVwapMomentum',
    request: { query: SymbolQuery },
    responses: describeResponses(VwapMomentum, 'Price deviation from its rolling VWAP.'),
});

export const getVolatilityAdjustedMomentum = createRoute({
    method: 'get',
    path: '/v1/volatility-adjusted-momentum',
    operationId: 'getVolatilityAdjustedMomentum',
    request: { query: SymbolQuery },
    responses: describeResponses(VolatilityAdjustedMomentum, 'Risk-adjusted momentum signal.'),
});

export const getPowerLaw = createRoute({
    method: 'get',
    path: '/v1/power-law',
    operationId: 'getPowerLaw',
    responses: describeResponses(PowerLaw, 'Bitcoin log-log regression and deviation.'),
});

export const getDcaValuation = createRoute({
    method: 'get',
    path: '/v1/dca-valuation',
    operationId: 'getDcaValuation',
    responses: describeResponses(DcaValuation, 'Bitcoin valuation z-score for accumulation.'),
});
