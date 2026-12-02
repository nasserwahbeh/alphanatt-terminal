import { market } from './namespace.ts';

export const modelKey = market.enum('model_key', [
    'market_totals',
    'market_regime',
    'market_breadth',
    'power_law',
    'dca_valuation',
]);

/** Latest output of each market-wide model, computed by the worker. */
export const modelSnapshots = market.table('model_snapshots', (column) => ({
    model: modelKey().primaryKey(),
    payload: column.jsonb().$type<unknown>().notNull(),
    computedAt: column.timestamp('computed_at', { withTimezone: true }).notNull(),
}));

export type ModelKey = (typeof modelKey.enumValues)[number];
