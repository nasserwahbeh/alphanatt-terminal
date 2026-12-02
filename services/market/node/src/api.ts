import { createLogger } from '@alphanatt/tracing';
import { createApp } from './app.ts';
import { connectDatabase } from './database.ts';
import { loadEnvironment } from './environment.ts';
import { listen } from './http/listen.ts';

const DEFAULT_PORT = 8080;
const MAX_CONNECTIONS = 10;

const environment = loadEnvironment();
const logger = createLogger({ service: 'market-api', level: environment.logLevel, redact: [] });
const postgres = connectDatabase({
    url: environment.databaseUrl,
    applicationName: 'market-api',
    maxConnections: MAX_CONNECTIONS,
});

listen({
    app: createApp({ postgres, environment, logger }),
    port: environment.port ?? DEFAULT_PORT,
    logger,
    postgres,
});
