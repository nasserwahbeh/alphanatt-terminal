import { setTimeout as delay } from 'node:timers/promises';
import { withRequestContext } from '@alphanatt/tracing';
import type { Logger } from '@alphanatt/tracing';
import type { MarketPostgres } from '~/database.ts';
import { SeriesNotReadyError, unwrapQueryError } from '~/errors.ts';
import { readLastSuccess, recordFailure, recordSuccess } from '~/queries/sync.ts';
import type { Job } from './job.ts';

const RETRY_DELAY_MS = 15_000;
const JITTER_SHARE = 0.05;

/** `waiting` covers a series that is not there yet and a job another replica is executing. */
type Outcome = 'succeeded' | 'waiting' | 'failed';

/** Doubles from the shortest delay with every failure in a row, up to the job's own cadence. */
export const getRetryDelayMs = (failureCount: number, intervalMs: number): number =>
    Math.min(RETRY_DELAY_MS * 2 ** Math.max(0, failureCount - 1), intervalMs);

/**
 * Keeps every job on its own cadence. Due times come from `sync_state` and each execution holds
 * an advisory lock, so restarts do not refetch fresh series and replicas do not duplicate work.
 */
export class Scheduler {
    readonly #postgres: MarketPostgres;
    readonly #logger: Logger;
    readonly #shutdown: AbortController;
    #loops: Promise<void>[] = [];

    /** Aborting `shutdown` stops the scheduler, as {@link stop} does. */
    constructor(postgres: MarketPostgres, logger: Logger, shutdown: AbortController) {
        this.#postgres = postgres;
        this.#logger = logger;
        this.#shutdown = shutdown;
    }

    start(jobs: readonly Job[]): void {
        this.#loops = jobs.map((job) => this.#repeat(job));
    }

    /** Stops scheduling and resolves once the executions in progress have finished. */
    async stop(): Promise<void> {
        this.#shutdown.abort();
        await Promise.all(this.#loops);
    }

    async #repeat(job: Job): Promise<void> {
        let isForced = job.isRefreshedOnBoot === true;
        let failureCount = 0;

        while (!this.#shutdown.signal.aborted) {
            const waitMs = isForced ? 0 : await this.#getWaitMs(job);

            if (waitMs > 0) {
                await this.#sleep(waitMs * (1 + Math.random() * JITTER_SHARE));
                continue;
            }

            const outcome = await withRequestContext({ requestId: crypto.randomUUID() }, () =>
                this.#execute(job),
            );

            isForced = isForced && outcome !== 'succeeded';
            failureCount = outcome === 'failed' ? failureCount + 1 : 0;

            if (outcome !== 'succeeded') {
                await this.#sleep(getRetryDelayMs(failureCount, job.intervalMs));
            }
        }
    }

    async #getWaitMs(job: Job): Promise<number> {
        try {
            const lastSuccess = await readLastSuccess(this.#postgres.db, job.name);

            return lastSuccess ? lastSuccess.getTime() + job.intervalMs - Date.now() : 0;
        } catch (error) {
            this.#logger.error(
                { job: job.name, err: unwrapQueryError(error) },
                'job.schedule_unreadable',
            );

            return RETRY_DELAY_MS;
        }
    }

    async #execute(job: Job): Promise<Outcome> {
        const logger = this.#logger.child({ job: job.name });
        const startedAt = performance.now();

        try {
            const isExecuted = await this.#postgres.withLock(`market:job:${job.name}`, async () => {
                await job.execute({
                    db: this.#postgres.db,
                    logger,
                    signal: this.#shutdown.signal,
                });

                if (this.#shutdown.signal.aborted) {
                    return;
                }

                await recordSuccess(
                    this.#postgres.db,
                    job.name,
                    Math.round(performance.now() - startedAt),
                );
            });

            logger.debug(
                { isExecuted, durationMs: Math.round(performance.now() - startedAt) },
                'job.finished',
            );

            return isExecuted ? 'succeeded' : 'waiting';
        } catch (error) {
            if (this.#shutdown.signal.aborted) {
                logger.info({ err: unwrapQueryError(error) }, 'job.interrupted');

                return 'waiting';
            }

            return this.#settleFailure(job, logger, unwrapQueryError(error));
        }
    }

    async #settleFailure(job: Job, logger: Logger, failure: unknown): Promise<Outcome> {
        const isWaiting = failure instanceof SeriesNotReadyError;

        if (isWaiting) {
            logger.info({ reason: failure.message }, 'job.waiting');
        } else {
            logger.error({ err: failure }, 'job.failed');
        }

        try {
            await recordFailure(
                this.#postgres.db,
                job.name,
                failure instanceof Error ? failure.message : String(failure),
            );
        } catch (error) {
            logger.error({ err: unwrapQueryError(error) }, 'job.failure_unrecorded');
        }

        return isWaiting ? 'waiting' : 'failed';
    }

    async #sleep(durationMs: number): Promise<void> {
        try {
            await delay(durationMs, undefined, { signal: this.#shutdown.signal });
        } catch (error) {
            if (!this.#shutdown.signal.aborted) {
                throw error;
            }
        }
    }
}
