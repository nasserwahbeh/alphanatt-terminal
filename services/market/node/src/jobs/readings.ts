import { readLatestReadingDate, upsertReadings } from '~/queries/readings.ts';
import { formatDate, getDateDaysAgo, MS_PER_DAY } from '~/time.ts';
import type { AlternativeMe } from '~/venues/alternative-me.ts';
import type { CoinMetrics } from '~/venues/coin-metrics.ts';
import type { Deribit } from '~/venues/deribit.ts';
import type { Job } from './job.ts';

/** The year of history the API serves, with a margin. */
const HISTORY_DAYS = 400;

const REFERENCE_PRICE_START = '2010-07-18';

/** Fear and greed, published once a day at midnight UTC. */
export const createSentimentJob = (alternativeMe: AlternativeMe): Job => ({
    name: 'sentiment',
    intervalMs: 30 * 60_000,
    execute: async ({ db }) => {
        const from = (await readLatestReadingDate(db, 'sentiment')) ?? getDateDaysAgo(HISTORY_DAYS);
        const missedDays = (Date.parse(formatDate(Date.now())) - Date.parse(from)) / MS_PER_DAY;

        await upsertReadings(db, 'sentiment', await alternativeMe.listSentiment(missedDays + 1));
    },
});

/** Deribit's 30-day implied volatility indices, including the day in progress. */
export const createVolatilityIndexJob = (deribit: Deribit): Job => ({
    name: 'volatility-index',
    intervalMs: 10 * 60_000,
    execute: async ({ db }) => {
        const indices = [
            { currency: 'BTC', metric: 'btc_volatility_index' },
            { currency: 'ETH', metric: 'eth_volatility_index' },
        ] as const;

        for (const { currency, metric } of indices) {
            const from = (await readLatestReadingDate(db, metric)) ?? getDateDaysAgo(HISTORY_DAYS);

            await upsertReadings(
                db,
                metric,
                await deribit.listVolatilityIndex(currency, new Date(from)),
            );
        }
    },
});

/** Bitcoin's daily reference price, the only series that predates exchange candles. */
export const createReferencePriceJob = (coinMetrics: CoinMetrics): Job => ({
    name: 'reference-price',
    intervalMs: 6 * 60 * 60_000,
    execute: async ({ db }) => {
        const from =
            (await readLatestReadingDate(db, 'btc_reference_price')) ?? REFERENCE_PRICE_START;

        await upsertReadings(db, 'btc_reference_price', await coinMetrics.listBitcoinPrices(from));
    },
});
