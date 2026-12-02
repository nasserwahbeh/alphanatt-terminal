import { createMarketClient } from '@alphanatt/market-sdk';
import { getRequestContext } from '@alphanatt/tracing';
import { environment } from './environment';
import { logger } from './logger';

const TIMEOUT_MS = 5000;

interface MarketResult<Payload> {
    // eslint-disable-next-line id-denylist -- field name fixed by openapi-fetch
    data?: Payload;
    response: Response;
}

/** Server-side client for the market service. */
export const market = createMarketClient({
    baseUrl: environment.marketApiUrl,
    fetch: (request) => fetch(request, { signal: AbortSignal.timeout(TIMEOUT_MS) }),
});

market.use({
    onRequest: ({ request }) => {
        const requestId = getRequestContext()?.requestId;

        if (requestId) {
            request.headers.set('x-request-id', requestId);
        }

        return request;
    },
    onError: ({ error }) => {
        logger.error({ err: error }, 'market.unreachable');

        return Response.json(null, { status: 503 });
    },
});

/** Unwraps a market response, throwing the status a route's error boundary renders. */
export const readMarket = async <Payload>(
    request: Promise<MarketResult<Payload>>,
): Promise<Payload> => {
    const { data: payload, response } = await request;

    if (payload === undefined) {
        // React Router renders a thrown Response through the nearest ErrorBoundary.
        // eslint-disable-next-line @typescript-eslint/only-throw-error
        throw new Response(null, { status: response.status });
    }

    return payload;
};
