import { Postgres } from '@alphanatt/postgres';
import { createLogger } from '@alphanatt/tracing';
import { eq, inArray, sql } from 'drizzle-orm';
import { z } from 'zod';
import * as schema from '../database/schema';
import {
    LegacyProviderAccount,
    LegacyUser,
    mapPasswordAccount,
    mapProviderAccount,
    mapUser,
} from './legacy-accounts';

const IMPORT_NAME = 'legacy_accounts';
const BATCH_SIZE = 500;
const STATEMENT_TIMEOUT_MS = 30_000;
const CLOSE_TIMEOUT_SECONDS = 5;

const Environment = z.object({
    ALN_DATABASE_URL: z.url(),
    ALN_LEGACY_DATABASE_URL: z.union([z.url(), z.literal('')]).optional(),
});

const logger = createLogger({ service: 'web-import', level: 'info', redact: [] });
const environment = Environment.parse(process.env);

type AccountsDatabase = Postgres<typeof schema>;
type LegacyDatabase = Postgres<Record<string, never>>;

const isPresent = <T>(value: T | null): value is T => value !== null;

const importUserPage = async (
    legacy: LegacyDatabase,
    current: AccountsDatabase,
    afterId: string,
) => {
    const rows = await legacy.db.execute(sql`
        select id, name, email, image, password,
            "emailVerified" at time zone 'UTC' as "emailVerified",
            "createdAt" at time zone 'UTC' as "createdAt",
            "updatedAt" at time zone 'UTC' as "updatedAt"
        from "User" where id > ${afterId} order by id limit ${BATCH_SIZE}
    `);
    const legacyUsers = z.array(LegacyUser).parse([...rows]);
    const users = legacyUsers.map(mapUser).filter(isPresent);

    if (users.length === 0) {
        return { lastId: legacyUsers.at(-1)?.id, importedUsers: 0, importedAccounts: 0 };
    }

    const insertedUsers = await current.db
        .insert(schema.user)
        .values(users)
        .onConflictDoNothing()
        .returning({ id: schema.user.id });

    // Only users created by this pass, so a password changed since the import is never reverted.
    const insertedIds = new Set(insertedUsers.map(({ id }) => id));
    const passwordAccounts = legacyUsers
        .filter(({ id }) => insertedIds.has(id))
        .map(mapPasswordAccount)
        .filter(isPresent);

    const insertedAccounts =
        passwordAccounts.length === 0
            ? []
            : await current.db
                  .insert(schema.account)
                  .values(passwordAccounts)
                  .onConflictDoNothing()
                  .returning({ id: schema.account.id });

    return {
        lastId: legacyUsers.at(-1)?.id,
        importedUsers: insertedUsers.length,
        importedAccounts: insertedAccounts.length,
    };
};

const importProviderPage = async (
    legacy: LegacyDatabase,
    current: AccountsDatabase,
    afterId: string,
) => {
    const rows = await legacy.db.execute(sql`
        select id, "userId", provider, "providerAccountId",
            "createdAt" at time zone 'UTC' as "createdAt",
            "updatedAt" at time zone 'UTC' as "updatedAt"
        from "Account"
        where provider in ('google', 'github') and id > ${afterId}
        order by id limit ${BATCH_SIZE}
    `);
    const legacyAccounts = z.array(LegacyProviderAccount).parse([...rows]);

    if (legacyAccounts.length === 0) {
        return { lastId: undefined, importedAccounts: 0 };
    }

    const owners = await current.db
        .select({ id: schema.user.id })
        .from(schema.user)
        .where(
            inArray(
                schema.user.id,
                legacyAccounts.map(({ userId }) => userId),
            ),
        );
    const ownerIds = new Set(owners.map(({ id }) => id));
    const accounts = legacyAccounts
        .filter(({ userId }) => ownerIds.has(userId))
        .map(mapProviderAccount);

    const insertedAccounts =
        accounts.length === 0
            ? []
            : await current.db
                  .insert(schema.account)
                  .values(accounts)
                  .onConflictDoNothing()
                  .returning({ id: schema.account.id });

    return { lastId: legacyAccounts.at(-1)?.id, importedAccounts: insertedAccounts.length };
};

const importAccounts = async (legacy: LegacyDatabase, current: AccountsDatabase) => {
    const [finished] = await current.db
        .select()
        .from(schema.completedImport)
        .where(eq(schema.completedImport.name, IMPORT_NAME));

    if (finished) {
        logger.info({ completed_at: finished.completedAt }, 'legacy_accounts.already_imported');

        return;
    }

    let userCount = 0;
    let passwordCount = 0;
    let providerCount = 0;
    let userCursor: string | undefined = '';
    let providerCursor: string | undefined = '';

    while (userCursor !== undefined) {
        const page = await importUserPage(legacy, current, userCursor);

        userCount += page.importedUsers;
        passwordCount += page.importedAccounts;
        userCursor = page.lastId;
    }

    while (providerCursor !== undefined) {
        const page = await importProviderPage(legacy, current, providerCursor);

        providerCount += page.importedAccounts;
        providerCursor = page.lastId;
    }

    await current.db.insert(schema.completedImport).values({ name: IMPORT_NAME });

    logger.info(
        { users: userCount, passwords: passwordCount, providers: providerCount },
        'legacy_accounts.imported',
    );
};

if (environment.ALN_LEGACY_DATABASE_URL) {
    const legacy = new Postgres({
        url: environment.ALN_LEGACY_DATABASE_URL,
        schema: {},
        applicationName: 'web-import',
        maxConnections: 1,
        statementTimeoutMs: STATEMENT_TIMEOUT_MS,
    });
    const current = new Postgres({
        url: environment.ALN_DATABASE_URL,
        schema,
        applicationName: 'web-import',
        maxConnections: 1,
        statementTimeoutMs: STATEMENT_TIMEOUT_MS,
    });

    try {
        await importAccounts(legacy, current);
    } finally {
        await legacy.close(CLOSE_TIMEOUT_SECONDS);
        await current.close(CLOSE_TIMEOUT_SECONDS);
    }
} else {
    logger.info({}, 'legacy_accounts.skipped');
}
