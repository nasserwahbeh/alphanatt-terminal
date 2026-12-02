import { and, asc, desc, eq, gte, sql } from 'drizzle-orm';
import type { MarketDatabase } from '~/database.ts';
import { dailyReadings } from '~/schema/index.ts';
import type { ReadingMetric } from '~/schema/index.ts';

const INSERT_BATCH_SIZE = 5000;

export interface Reading {
    date: string;
    value: number;
}

/** Daily values since `from`, oldest first. */
export const listReadings = (
    db: MarketDatabase,
    metric: ReadingMetric,
    from: string,
): Promise<Reading[]> =>
    db
        .select({ date: dailyReadings.date, value: dailyReadings.value })
        .from(dailyReadings)
        .where(and(eq(dailyReadings.metric, metric), gte(dailyReadings.date, from)))
        .orderBy(asc(dailyReadings.date));

export const readLatestReadingDate = async (
    db: MarketDatabase,
    metric: ReadingMetric,
): Promise<string | undefined> => {
    const [latest] = await db
        .select({ date: dailyReadings.date })
        .from(dailyReadings)
        .where(eq(dailyReadings.metric, metric))
        .orderBy(desc(dailyReadings.date))
        .limit(1);

    return latest?.date;
};

export const upsertReadings = async (
    db: MarketDatabase,
    metric: ReadingMetric,
    readings: readonly Reading[],
): Promise<void> => {
    for (let start = 0; start < readings.length; start += INSERT_BATCH_SIZE) {
        await db
            .insert(dailyReadings)
            .values(
                readings
                    .slice(start, start + INSERT_BATCH_SIZE)
                    .map(({ date, value }) => ({ metric, date, value })),
            )
            .onConflictDoUpdate({
                target: [dailyReadings.metric, dailyReadings.date],
                set: { value: sql`excluded.value` },
            });
    }
};
