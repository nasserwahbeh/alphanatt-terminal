import { z } from '@hono/zod-openapi';

/** Base symbol of a tracked asset, for example `BTC`. */
export const AssetSymbol = z
    .string()
    .regex(/^[A-Z0-9]{1,12}$/)
    .openapi({ example: 'BTC' });

/** Underlying with a liquid listed options market. */
export const OptionCurrency = z.enum(['BTC', 'ETH']).openapi('OptionCurrency');

export const CandleInterval = z.enum(['1h', '4h', '1d', '1w']).openapi('CandleInterval');

export const LiquidationRange = z
    .enum(['7d', '14d', '1m', '3m', '6m', '1y'])
    .openapi('LiquidationRange');

/** Calendar day in UTC, `YYYY-MM-DD`. */
export const CalendarDate = z.iso.date().openapi({ example: '2026-12-01' });

/** Instant in UTC, ISO-8601. */
export const Timestamp = z.iso.datetime().openapi({ example: '2026-12-01T00:00:00.000Z' });

/** Unix time in seconds. */
export const UnixSeconds = z.int().openapi({ example: 1796083200 });

/** RFC 9457 problem details. */
export const Problem = z
    .object({
        type: z.string(),
        title: z.string(),
        status: z.int(),
        detail: z.string(),
        instance: z.string(),
    })
    .openapi('Problem');
