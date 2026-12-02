import { OpenAPIHono } from '@hono/zod-openapi';
import { compress } from 'hono/compress';
import { etag } from 'hono/etag';
import { secureHeaders } from 'hono/secure-headers';
import { z } from 'zod';
import type { Logger } from '@alphanatt/tracing';
import { DOCUMENT_CONFIG } from './contract/document.ts';
import type { MarketPostgres } from './database.ts';
import type { Environment } from './environment.ts';
import { createHealthRoutes } from './http/health.ts';
import { allowCaching, logRequests, attachRequestContext } from './http/middleware.ts';
import { createErrorResponder, respondWithProblem } from './http/problems.ts';
import { registerAssetRoutes } from './routes/assets.ts';
import { registerLiquidationMapRoute } from './routes/liquidation-map.ts';
import { registerModelRoutes } from './routes/models.ts';
import { registerOptionRoutes } from './routes/options.ts';
import { registerOverviewRoute } from './routes/overview.ts';

const QUOTE_MAX_AGE_SECONDS = 10;
const SERIES_MAX_AGE_SECONDS = 60;
const QUOTE_PATHS = ['/v1/overview', '/v1/assets', '/v1/assets/:symbol/candles'];
const SERIES_PATHS = [
    '/v1/liquidation-map',
    '/v1/volatility-surface',
    '/v1/gamma-exposure',
    '/v1/seasonality',
    '/v1/market-regime',
    '/v1/market-breadth',
    '/v1/vwap-momentum',
    '/v1/volatility-adjusted-momentum',
    '/v1/power-law',
    '/v1/dca-valuation',
];

export interface AppOptions {
    postgres: MarketPostgres;
    environment: Environment;
    logger: Logger;
}

/** The public market API. Every response is read from Postgres, never from a venue. */
export const createApp = ({ postgres, environment, logger }: AppOptions): OpenAPIHono => {
    const app = new OpenAPIHono({
        defaultHook: (result, ctx) =>
            result.success
                ? undefined
                : respondWithProblem(ctx, 422, z.prettifyError(result.error)),
    });

    app.use(attachRequestContext, secureHeaders());
    app.route('/', createHealthRoutes(postgres, environment));
    app.use(logRequests(logger), compress(), etag());

    for (const path of QUOTE_PATHS) {
        app.use(path, allowCaching(QUOTE_MAX_AGE_SECONDS));
    }

    for (const path of SERIES_PATHS) {
        app.use(path, allowCaching(SERIES_MAX_AGE_SECONDS));
    }

    registerOverviewRoute(app, postgres.db);
    registerAssetRoutes(app, postgres.db);
    registerLiquidationMapRoute(app, postgres.db);
    registerOptionRoutes(app, postgres.db);
    registerModelRoutes(app, postgres.db);

    app.doc31('/openapi.json', DOCUMENT_CONFIG);
    app.notFound((ctx) => respondWithProblem(ctx, 404, 'No such resource.'));
    app.onError(createErrorResponder(logger));

    return app;
};
