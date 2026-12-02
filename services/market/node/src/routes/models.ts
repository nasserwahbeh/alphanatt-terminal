import type { OpenAPIHono } from '@hono/zod-openapi';
import { DcaValuation, MarketBreadth, MarketRegime, PowerLaw } from '~/contract/models.ts';
import * as contract from '~/contract/routes.ts';
import type { MarketDatabase } from '~/database.ts';
import { SeriesNotReadyError } from '~/errors.ts';
import { computeSeasonality } from '~/quant/seasonality.ts';
import type { DailySeries } from '~/quant/series.ts';
import { computeVolatilityAdjustedMomentum } from '~/quant/volatility-adjusted-momentum.ts';
import { computeVwapMomentum, labelMomentumZone } from '~/quant/vwap-momentum.ts';
import { assertTrackedAsset } from '~/queries/assets.ts';
import { readBitcoinHistory } from '~/queries/bitcoin-history.ts';
import { CANDLE_HISTORY_START, readDailySeries } from '~/queries/candles.ts';
import { readModelSnapshot } from '~/queries/models.ts';
import { readCandlesSyncedAt } from '~/queries/sync.ts';

/** Earlier bitcoin years moved by multiples on thin volume and would swamp every average. */
const BITCOIN_SEASONALITY_START = '2012-12-31';

const readTrackedSeries = async (db: MarketDatabase, symbol: string): Promise<DailySeries> => {
    await assertTrackedAsset(db, symbol);

    return readDailySeries(db, symbol, CANDLE_HISTORY_START);
};

const readSeasonalityPrices = async (db: MarketDatabase, symbol: string) => {
    if (symbol !== 'BTC') {
        return readTrackedSeries(db, symbol);
    }

    const prices = await readBitcoinHistory(db, BITCOIN_SEASONALITY_START);

    return {
        dates: prices.map(({ date }) => date),
        closes: prices.map(({ priceUsd }) => priceUsd),
    };
};

export const registerModelRoutes = (app: OpenAPIHono, db: MarketDatabase): void => {
    app.openapi(contract.getMarketRegime, async (ctx) => {
        const { payload } = await readModelSnapshot(db, 'market_regime', MarketRegime);

        return ctx.json(payload, 200);
    });

    app.openapi(contract.getMarketBreadth, async (ctx) => {
        const { payload } = await readModelSnapshot(db, 'market_breadth', MarketBreadth);

        return ctx.json(payload, 200);
    });

    app.openapi(contract.getPowerLaw, async (ctx) => {
        const { payload } = await readModelSnapshot(db, 'power_law', PowerLaw);

        return ctx.json(payload, 200);
    });

    app.openapi(contract.getDcaValuation, async (ctx) => {
        const { payload } = await readModelSnapshot(db, 'dca_valuation', DcaValuation);

        return ctx.json(payload, 200);
    });

    app.openapi(contract.getSeasonality, async (ctx) => {
        const { symbol } = ctx.req.valid('query');
        const { dates, closes } = await readSeasonalityPrices(db, symbol);
        const updatedAt = await readCandlesSyncedAt(db, '1d');

        if (dates.length === 0) {
            throw new SeriesNotReadyError(`${symbol} daily candles`);
        }

        return ctx.json({ symbol, ...computeSeasonality(dates, closes), updatedAt }, 200);
    });

    app.openapi(contract.getVwapMomentum, async (ctx) => {
        const { symbol } = ctx.req.valid('query');
        const history = computeVwapMomentum(await readTrackedSeries(db, symbol));
        const updatedAt = await readCandlesSyncedAt(db, '1d');
        const latest = history.at(-1);

        if (!latest) {
            throw new SeriesNotReadyError(`${symbol} VWAP momentum`);
        }

        return ctx.json(
            {
                symbol,
                zScore: latest.zScore,
                zone: labelMomentumZone(latest.zScore),
                vwapUsd: latest.vwapUsd,
                history,
                updatedAt,
            },
            200,
        );
    });

    app.openapi(contract.getVolatilityAdjustedMomentum, async (ctx) => {
        const { symbol } = ctx.req.valid('query');
        const momentum = computeVolatilityAdjustedMomentum(await readTrackedSeries(db, symbol));
        const updatedAt = await readCandlesSyncedAt(db, '1d');
        const latest = momentum?.history.at(-1);

        if (!momentum || !latest) {
            throw new SeriesNotReadyError(`${symbol} volatility-adjusted momentum`);
        }

        return ctx.json(
            {
                symbol,
                score: latest.score,
                signal: latest.signal,
                rangeLowUsd: latest.rangeLowUsd,
                rangeHighUsd: latest.rangeHighUsd,
                ...momentum,
                updatedAt,
            },
            200,
        );
    });
};
