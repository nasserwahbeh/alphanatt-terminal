import type { InferInsertModel } from 'drizzle-orm';
import { primaryKey } from 'drizzle-orm/pg-core';
import { market } from './namespace.ts';

/** Intervals synced from the venue. Longer ones are aggregated in SQL. */
export const storedInterval = market.enum('stored_interval', ['1h', '1d']);

/** Spot OHLCV in USDT terms. */
export const candles = market.table(
    'candles',
    (column) => ({
        symbol: column.text().notNull(),
        interval: storedInterval().notNull(),
        openTime: column.timestamp('open_time', { withTimezone: true }).notNull(),
        open: column.doublePrecision().notNull(),
        high: column.doublePrecision().notNull(),
        low: column.doublePrecision().notNull(),
        close: column.doublePrecision().notNull(),
        volumeBase: column.doublePrecision('volume_base').notNull(),
        volumeUsd: column.doublePrecision('volume_usd').notNull(),
    }),
    (table) => [primaryKey({ columns: [table.symbol, table.interval, table.openTime] })],
);

export type CandleInsert = InferInsertModel<typeof candles>;
export type StoredInterval = (typeof storedInterval.enumValues)[number];
