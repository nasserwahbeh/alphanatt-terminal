import type { OpenAPIHono } from '@hono/zod-openapi';
import * as contract from '~/contract/routes.ts';
import type { MarketDatabase } from '~/database.ts';
import { SeriesNotReadyError } from '~/errors.ts';
import { computeLiquidationMap } from '~/quant/liquidation-map.ts';
import { assertTrackedAsset } from '~/queries/assets.ts';
import { listCandles } from '~/queries/candles.ts';
import { readHourlyOpenInterest } from '~/queries/derivatives.ts';
import { readCandlesSyncedAt } from '~/queries/sync.ts';
import type { StoredInterval } from '~/schema/index.ts';

const SECONDS_PER_HOUR = 3_600;
const SECONDS_PER_DAY = 86_400;
const MINIMUM_CANDLES = 24;

const RANGES = {
    '7d': { stored: '1h', bucketSeconds: SECONDS_PER_HOUR, limit: 168 },
    '14d': { stored: '1h', bucketSeconds: SECONDS_PER_HOUR, limit: 336 },
    '1m': { stored: '1h', bucketSeconds: 2 * SECONDS_PER_HOUR, limit: 360 },
    '3m': { stored: '1h', bucketSeconds: 6 * SECONDS_PER_HOUR, limit: 360 },
    '6m': { stored: '1h', bucketSeconds: 12 * SECONDS_PER_HOUR, limit: 360 },
    '1y': { stored: '1d', bucketSeconds: SECONDS_PER_DAY, limit: 365 },
} as const satisfies Record<
    string,
    { stored: StoredInterval; bucketSeconds: number; limit: number }
>;

export const registerLiquidationMapRoute = (app: OpenAPIHono, db: MarketDatabase): void => {
    app.openapi(contract.getLiquidationMap, async (ctx) => {
        const { symbol, range } = ctx.req.valid('query');
        const source = RANGES[range];

        await assertTrackedAsset(db, symbol);

        const updatedAt = await readCandlesSyncedAt(db, source.stored);
        const candles = await listCandles(db, { symbol, ...source });
        const first = candles[0];
        const last = candles.at(-1);

        if (!first || !last || candles.length < MINIMUM_CANDLES) {
            throw new SeriesNotReadyError(`${symbol} candles for ${range}`);
        }

        const openInterestByHour = await readHourlyOpenInterest(
            db,
            symbol,
            new Date(first.time * 1000),
        );
        const { density, ...map } = computeLiquidationMap(
            candles.map((candle) => ({
                ...candle,
                openInterestUsd:
                    openInterestByHour.get(candle.time + source.bucketSeconds - SECONDS_PER_HOUR) ??
                    null,
            })),
        );

        return ctx.json(
            {
                symbol,
                range,
                priceUsd: last.close,
                candles,
                ...map,
                density: Buffer.from(density).toString('base64'),
                updatedAt,
            },
            200,
        );
    });
};
