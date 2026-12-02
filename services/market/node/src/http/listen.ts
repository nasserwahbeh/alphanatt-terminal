import { serve } from '@hono/node-server';
import { flushTraces } from '@alphanatt/tracing';
import type { Logger } from '@alphanatt/tracing';
import type { MarketPostgres } from '~/database.ts';

const DRAIN_TIMEOUT_MS = 20_000;
const CLOSE_TIMEOUT_SECONDS = 5;

export interface ListenOptions {
    app: { fetch: (request: Request) => Response | Promise<Response> };
    port: number;
    logger: Logger;
    postgres: MarketPostgres;
    /** Finishes work that outlives a request, before the database closes. */
    drain?: () => Promise<void>;
}

/** Serves `app` until SIGTERM or SIGINT, then drains, closes the pool and exits. */
export const listen = ({ app, port, logger, postgres, drain }: ListenOptions): void => {
    const server = serve({ fetch: (request) => app.fetch(request), port }, () => {
        logger.info({ port }, 'server.listening');
    });

    const stop = async (signal: NodeJS.Signals) => {
        logger.info({ signal }, 'server.draining');
        setTimeout(() => {
            logger.fatal('server.drain_timed_out');
            process.exit(1);
        }, DRAIN_TIMEOUT_MS).unref();

        const { promise: closed, resolve } = Promise.withResolvers<void>();

        server.close(() => {
            resolve();
        });
        await Promise.all([closed, drain?.()]);

        const [flushed] = await Promise.allSettled([
            flushTraces(),
            postgres.close(CLOSE_TIMEOUT_SECONDS),
        ]);

        if (flushed.status === 'rejected') {
            logger.warn({ err: flushed.reason }, 'server.traces_lost');
        }

        logger.info('server.stopped');
        process.exit(0);
    };

    for (const signal of ['SIGTERM', 'SIGINT'] as const) {
        process.once(signal, () => {
            stop(signal).catch((error: unknown) => {
                logger.fatal({ err: error }, 'server.stop_failed');
                process.exit(1);
            });
        });
    }
};
