import {
    bigint,
    boolean,
    index,
    integer,
    pgSchema,
    text,
    timestamp,
    uniqueIndex,
} from 'drizzle-orm/pg-core';

export const authSchema = pgSchema('auth');

const createdAt = timestamp('created_at', { withTimezone: true }).notNull().defaultNow();
const updatedAt = timestamp('updated_at', { withTimezone: true }).notNull().defaultNow();

export const user = authSchema.table('users', {
    id: text().primaryKey(),
    name: text().notNull(),
    email: text().notNull().unique(),
    emailVerified: boolean('email_verified').notNull().default(false),
    image: text(),
    createdAt,
    updatedAt,
});

export const session = authSchema.table(
    'sessions',
    {
        id: text().primaryKey(),
        token: text().notNull().unique(),
        userId: text('user_id')
            .notNull()
            .references(() => user.id, { onDelete: 'cascade' }),
        expiresAt: timestamp('expires_at', { withTimezone: true }).notNull(),
        ipAddress: text('ip_address'),
        userAgent: text('user_agent'),
        createdAt,
        updatedAt,
    },
    (table) => [index().on(table.userId)],
);

export const account = authSchema.table(
    'accounts',
    {
        id: text().primaryKey(),
        accountId: text('account_id').notNull(),
        providerId: text('provider_id').notNull(),
        userId: text('user_id')
            .notNull()
            .references(() => user.id, { onDelete: 'cascade' }),
        accessToken: text('access_token'),
        refreshToken: text('refresh_token'),
        idToken: text('id_token'),
        accessTokenExpiresAt: timestamp('access_token_expires_at', { withTimezone: true }),
        refreshTokenExpiresAt: timestamp('refresh_token_expires_at', { withTimezone: true }),
        scope: text(),
        password: text(),
        createdAt,
        updatedAt,
    },
    (table) => [index().on(table.userId), uniqueIndex().on(table.providerId, table.accountId)],
);

export const verification = authSchema.table(
    'verifications',
    {
        id: text().primaryKey(),
        identifier: text().notNull(),
        value: text().notNull(),
        expiresAt: timestamp('expires_at', { withTimezone: true }).notNull(),
        createdAt,
        updatedAt,
    },
    (table) => [index().on(table.identifier)],
);

/** One-off imports that finished, so that deleted accounts are never brought back. */
export const completedImport = authSchema.table('completed_imports', {
    name: text().primaryKey(),
    completedAt: timestamp('completed_at', { withTimezone: true }).notNull().defaultNow(),
});

export const rateLimit = authSchema.table('rate_limits', {
    id: text().primaryKey(),
    key: text().notNull().unique(),
    count: integer().notNull(),
    lastRequest: bigint('last_request', { mode: 'number' }).notNull(),
});
