import { resolve } from 'node:path';
import { createLogger } from '@alphanatt/tracing';
import { connectDatabase } from './database.ts';
import { loadEnvironment } from './environment.ts';

const MIGRATIONS_FOLDER = resolve(import.meta.dirname, '../drizzle');
const MIGRATION_TIMEOUT_MS = 60_000;
const CLOSE_TIMEOUT_SECONDS = 5;

const environment = loadEnvironment();
const logger = createLogger({
    service: 'market-migrate',
    level: environment.logLevel,
    redact: [],
});
const postgres = connectDatabase({
    url: environment.databaseUrl,
    applicationName: 'market-migrate',
    maxConnections: 1,
    statementTimeoutMs: MIGRATION_TIMEOUT_MS,
});

try {
    await postgres.migrate({ folder: MIGRATIONS_FOLDER, table: 'market_migrations' });
    logger.info('migrations.applied');
} finally {
    await postgres.close(CLOSE_TIMEOUT_SECONDS);
}
