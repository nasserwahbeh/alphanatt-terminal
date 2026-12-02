import { randomBytes, randomUUID } from 'node:crypto';
import type { AddressInfo } from 'node:net';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { createLogger, flushTraces, withRequestContext } from '@alphanatt/tracing';
import { serve } from '@hono/node-server';
import { serveStatic } from '@hono/node-server/serve-static';
import { Hono } from 'hono';
import { bodyLimit } from 'hono/body-limit';
import { compress } from 'hono/compress';
import { createRequestHandler } from 'react-router';
import type { ServerBuild } from 'react-router';
import { restorePublicProtocol } from './public-request';

const SERVER_BUILD_URL = pathToFileURL(resolve('dist/server/index.js')).href;
const DEFAULT_PORT = 3000;
const DRAIN_DEADLINE_MS = 20_000;
const DATABASE_CLOSE_SECONDS = 5;
/** The largest thing anybody submits is a sign-up form. */
const MAX_BODY_BYTES = 64 * 1024;
const REQUEST_ID_PATTERN = /^[\w.:-]{1,128}$/;
const CANONICAL_HOST = new URL(process.env['ALN_PUBLIC_URL'] ?? 'http://localhost').host;
const PROBE_PATHS = new Set(['/livez', '/readyz', '/version']);

/** The build, with what `app/entry.server.tsx` exports beyond the framework's own contract. */
interface WebBuild extends ServerBuild {
    entry: {
        module: ServerBuild['entry']['module'] & {
            closeDatabase: (timeoutSeconds: number) => Promise<void>;
        };
    };
}

const STATIC_HEADERS = {
    'Strict-Transport-Security': 'max-age=63072000; includeSubDomains; preload',
    'X-Content-Type-Options': 'nosniff',
    'X-Frame-Options': 'DENY',
    'Referrer-Policy': 'strict-origin-when-cross-origin',
    'Permissions-Policy': 'camera=(), microphone=(), geolocation=(), payment=(), usb=()',
};

const logger = createLogger({
    service: 'web',
    level: process.env['ALN_LOG_LEVEL'] ?? 'info',
    redact: [],
});

const serverBuild = (await import(SERVER_BUILD_URL)) as WebBuild;
const renderRequest = createRequestHandler(serverBuild, 'production');

const buildContentSecurityPolicy = (nonce: string) =>
    [
        "default-src 'self'",
        `script-src 'self' 'nonce-${nonce}' 'strict-dynamic'`,
        "style-src 'self' 'unsafe-inline'",
        "img-src 'self' data:",
        "font-src 'self'",
        "connect-src 'self'",
        "object-src 'none'",
        "base-uri 'none'",
        "form-action 'self' https://accounts.google.com https://github.com",
        "frame-ancestors 'none'",
    ].join('; ');

const app = new Hono();

app.use(compress());

app.use(async (context, next) => {
    const inboundId = context.req.header('x-request-id') ?? '';
    const requestId = REQUEST_ID_PATTERN.test(inboundId) ? inboundId : randomUUID();
    const startedAt = performance.now();

    await withRequestContext({ requestId }, async () => {
        await next();

        if (!PROBE_PATHS.has(context.req.path)) {
            logger.info(
                {
                    method: context.req.method,
                    path: context.req.path,
                    status: context.res.status,
                    duration_ms: Math.round(performance.now() - startedAt),
                },
                'http.request',
            );
        }
    });

    context.header('X-Request-ID', requestId);

    for (const [name, value] of Object.entries(STATIC_HEADERS)) {
        context.header(name, value);
    }
});

app.use(async (context, next) => {
    const host = context.req.header('host') ?? '';

    if (`www.${host}` === CANONICAL_HOST) {
        const url = new URL(context.req.url);

        return context.redirect(`https://${CANONICAL_HOST}${url.pathname}${url.search}`, 308);
    }

    return next();
});

app.use(
    '/assets/*',
    serveStatic({
        root: './dist/client',
        onFound: (_path, context) => {
            context.header('Cache-Control', 'public, max-age=31536000, immutable');
        },
    }),
);

app.use(
    serveStatic({
        root: './dist/client',
        onFound: (_path, context) => {
            context.header('Cache-Control', 'public, max-age=3600');
        },
    }),
);

app.use(bodyLimit({ maxSize: MAX_BODY_BYTES }));

app.all('*', async (context) => {
    const nonce = randomBytes(16).toString('base64');
    const response = await renderRequest(restorePublicProtocol(context.req.raw), { nonce });

    if (response.headers.get('content-type')?.startsWith('text/html')) {
        response.headers.set('Content-Security-Policy', buildContentSecurityPolicy(nonce));
    }

    // Pages carry the signed-in name, so only the browser that asked may keep one.
    if (!response.headers.has('cache-control')) {
        response.headers.set('Cache-Control', 'private, no-cache');
    }

    return response;
});

const server = serve(
    {
        fetch: app.fetch,
        hostname: '::',
        port: Number(process.env['ALN_PORT'] ?? process.env['PORT'] ?? DEFAULT_PORT),
    },
    (address: AddressInfo) => {
        logger.info({ port: address.port }, 'server.started');
    },
);

const stop = async (signal: NodeJS.Signals) => {
    logger.info({ signal }, 'server.draining');

    setTimeout(() => {
        logger.error({ deadline_ms: DRAIN_DEADLINE_MS }, 'server.drain_timed_out');
        process.exit(1);
    }, DRAIN_DEADLINE_MS).unref();

    const { promise: closed, resolve: markClosed } = Promise.withResolvers<void>();

    server.close(() => {
        markClosed();
    });
    await closed;

    const [flushed, disconnected] = await Promise.allSettled([
        flushTraces(),
        serverBuild.entry.module.closeDatabase(DATABASE_CLOSE_SECONDS),
    ]);

    if (flushed.status === 'rejected') {
        logger.warn({ err: flushed.reason }, 'server.traces_lost');
    }

    if (disconnected.status === 'rejected') {
        logger.warn({ err: disconnected.reason }, 'server.database_close_failed');
    }

    logger.info({}, 'server.stopped');
    process.exit(0);
};

for (const signal of ['SIGTERM', 'SIGINT'] as const) {
    process.once(signal, () => {
        stop(signal).catch((error: unknown) => {
            logger.error({ err: error }, 'server.stop_failed');
            process.exit(1);
        });
    });
}
