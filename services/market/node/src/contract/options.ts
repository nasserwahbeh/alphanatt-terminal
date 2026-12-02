import { z } from '@hono/zod-openapi';
import { CalendarDate, OptionCurrency, Timestamp } from './primitives.ts';

const ExpiryVolatility = z
    .object({
        expiry: CalendarDate,
        daysToExpiry: z.number(),
        atmIvPct: z.number(),
        skew25dPct: z.number().nullable().openapi({
            description: 'Implied volatility of the 25-delta put minus the 25-delta call.',
        }),
        openInterestUsd: z.number(),
    })
    .openapi('ExpiryVolatility');

export const VolatilitySurface = z
    .object({
        currency: OptionCurrency,
        spotUsd: z.number(),
        expiries: z.array(ExpiryVolatility),
        moneynessPct: z.array(z.number()).openapi({
            description: 'Strike distance from spot for each surface row, lowest first.',
        }),
        ivPct: z.array(z.array(z.number().nullable())).openapi({
            description: 'Mark implied volatility, `[moneyness][expiry]`. Null where unlisted.',
        }),
        volatilityIndex: z.array(z.object({ date: CalendarDate, value: z.number() })),
        realizedVolatility30d: z.array(z.object({ date: CalendarDate, value: z.number() })),
        updatedAt: Timestamp,
    })
    .openapi('VolatilitySurface');

const StrikeGamma = z
    .object({
        strikeUsd: z.number(),
        callGammaUsd: z.number(),
        putGammaUsd: z.number(),
        netGammaUsd: z.number(),
        callOpenInterest: z.number(),
        putOpenInterest: z.number(),
    })
    .openapi('StrikeGamma');

export const GammaExposure = z
    .object({
        currency: OptionCurrency,
        spotUsd: z.number(),
        netGammaUsd: z.number().openapi({
            description:
                'Dealer gamma for a 1% move, assuming dealers are long calls and short puts.',
        }),
        gammaFlipUsd: z.number().nullable(),
        callWallUsd: z.number().nullable(),
        putWallUsd: z.number().nullable(),
        strikes: z.array(StrikeGamma),
        expiries: z.array(z.object({ expiry: CalendarDate, netGammaUsd: z.number() })),
        matrix: z.array(z.array(z.number())).openapi({
            description: 'Net gamma per 1% move, `[strike][expiry]`.',
        }),
        updatedAt: Timestamp,
    })
    .openapi('GammaExposure');
