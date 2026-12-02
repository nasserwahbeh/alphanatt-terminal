import { mapWithConcurrency } from '~/concurrency.ts';
import { SeriesNotReadyError } from '~/errors.ts';
import { listActiveSymbols, refreshSparklines } from '~/queries/assets.ts';
import { CANDLE_HISTORY_START, readLatestOpenTimes, upsertCandles } from '~/queries/candles.ts';
import { CANDLE_JOBS } from '~/queries/sync.ts';
import type { StoredInterval } from '~/schema/index.ts';
import { MS_PER_DAY } from '~/time.ts';
import { KLINE_PAGE_SIZE } from '~/venues/binance-spot.ts';
import type { BinanceSpot } from '~/venues/binance-spot.ts';
import { VenueError } from '~/venues/venue-client.ts';
import type { Job, JobContext } from './job.ts';

const REQUEST_CONCURRENCY = 6;

/** Hourly history kept for the one-year liquidation map, with a margin. */
export const HOURLY_HISTORY_DAYS = 370;

const syncSymbol = async (
    binanceSpot: BinanceSpot,
    { db, signal }: JobContext,
    symbol: string,
    interval: StoredInterval,
    from: Date,
): Promise<void> => {
    let startTime = from;

    while (!signal.aborted) {
        const klines = await binanceSpot.listKlines(symbol, interval, startTime);
        const last = klines.at(-1);

        if (!last) {
            return;
        }

        await upsertCandles(
            db,
            klines.map((kline) => ({ symbol, interval, ...kline })),
        );

        if (klines.length < KLINE_PAGE_SIZE) {
            return;
        }

        startTime = new Date(last.openTime.getTime() + 1);
    }
};

/** Syncs every active asset, so one the venue rejects does not hold the others back. */
const syncInterval = async (
    binanceSpot: BinanceSpot,
    context: JobContext,
    interval: StoredInterval,
    historyStart: Date,
): Promise<void> => {
    const symbols = await listActiveSymbols(context.db);

    if (symbols.length === 0) {
        throw new SeriesNotReadyError('The asset universe');
    }

    const latestOpenTimes = await readLatestOpenTimes(context.db, interval);

    const failures = await mapWithConcurrency(symbols, REQUEST_CONCURRENCY, async (symbol) => {
        try {
            await syncSymbol(
                binanceSpot,
                context,
                symbol,
                interval,
                latestOpenTimes.get(symbol) ?? historyStart,
            );

            return [];
        } catch (error) {
            if (!(error instanceof VenueError)) {
                throw error;
            }

            return [{ symbol, error }];
        }
    });
    const [first, ...others] = failures.flat();

    if (first) {
        throw new Error(`${first.symbol} and ${others.length} other assets were not synced`, {
            cause: first.error,
        });
    }
};

/** Backfills hourly candles once, then rereads only the open one and anything missed. */
export const createHourlyCandlesJob = (binanceSpot: BinanceSpot): Job => ({
    name: CANDLE_JOBS['1h'],
    intervalMs: 2 * 60_000,
    execute: async (context) => {
        const historyStart = new Date(Date.now() - HOURLY_HISTORY_DAYS * MS_PER_DAY);

        await syncInterval(binanceSpot, context, '1h', historyStart);
        await refreshSparklines(context.db);
    },
});

/** Backfills daily candles from the venue's first listing, then keeps the open one current. */
export const createDailyCandlesJob = (binanceSpot: BinanceSpot): Job => ({
    name: CANDLE_JOBS['1d'],
    intervalMs: 5 * 60_000,
    execute: (context) => syncInterval(binanceSpot, context, '1d', new Date(CANDLE_HISTORY_START)),
});
