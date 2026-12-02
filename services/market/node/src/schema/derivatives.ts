import type { InferInsertModel } from 'drizzle-orm';
import { index, primaryKey } from 'drizzle-orm/pg-core';
import { market } from './namespace.ts';

/** Perpetual open interest and funding, sampled per venue. */
export const derivativeSnapshots = market.table(
    'derivative_snapshots',
    (column) => ({
        venue: column.text().notNull(),
        symbol: column.text().notNull(),
        observedAt: column.timestamp('observed_at', { withTimezone: true }).notNull(),
        openInterestUsd: column.doublePrecision('open_interest_usd').notNull(),
        fundingRate8hPct: column.doublePrecision('funding_rate_8h_pct'),
    }),
    (table) => [
        primaryKey({ columns: [table.symbol, table.venue, table.observedAt] }),
        index('derivative_snapshots_observed_at_idx').on(table.observedAt),
    ],
);

export type DerivativeSnapshot = InferInsertModel<typeof derivativeSnapshots>;
