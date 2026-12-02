import type { InferSelectModel } from 'drizzle-orm';
import { index } from 'drizzle-orm/pg-core';
import { market } from './namespace.ts';

/** Tracked universe with the latest quote for each asset. */
export const assets = market.table(
    'assets',
    (column) => ({
        symbol: column.text().primaryKey(),
        name: column.text().notNull(),
        rank: column.integer().notNull(),
        isActive: column.boolean('is_active').notNull().default(true),
        circulatingSupply: column.doublePrecision('circulating_supply').notNull(),
        priceUsd: column.doublePrecision('price_usd').notNull(),
        change1hPct: column.doublePrecision('change_1h_pct'),
        change24hPct: column.doublePrecision('change_24h_pct'),
        change7dPct: column.doublePrecision('change_7d_pct'),
        volume24hUsd: column.doublePrecision('volume_24h_usd').notNull(),
        sparkline7d: column.doublePrecision('sparkline_7d').array().notNull().default([]),
        updatedAt: column.timestamp('updated_at', { withTimezone: true }).notNull().defaultNow(),
    }),
    (table) => [index('assets_active_rank_idx').on(table.isActive, table.rank)],
);

export type AssetRow = InferSelectModel<typeof assets>;
