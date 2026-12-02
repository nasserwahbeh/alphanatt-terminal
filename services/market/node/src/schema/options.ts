import type { InferInsertModel, InferSelectModel } from 'drizzle-orm';
import { index } from 'drizzle-orm/pg-core';
import { market } from './namespace.ts';

export const optionCurrency = market.enum('option_currency', ['BTC', 'ETH']);
export const optionType = market.enum('option_type', ['call', 'put']);

/** Latest mark of every listed option. The whole currency is replaced on each sync. */
export const optionQuotes = market.table(
    'option_quotes',
    (column) => ({
        instrument: column.text().primaryKey(),
        currency: optionCurrency().notNull(),
        type: optionType().notNull(),
        strikeUsd: column.doublePrecision('strike_usd').notNull(),
        expiresAt: column.timestamp('expires_at', { withTimezone: true }).notNull(),
        markIvPct: column.doublePrecision('mark_iv_pct').notNull(),
        openInterest: column.doublePrecision('open_interest').notNull(),
        forwardUsd: column.doublePrecision('forward_usd').notNull(),
        spotUsd: column.doublePrecision('spot_usd').notNull(),
        observedAt: column.timestamp('observed_at', { withTimezone: true }).notNull(),
    }),
    (table) => [index('option_quotes_currency_idx').on(table.currency)],
);

export type OptionQuote = InferSelectModel<typeof optionQuotes>;
export type OptionQuoteInsert = InferInsertModel<typeof optionQuotes>;
export type OptionCurrency = (typeof optionCurrency.enumValues)[number];
