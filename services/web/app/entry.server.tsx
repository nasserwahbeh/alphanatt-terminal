import { PassThrough } from 'node:stream';
import { createReadableStreamFromReadable } from '@react-router/node';
import { isbot } from 'isbot';
import { renderToPipeableStream } from 'react-dom/server';
import type { AppLoadContext, EntryContext } from 'react-router';
import { ServerRouter } from 'react-router';
import { NonceProvider } from './nonce';
import { database } from './server/database';
import { logger } from './server/logger';

export const streamTimeout = 8000;

const ABORT_GRACE_MS = 1000;

export default function handleDocumentRequest(
    request: Request,
    responseStatusCode: number,
    responseHeaders: Headers,
    routerContext: EntryContext,
    loadContext: AppLoadContext,
): Promise<Response> {
    const userAgent = request.headers.get('user-agent') ?? '';
    const readyEvent = isbot(userAgent) ? 'onAllReady' : 'onShellReady';

    return new Promise((resolve, reject) => {
        let status = responseStatusCode;
        let isShellRendered = false;

        const { pipe, abort } = renderToPipeableStream(
            <NonceProvider value={loadContext.nonce}>
                <ServerRouter
                    context={routerContext}
                    url={request.url}
                    {...(loadContext.nonce && { nonce: loadContext.nonce })}
                />
            </NonceProvider>,
            {
                nonce: loadContext.nonce,
                [readyEvent]: () => {
                    isShellRendered = true;

                    const body = new PassThrough();

                    responseHeaders.set('Content-Type', 'text/html; charset=utf-8');
                    resolve(
                        new Response(createReadableStreamFromReadable(body), {
                            headers: responseHeaders,
                            status,
                        }),
                    );
                    pipe(body);
                },
                onShellError: (error: unknown) => {
                    reject(error instanceof Error ? error : new Error('Shell render failed'));
                },
                onError: (error: unknown) => {
                    status = 500;

                    if (isShellRendered) {
                        logger.error({ err: error }, 'render.failed');
                    }
                },
            },
        );

        setTimeout(abort, streamTimeout + ABORT_GRACE_MS).unref();
    });
}

/** Lets the process that serves this build end the pool the build opened. */
export const closeDatabase = (timeoutSeconds: number) => database.close(timeoutSeconds);

export const handleError = (error: unknown, { request }: { request: Request }) => {
    if (!request.signal.aborted) {
        logger.error({ err: error, path: new URL(request.url).pathname }, 'request.failed');
    }
};
