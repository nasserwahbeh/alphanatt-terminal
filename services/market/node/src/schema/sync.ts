import { market } from './namespace.ts';

/** Bookkeeping for each scheduled job, shared by every worker replica. */
export const syncState = market.table('sync_state', (column) => ({
    job: column.text().primaryKey(),
    lastSuccessAt: column.timestamp('last_success_at', { withTimezone: true }),
    lastFailureAt: column.timestamp('last_failure_at', { withTimezone: true }),
    lastError: column.text('last_error'),
    durationMs: column.integer('duration_ms'),
}));
