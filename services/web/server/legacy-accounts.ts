import { z } from 'zod';
import type { account, user } from '../database/schema';

type UserInsert = typeof user.$inferInsert;
type AccountInsert = typeof account.$inferInsert;

const FALLBACK_NAME = 'Member';

export const LegacyUser = z.object({
    id: z.string().min(1),
    name: z.string().nullable(),
    email: z.string().nullable(),
    emailVerified: z.coerce.date().nullable(),
    image: z.string().nullable(),
    password: z.string().nullable(),
    createdAt: z.coerce.date(),
    updatedAt: z.coerce.date(),
});

export type LegacyUser = z.infer<typeof LegacyUser>;

export const LegacyProviderAccount = z.object({
    id: z.string().min(1),
    userId: z.string().min(1),
    provider: z.enum(['google', 'github']),
    providerAccountId: z.string().min(1),
    createdAt: z.coerce.date(),
    updatedAt: z.coerce.date(),
});

export type LegacyProviderAccount = z.infer<typeof LegacyProviderAccount>;

/** Maps a legacy user. Returns `null` for rows without an email, which can no longer sign in. */
export const mapUser = (legacyUser: LegacyUser): UserInsert | null => {
    const email = legacyUser.email?.trim().toLowerCase();

    if (!email) {
        return null;
    }

    return {
        id: legacyUser.id,
        name: legacyUser.name?.trim() || (email.split('@')[0] ?? FALLBACK_NAME),
        email,
        emailVerified: legacyUser.emailVerified !== null,
        image: legacyUser.image,
        createdAt: legacyUser.createdAt,
        updatedAt: legacyUser.updatedAt,
    };
};

/** Carries over the bcrypt hash of a legacy user who had a password. */
export const mapPasswordAccount = (legacyUser: LegacyUser): AccountInsert | null => {
    if (!legacyUser.password) {
        return null;
    }

    return {
        id: `credential:${legacyUser.id}`,
        accountId: legacyUser.id,
        providerId: 'credential',
        userId: legacyUser.id,
        password: legacyUser.password,
        createdAt: legacyUser.createdAt,
        updatedAt: legacyUser.updatedAt,
    };
};

/** Carries over who a provider account belongs to, without its tokens. */
export const mapProviderAccount = (legacyAccount: LegacyProviderAccount): AccountInsert => ({
    id: legacyAccount.id,
    accountId: legacyAccount.providerAccountId,
    providerId: legacyAccount.provider,
    userId: legacyAccount.userId,
    createdAt: legacyAccount.createdAt,
    updatedAt: legacyAccount.updatedAt,
});
