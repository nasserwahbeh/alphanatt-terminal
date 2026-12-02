import { AsyncLocalStorage } from 'node:async_hooks';

const storage = new AsyncLocalStorage<RequestContext>();

export interface RequestContext {
    /** Opaque ID accepted from `X-Request-ID` or minted at the edge. */
    requestId: string;
}

/** Executes `callback` with a request context every log line inside it inherits. */
export const withRequestContext = <T>(context: RequestContext, callback: () => T): T =>
    storage.run(context, callback);

/** The active request context, or `undefined` outside a request. */
export const getRequestContext = (): RequestContext | undefined => storage.getStore();
