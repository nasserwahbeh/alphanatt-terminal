import { z } from '@hono/zod-openapi';
import { AssetSymbol, CandleInterval, Timestamp, UnixSeconds } from './primitives.ts';

export const Asset = z
    .object({
        symbol: AssetSymbol,
        name: z.string(),
        rank: z.int(),
        priceUsd: z.number(),
        change1hPct: z.number().nullable(),
        change24hPct: z.number().nullable(),
        change7dPct: z.number().nullable(),
        volume24hUsd: z.number(),
        marketCapUsd: z.number(),
        openInterestUsd: z.number().nullable().openapi({
            description: 'Perpetual open interest summed across the sampled venues.',
        }),
        openInterestChange24hPct: z.number().nullable(),
        fundingRate8hPct: z.number().nullable().openapi({
            description: 'Open-interest-weighted funding, normalised to eight hours.',
        }),
        sparkline7d: z.array(z.number()).openapi({
            description: 'Four-hourly closes over the last seven days, oldest first.',
        }),
    })
    .openapi('Asset');

export const AssetList = z
    .object({ assets: z.array(Asset), updatedAt: Timestamp })
    .openapi('AssetList');

export const Candle = z
    .object({
        time: UnixSeconds,
        open: z.number(),
        high: z.number(),
        low: z.number(),
        close: z.number(),
        volumeUsd: z.number(),
    })
    .openapi('Candle');

export const CandlePage = z
    .object({
        symbol: AssetSymbol,
        interval: CandleInterval,
        candles: z.array(Candle).openapi({ description: 'Oldest first.' }),
        nextCursor: z.string().nullable().openapi({
            description: 'Pass as `cursor` to read the page of older candles.',
        }),
    })
    .openapi('CandlePage');
