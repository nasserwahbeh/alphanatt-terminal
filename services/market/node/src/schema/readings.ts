import type { InferInsertModel } from 'drizzle-orm';
import { primaryKey } from 'drizzle-orm/pg-core';
import { market } from './namespace.ts';

export const readingMetric = market.enum('reading_metric', [
    'sentiment',
    'btc_volatility_index',
    'eth_volatility_index',
    'btc_reference_price',
]);

/** Scalar daily series that arrive ready-made from a venue. */
export const dailyReadings = market.table(
    'daily_readings',
    (column) => ({
        metric: readingMetric().notNull(),
        date: column.date({ mode: 'string' }).notNull(),
        value: column.doublePrecision().notNull(),
    }),
    (table) => [primaryKey({ columns: [table.metric, table.date] })],
);

export type DailyReading = InferInsertModel<typeof dailyReadings>;
export type ReadingMetric = (typeof readingMetric.enumValues)[number];
