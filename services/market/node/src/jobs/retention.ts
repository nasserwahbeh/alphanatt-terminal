import { deleteHourlyCandlesBefore } from '~/queries/candles.ts';
import { compactDerivativeSnapshots } from '~/queries/derivatives.ts';
import { MS_PER_DAY } from '~/time.ts';
import { HOURLY_HISTORY_DAYS } from './candles.ts';
import type { Job } from './job.ts';

/** Keeps the high-frequency tables at a fixed size. */
export const createRetentionJob = (): Job => ({
    name: 'retention',
    intervalMs: 12 * 60 * 60_000,
    execute: async ({ db }) => {
        await deleteHourlyCandlesBefore(
            db,
            new Date(Date.now() - HOURLY_HISTORY_DAYS * MS_PER_DAY),
        );
        await compactDerivativeSnapshots(db);
    },
});
