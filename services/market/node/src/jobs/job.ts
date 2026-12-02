import type { Logger } from '@alphanatt/tracing';
import type { MarketDatabase } from '~/database.ts';

export interface JobContext {
    db: MarketDatabase;
    logger: Logger;
    /** Aborted when the worker is shutting down. Long jobs check it between steps. */
    signal: AbortSignal;
}

export interface Job {
    /** Key of the advisory lock and of the job's row in `sync_state`. */
    name: string;
    intervalMs: number;
    /** Executes at boot even when the last success is recent, so a deploy refreshes its output. */
    isRefreshedOnBoot?: boolean;
    execute(context: JobContext): Promise<void>;
}
