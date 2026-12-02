import { createLogger } from '@alphanatt/tracing';
import { connectDatabase } from './database.ts';
import { loadEnvironment } from './environment.ts';
import { createHealthRoutes } from './http/health.ts';
import { listen } from './http/listen.ts';
import { createJobs } from './jobs/index.ts';
import { Scheduler } from './jobs/scheduler.ts';

const DEFAULT_PORT = 8081;

/** Connections left for queries once every job holds the one its lock lives on. */
const QUERY_CONNECTIONS = 6;

const environment = loadEnvironment();
const logger = createLogger({ service: 'market-worker', level: environment.logLevel, redact: [] });
const shutdown = new AbortController();
const jobs = createJobs(shutdown.signal);
const postgres = connectDatabase({
    url: environment.databaseUrl,
    applicationName: 'market-worker',
    maxConnections: jobs.length + QUERY_CONNECTIONS,
});
const scheduler = new Scheduler(postgres, logger, shutdown);

scheduler.start(jobs);
listen({
    app: createHealthRoutes(postgres, environment),
    port: environment.port ?? DEFAULT_PORT,
    logger,
    postgres,
    drain: () => scheduler.stop(),
});
