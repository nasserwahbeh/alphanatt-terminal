import { replaceOptionQuotes } from '~/queries/options.ts';
import { optionCurrency } from '~/schema/index.ts';
import type { Deribit } from '~/venues/deribit.ts';
import type { Job } from './job.ts';

/** Replaces the stored BTC and ETH option chains with the current marks. */
export const createOptionsJob = (deribit: Deribit): Job => ({
    name: 'options',
    intervalMs: 5 * 60_000,
    execute: async ({ db }) => {
        for (const currency of optionCurrency.enumValues) {
            const quotes = await deribit.listOptionQuotes(currency);

            if (quotes.length === 0) {
                throw new Error(`Deribit listed no ${currency} options`);
            }

            await replaceOptionQuotes(db, currency, quotes);
        }
    },
});
