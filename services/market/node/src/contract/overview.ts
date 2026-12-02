import { z } from '@hono/zod-openapi';
import { CalendarDate, Timestamp } from './primitives.ts';

const Reading = z.object({ date: CalendarDate, value: z.number() });

export const RegimeLabel = z.enum(['trending', 'neutral', 'mean_reverting']).openapi('RegimeLabel');

export const Overview = z
    .object({
        marketCapUsd: z.number(),
        marketCapChange24hPct: z.number(),
        volume24hUsd: z.number(),
        btcDominancePct: z.number(),
        openInterestUsd: z.number().nullable(),
        openInterestChange24hPct: z.number().nullable(),
        sentiment: z
            .object({
                value: z.int().min(0).max(100),
                classification: z.string(),
                history: z.array(Reading),
            })
            .nullable(),
        btcVolatilityIndex: z
            .object({
                value: z.number(),
                change24h: z.number().nullable(),
                history: z.array(Reading),
            })
            .nullable(),
        breadth: z
            .object({
                aboveEma50Pct: z.number(),
                trackedCount: z.int(),
                history: z.array(Reading),
            })
            .nullable(),
        regime: z
            .object({ signal: z.number(), label: RegimeLabel, history: z.array(Reading) })
            .nullable(),
        updatedAt: Timestamp,
    })
    .openapi('Overview');
