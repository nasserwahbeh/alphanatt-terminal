import type { OpenAPIHono } from '@hono/zod-openapi';
import * as contract from '~/contract/routes.ts';
import type { MarketDatabase } from '~/database.ts';
import { SeriesNotReadyError } from '~/errors.ts';
import { assertTrackedAsset, listActiveAssets } from '~/queries/assets.ts';
import { readCandlePage } from '~/queries/candles.ts';
import { getOpenInterestChangePct, readDerivativesSummaries } from '~/queries/derivatives.ts';

export const registerAssetRoutes = (app: OpenAPIHono, db: MarketDatabase): void => {
    app.openapi(contract.listAssets, async (ctx) => {
        const [assets, derivatives] = await Promise.all([
            listActiveAssets(db),
            readDerivativesSummaries(db),
        ]);

        if (assets.length === 0) {
            throw new SeriesNotReadyError('The asset universe');
        }

        return ctx.json(
            {
                assets: assets.map((asset) => {
                    const summary = derivatives.get(asset.symbol);

                    return {
                        symbol: asset.symbol,
                        name: asset.name,
                        rank: asset.rank,
                        priceUsd: asset.priceUsd,
                        change1hPct: asset.change1hPct,
                        change24hPct: asset.change24hPct,
                        change7dPct: asset.change7dPct,
                        volume24hUsd: asset.volume24hUsd,
                        marketCapUsd: asset.priceUsd * asset.circulatingSupply,
                        openInterestUsd: summary?.openInterestUsd ?? null,
                        openInterestChange24hPct: getOpenInterestChangePct(
                            summary?.matched ?? null,
                        ),
                        fundingRate8hPct: summary?.fundingRate8hPct ?? null,
                        sparkline7d: asset.sparkline7d,
                    };
                }),
                updatedAt: new Date(
                    Math.max(...assets.map(({ updatedAt }) => updatedAt.getTime())),
                ).toISOString(),
            },
            200,
        );
    });

    app.openapi(contract.listCandles, async (ctx) => {
        const { symbol } = ctx.req.valid('param');
        const { interval, limit, cursor } = ctx.req.valid('query');

        await assertTrackedAsset(db, symbol);

        const page = await readCandlePage(db, { symbol, interval, limit, cursor });

        if (page.candles.length === 0 && cursor === undefined) {
            throw new SeriesNotReadyError(`${symbol} ${interval} candles`);
        }

        return ctx.json({ symbol, interval, ...page }, 200);
    });
};
