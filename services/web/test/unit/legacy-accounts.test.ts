import { describe, expect, it } from 'vitest';
import { mapPasswordAccount, mapProviderAccount, mapUser } from '../../server/legacy-accounts';
import type { LegacyUser } from '../../server/legacy-accounts';

const CREATED_AT = new Date('2025-12-01T00:00:00Z');

const LEGACY_USER: LegacyUser = {
    id: 'user-1',
    name: null,
    email: 'Ada@Example.com',
    emailVerified: null,
    image: null,
    password: '$2b$12$hash',
    createdAt: CREATED_AT,
    updatedAt: CREATED_AT,
};

describe('mapUser', () => {
    it('lowercases the email and derives a missing name from it', () => {
        expect(mapUser(LEGACY_USER)).toMatchObject({
            id: 'user-1',
            email: 'ada@example.com',
            name: 'ada',
            emailVerified: false,
        });
    });

    it('skips users without an email', () => {
        expect(mapUser({ ...LEGACY_USER, email: null })).toBeNull();
    });
});

describe('mapPasswordAccount', () => {
    it('keeps the hash under a credential account owned by the user', () => {
        expect(mapPasswordAccount(LEGACY_USER)).toMatchObject({
            providerId: 'credential',
            accountId: 'user-1',
            userId: 'user-1',
            password: '$2b$12$hash',
        });
    });

    it('skips users who only ever used a provider', () => {
        expect(mapPasswordAccount({ ...LEGACY_USER, password: null })).toBeNull();
    });
});

describe('mapProviderAccount', () => {
    it('keeps the identity and no tokens', () => {
        const mapped = mapProviderAccount({
            id: 'account-1',
            userId: 'user-1',
            provider: 'github',
            providerAccountId: '42',
            createdAt: CREATED_AT,
            updatedAt: CREATED_AT,
        });

        expect(mapped).toMatchObject({ providerId: 'github', accountId: '42', userId: 'user-1' });
        expect(mapped).not.toHaveProperty('accessToken');
    });
});
