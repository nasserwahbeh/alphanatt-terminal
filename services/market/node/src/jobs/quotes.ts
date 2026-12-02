import { SeriesNotReadyError } from '~/errors.ts';
import { listActiveSymbols, updateQuotes } from '~/queries/assets.ts';
import type { BinanceSpot } from '~/venues/binance-spot.ts';
import type { Job } from './job.ts';

/** Keeps spot prices and 24-hour changes current. */
export const createQuotesJob = (binanceSpot: BinanceSpot): Job => ({
    name: 'quotes',
    intervalMs: 20_000,
    execute: async ({ db }) => {
        const symbols = await listActiveSymbols(db);

        if (symbols.length === 0) {
            throw new SeriesNotReadyError('The asset universe');
        }

        await updateQuotes(db, await binanceSpot.listTickers(symbols));
    },
});
