import { z } from '@hono/zod-openapi';
import { Candle } from './assets.ts';
import { AssetSymbol, LiquidationRange, Timestamp } from './primitives.ts';

const LiquidationCluster = z
    .object({
        priceUsd: z.number(),
        distancePct: z.number(),
        intensity: z.number().min(0).max(100),
    })
    .openapi('LiquidationCluster');

export const LiquidationMap = z
    .object({
        symbol: AssetSymbol,
        range: LiquidationRange,
        priceUsd: z.number(),
        candles: z.array(Candle),
        priceMinUsd: z.number(),
        priceStepUsd: z.number(),
        bucketCount: z.int(),
        density: z.string().openapi({
            description:
                'Base64 of one unsigned byte per cell (0-255), column-major: `candles.length` columns of `bucketCount` price buckets, lowest price first.',
        }),
        profile: z.array(z.number()).openapi({
            description:
                'Liquidation density still open after the last candle, per price bucket, 0-100.',
        }),
        longClusters: z.array(LiquidationCluster).openapi({
            description: 'Heaviest long liquidation levels below price, strongest first.',
        }),
        shortClusters: z.array(LiquidationCluster).openapi({
            description: 'Heaviest short liquidation levels above price, strongest first.',
        }),
        updatedAt: Timestamp,
    })
    .openapi('LiquidationMap');
