import type { OpenAPIHono } from '@hono/zod-openapi';
import * as contract from '~/contract/routes.ts';
import type { MarketDatabase } from '~/database.ts';
import { SeriesNotReadyError } from '~/errors.ts';
import { computeGammaExposure } from '~/quant/gamma-exposure.ts';
import { computeRealisedVolatility, computeVolatilitySurface } from '~/quant/volatility-surface.ts';
import { readDailySeries } from '~/queries/candles.ts';
import { listOptionQuotes } from '~/queries/options.ts';
import { listReadings } from '~/queries/readings.ts';
import type { OptionCurrency, OptionQuote } from '~/schema/index.ts';
import { getDateDaysAgo } from '~/time.ts';

const VOLATILITY_HISTORY_DAYS = 365;
const REALISED_WARMUP_DAYS = 31;

const VOLATILITY_INDEX_METRICS = {
    BTC: 'btc_volatility_index',
    ETH: 'eth_volatility_index',
} as const;

const readChain = async (
    db: MarketDatabase,
    currency: OptionCurrency,
): Promise<{ quotes: OptionQuote[]; updatedAt: string }> => {
    const quotes = await listOptionQuotes(db, currency);
    const first = quotes[0];

    if (!first) {
        throw new SeriesNotReadyError(`${currency} options`);
    }

    return { quotes, updatedAt: first.observedAt.toISOString() };
};

export const registerOptionRoutes = (app: OpenAPIHono, db: MarketDatabase): void => {
    app.openapi(contract.getVolatilitySurface, async (ctx) => {
        const { currency } = ctx.req.valid('query');
        const from = getDateDaysAgo(VOLATILITY_HISTORY_DAYS);
        const [{ quotes, updatedAt }, volatilityIndex, series] = await Promise.all([
            readChain(db, currency),
            listReadings(db, VOLATILITY_INDEX_METRICS[currency], from),
            readDailySeries(
                db,
                currency,
                getDateDaysAgo(VOLATILITY_HISTORY_DAYS + REALISED_WARMUP_DAYS),
            ),
        ]);

        return ctx.json(
            {
                currency,
                ...computeVolatilitySurface(quotes, new Date()),
                volatilityIndex,
                realizedVolatility30d: computeRealisedVolatility(
                    series.dates,
                    series.closes,
                ).filter(({ date }) => date >= from),
                updatedAt,
            },
            200,
        );
    });

    app.openapi(contract.getGammaExposure, async (ctx) => {
        const { currency } = ctx.req.valid('query');
        const { quotes, updatedAt } = await readChain(db, currency);

        return ctx.json({ currency, ...computeGammaExposure(quotes, new Date()), updatedAt }, 200);
    });
};
