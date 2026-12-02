import { sql } from 'drizzle-orm';
import { drizzle } from 'drizzle-orm/postgres-js';
import type { PostgresJsDatabase } from 'drizzle-orm/postgres-js';
import { migrate } from 'drizzle-orm/postgres-js/migrator';
import postgres from 'postgres';

const IDLE_TIMEOUT_SECONDS = 30;
const CONNECT_TIMEOUT_SECONDS = 10;

export interface PostgresOptions<Schema extends Record<string, unknown>> {
    /** Connection string. */
    url: string;
    /** Drizzle schema the client is typed against. */
    schema: Schema;
    /** `application_name` reported to the server. */
    applicationName: string;
    /** Upper bound on open connections for this process. */
    maxConnections: number;
    /** Server-side `statement_timeout`, sent in the startup packet. */
    statementTimeoutMs: number;
}

export interface MigrationOptions {
    /** Folder of drizzle-kit SQL migrations. */
    folder: string;
    /** Bookkeeping table, one per service sharing the database. */
    table: string;
}

/** Pooled Postgres connection with a typed Drizzle client. */
export class Postgres<Schema extends Record<string, unknown>> {
    readonly db: PostgresJsDatabase<Schema>;
    readonly #client: postgres.Sql;
    readonly #options: PostgresOptions<Schema>;

    constructor(options: PostgresOptions<Schema>) {
        this.#options = options;
        this.#client = this.#connect(options.maxConnections);
        this.db = drizzle(this.#client, { schema: options.schema });
    }

    /** Resolves when the server answers, rejects once `timeoutMs` elapses. */
    async ping(timeoutMs: number): Promise<void> {
        const { promise: deadline, reject } = Promise.withResolvers<never>();
        const timer = setTimeout(() => {
            reject(new Error('Postgres ping timed out'));
        }, timeoutMs);

        try {
            await Promise.race([this.db.execute(sql`select 1`), deadline]);
        } finally {
            clearTimeout(timer);
        }
    }

    /**
     * Applies pending forward-only migrations. Processes released together take turns, waiting up
     * to the statement timeout for each other.
     */
    async migrate({ folder, table }: MigrationOptions): Promise<void> {
        // A connection of its own, so a pool of one can still apply them while the lock is held.
        const session = this.#connect(1);

        try {
            await session`select pg_advisory_lock(hashtextextended(${`migrate:${table}`}, 0))`;
            await migrate(this.db, { migrationsFolder: folder, migrationsTable: table });
        } finally {
            await session.end();
        }
    }

    /**
     * Executes `callback` while holding the session advisory lock named `key`.
     * Resolves to `false` without calling it when another replica holds the lock.
     */
    async withLock(key: string, callback: () => Promise<void>): Promise<boolean> {
        const session = await this.#client.reserve();

        try {
            const [lock] = await session<{ acquired: boolean }[]>`
                select pg_try_advisory_lock(hashtextextended(${key}, 0)) as acquired
            `;

            if (!lock?.acquired) {
                return false;
            }

            try {
                await callback();
            } finally {
                await session`select pg_advisory_unlock(hashtextextended(${key}, 0))`;
            }

            return true;
        } finally {
            session.release();
        }
    }

    /** Drains the pool. */
    async close(timeoutSeconds: number): Promise<void> {
        await this.#client.end({ timeout: timeoutSeconds });
    }

    #connect(maxConnections: number): postgres.Sql {
        return postgres(this.#options.url, {
            max: maxConnections,
            idle_timeout: IDLE_TIMEOUT_SECONDS,
            connect_timeout: CONNECT_TIMEOUT_SECONDS,
            onnotice: () => undefined,
            connection: {
                application_name: this.#options.applicationName,
                statement_timeout: this.#options.statementTimeoutMs,
            },
        });
    }
}
