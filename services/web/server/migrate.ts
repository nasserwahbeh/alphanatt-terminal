import { resolve } from 'node:path';
import { Postgres } from '@alphanatt/postgres';
import { createLogger } from '@alphanatt/tracing';
import { z } from 'zod';
import * as schema from '../database/schema';

const MIGRATION_TIMEOUT_MS = 60_000;

const logger = createLogger({ service: 'web-migrate', level: 'info', redact: [] });
const url = z.url().parse(process.env['ALN_DATABASE_URL']);

const database = new Postgres({
    url,
    schema,
    applicationName: 'web-migrate',
    maxConnections: 1,
    statementTimeoutMs: MIGRATION_TIMEOUT_MS,
});

await database.migrate({ folder: resolve('drizzle'), table: 'auth_migrations' });
await database.close(5);

logger.info({}, 'migrations.applied');
