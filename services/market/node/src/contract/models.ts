import { z } from '@hono/zod-openapi';
import { RegimeLabel } from './overview.ts';
import { AssetSymbol, CalendarDate, Timestamp } from './primitives.ts';

const PricedDay = z.object({ date: CalendarDate, priceUsd: z.number() });

export const Seasonality = z
    .object({
        symbol: AssetSymbol,
        years: z.array(
            z.object({
                year: z.int(),
                months: z.array(z.number().nullable()).length(12),
                totalPct: z.number(),
            }),
        ),
        months: z
            .array(
                z.object({
                    meanPct: z.number(),
                    medianPct: z.number(),
                    positiveSharePct: z.number(),
                    sampleCount: z.int().openapi({
                        description:
                            'Complete calendar months averaged. The month in progress is left out.',
                    }),
                }),
            )
            .length(12),
        weekdays: z
            .array(z.object({ meanPct: z.number(), positiveSharePct: z.number() }))
            .length(7)
            .openapi({ description: 'Monday first.' }),
        updatedAt: Timestamp,
    })
    .openapi('Seasonality');

export const MarketRegime = z
    .object({
        signal: z.number().min(-1).max(1),
        label: RegimeLabel,
        components: z.array(
            z.object({
                key: z.string(),
                name: z.string(),
                score: z.number().min(-1).max(1),
                rawValue: z.number(),
            }),
        ),
        history: z.array(PricedDay.extend({ signal: z.number(), label: RegimeLabel })),
        updatedAt: Timestamp,
    })
    .openapi('MarketRegime');

export const MarketBreadth = z
    .object({
        aboveEma50Pct: z.number(),
        aboveSma200Pct: z.number().nullable(),
        aboveEma50Count: z.int(),
        trackedCount: z.int(),
        history: z.array(
            PricedDay.extend({
                aboveEma50Pct: z.number(),
                aboveSma200Pct: z.number().nullable(),
            }),
        ),
        updatedAt: Timestamp,
    })
    .openapi('MarketBreadth');

export const MomentumZone = z
    .enum(['extreme_oversold', 'oversold', 'neutral', 'overbought', 'extreme_overbought'])
    .openapi('MomentumZone');

export const VwapMomentum = z
    .object({
        symbol: AssetSymbol,
        zScore: z.number(),
        zone: MomentumZone,
        vwapUsd: z.number(),
        history: z.array(PricedDay.extend({ vwapUsd: z.number(), zScore: z.number() })),
        updatedAt: Timestamp,
    })
    .openapi('VwapMomentum');

export const MomentumSignal = z.enum(['bullish', 'neutral', 'bearish']).openapi('MomentumSignal');

export const VolatilityAdjustedMomentum = z
    .object({
        symbol: AssetSymbol,
        score: z.number(),
        signal: MomentumSignal,
        signalSince: CalendarDate,
        rangeLowUsd: z.number(),
        rangeHighUsd: z.number(),
        outcomes: z.array(
            z.object({
                signal: MomentumSignal,
                dayCount: z.int(),
                meanForwardReturn21dPct: z.number(),
                meanForwardDrawdown21dPct: z.number(),
            }),
        ),
        history: z.array(
            PricedDay.extend({
                score: z.number(),
                signal: MomentumSignal,
                rangeLowUsd: z.number(),
                rangeHighUsd: z.number(),
            }),
        ),
        updatedAt: Timestamp,
    })
    .openapi('VolatilityAdjustedMomentum');

export const PowerLaw = z
    .object({
        priceUsd: z.number(),
        trendUsd: z.number(),
        percentile: z.number().min(0).max(100),
        exponent: z.number(),
        intercept: z.number(),
        rSquared: z.number(),
        genesisDate: CalendarDate,
        supportMultiplier: z.number(),
        resistanceMultiplier: z.number(),
        history: z.array(PricedDay.extend({ percentile: z.number() })),
        projection: z.array(z.object({ date: CalendarDate, trendUsd: z.number() })),
        updatedAt: Timestamp,
    })
    .openapi('PowerLaw');

export const ValuationLabel = z
    .enum(['undervalued', 'fair', 'overvalued'])
    .openapi('ValuationLabel');

export const DcaValuation = z
    .object({
        priceUsd: z.number(),
        zScore: z.number().min(-4).max(4),
        label: ValuationLabel,
        multiplier: z.number().openapi({
            description: 'Suggested contribution as a multiple of the base amount.',
        }),
        components: z.array(
            z.object({ key: z.string(), name: z.string(), weight: z.number(), zScore: z.number() }),
        ),
        history: z.array(PricedDay.extend({ zScore: z.number() })),
        updatedAt: Timestamp,
    })
    .openapi('DcaValuation');
