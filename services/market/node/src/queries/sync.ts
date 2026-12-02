import { eq } from 'drizzle-orm';
import type { MarketDatabase } from '~/database.ts';
import { SeriesNotReadyError } from '~/errors.ts';
import { syncState } from '~/schema/index.ts';
import type { StoredInterval } from '~/schema/index.ts';

/** Job that keeps each stored interval current. */
export const CANDLE_JOBS = {
    '1h': 'hourly-candles',
    '1d': 'daily-candles',
} as const satisfies Record<StoredInterval, string>;

export const readLastSuccess = async (db: MarketDatabase, job: string): Promise<Date | null> => {
    const [state] = await db
        .select({ lastSuccessAt: syncState.lastSuccessAt })
        .from(syncState)
        .where(eq(syncState.job, job));

    return state?.lastSuccessAt ?? null;
};

/**
 * When the stored candles were last brought up to date. Throws {@link SeriesNotReadyError} until
 * the first backfill is complete, before which a series can end years ago.
 */
export const readCandlesSyncedAt = async (
    db: MarketDatabase,
    stored: StoredInterval,
): Promise<string> => {
    const syncedAt = await readLastSuccess(db, CANDLE_JOBS[stored]);

    if (!syncedAt) {
        throw new SeriesNotReadyError('The candle backfill');
    }

    return syncedAt.toISOString();
};

export const recordSuccess = async (
    db: MarketDatabase,
    job: string,
    durationMs: number,
): Promise<void> => {
    const outcome = { lastSuccessAt: new Date(), lastError: null, durationMs };

    await db
        .insert(syncState)
        .values({ job, ...outcome })
        .onConflictDoUpdate({ target: syncState.job, set: outcome });
};

export const recordFailure = async (
    db: MarketDatabase,
    job: string,
    lastError: string,
): Promise<void> => {
    const outcome = { lastFailureAt: new Date(), lastError };

    await db
        .insert(syncState)
        .values({ job, ...outcome })
        .onConflictDoUpdate({ target: syncState.job, set: outcome });
};
