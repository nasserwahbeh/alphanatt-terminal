import { Postgres } from '@alphanatt/postgres';
import * as schema from './schema/index.ts';

const STATEMENT_TIMEOUT_MS = 5_000;

export type MarketPostgres = Postgres<typeof schema>;
export type MarketDatabase = MarketPostgres['db'];

export interface DatabaseOptions {
    url: string;
    applicationName: string;
    maxConnections: number;
    /** Longest a single statement may take. Defaults to the service-wide limit. */
    statementTimeoutMs?: number;
}

export const connectDatabase = (options: DatabaseOptions): MarketPostgres =>
    new Postgres({ statementTimeoutMs: STATEMENT_TIMEOUT_MS, ...options, schema });
