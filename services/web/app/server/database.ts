import { Postgres } from '@alphanatt/postgres';
import * as schema from '~database/schema';
import { environment } from './environment';

/** Pool for the `auth` schema this service owns. */
export const database = new Postgres({
    url: environment.databaseUrl,
    schema,
    applicationName: 'web',
    maxConnections: 5,
    statementTimeoutMs: 5000,
});
