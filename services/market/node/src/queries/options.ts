import { eq } from 'drizzle-orm';
import type { MarketDatabase } from '~/database.ts';
import { optionQuotes } from '~/schema/index.ts';
import type { OptionCurrency, OptionQuote, OptionQuoteInsert } from '~/schema/index.ts';

export const listOptionQuotes = (
    db: MarketDatabase,
    currency: OptionCurrency,
): Promise<OptionQuote[]> =>
    db.select().from(optionQuotes).where(eq(optionQuotes.currency, currency));

/** Swaps a currency's whole chain in one transaction, so readers never see a partial one. */
export const replaceOptionQuotes = async (
    db: MarketDatabase,
    currency: OptionCurrency,
    quotes: readonly OptionQuoteInsert[],
): Promise<void> => {
    await db.transaction(async (transaction) => {
        await transaction.delete(optionQuotes).where(eq(optionQuotes.currency, currency));
        await transaction.insert(optionQuotes).values([...quotes]);
    });
};
