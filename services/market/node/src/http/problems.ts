import type { Context } from 'hono';
import type { Logger } from '@alphanatt/tracing';
import {
    AssetNotFoundError,
    InvalidCursorError,
    SeriesNotReadyError,
    unwrapQueryError,
} from '~/errors.ts';

const RETRY_AFTER_SECONDS = '30';

const TITLES = {
    404: 'Not found',
    422: 'Invalid parameter',
    500: 'Internal error',
    503: 'Not ready',
};

/** RFC 9457 response. Typed as a bare `Response` because it can replace any route's reply. */
export const respondWithProblem = (
    ctx: Context,
    status: keyof typeof TITLES,
    detail: string,
): Response =>
    ctx.body(
        JSON.stringify({
            type: 'about:blank',
            title: TITLES[status],
            status,
            detail,
            instance: ctx.req.path,
        }),
        status,
        { 'content-type': 'application/problem+json', 'cache-control': 'no-store' },
    );

/** Maps domain errors to their status and hides everything else behind a logged 500. */
export const createErrorResponder =
    (logger: Logger) =>
    (error: Error, ctx: Context): Response => {
        if (error instanceof AssetNotFoundError) {
            return respondWithProblem(ctx, 404, error.message);
        }

        if (error instanceof InvalidCursorError) {
            return respondWithProblem(ctx, 422, error.message);
        }

        if (error instanceof SeriesNotReadyError) {
            ctx.header('retry-after', RETRY_AFTER_SECONDS);

            return respondWithProblem(ctx, 503, error.message);
        }

        logger.error({ err: unwrapQueryError(error), path: ctx.req.path }, 'request.failed');

        return respondWithProblem(ctx, 500, 'The request could not be completed.');
    };
