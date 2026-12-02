import { createMiddleware } from 'hono/factory';
import { withRequestContext } from '@alphanatt/tracing';
import type { Logger } from '@alphanatt/tracing';

const REQUEST_ID_HEADER = 'x-request-id';
const REQUEST_ID = /^[\w.:-]{1,128}$/;

/** Accepts or mints a request ID, echoes it and carries it through every log line. */
export const attachRequestContext = createMiddleware(async (ctx, next) => {
    const inboundId = ctx.req.header(REQUEST_ID_HEADER);
    const requestId = inboundId && REQUEST_ID.test(inboundId) ? inboundId : crypto.randomUUID();

    await withRequestContext({ requestId }, next);
    ctx.header(REQUEST_ID_HEADER, requestId);
});

export const logRequests = (logger: Logger) =>
    createMiddleware(async (ctx, next) => {
        const startedAt = performance.now();

        await next();
        logger.info(
            {
                method: ctx.req.method,
                path: ctx.req.path,
                status: ctx.res.status,
                durationMs: Math.round(performance.now() - startedAt),
            },
            'request.completed',
        );
    });

/** Lets shared caches answer for `maxAgeSeconds` and serve a stale copy while revalidating. */
export const allowCaching = (maxAgeSeconds: number) =>
    createMiddleware(async (ctx, next) => {
        await next();

        if (ctx.res.ok) {
            ctx.header(
                'cache-control',
                `public, max-age=${maxAgeSeconds}, stale-while-revalidate=${maxAgeSeconds * 4}`,
            );
        }
    });
