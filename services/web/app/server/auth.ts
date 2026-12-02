import { compare } from 'bcryptjs';
import { betterAuth } from 'better-auth';
import { drizzleAdapter } from 'better-auth/adapters/drizzle';
import { hashPassword, verifyPassword } from 'better-auth/crypto';
import * as schema from '~database/schema';
import { MAX_PASSWORD_LENGTH, MIN_PASSWORD_LENGTH } from '~/modules/account/password-length';
import { database } from './database';
import { environment } from './environment';

const BCRYPT_PREFIX = '$2';
const SESSION_LIFETIME_SECONDS = 60 * 60 * 24 * 30;
const SESSION_REFRESH_SECONDS = 60 * 60 * 24;
/** Password attempts one address gets before it has to pause for a minute. */
const PASSWORD_RATE_LIMIT = { window: 60, max: 10 };

export const auth = betterAuth({
    appName: 'AlphaNatt Terminal',
    baseURL: environment.publicUrl,
    secret: environment.authSecret,
    database: drizzleAdapter(database.db, { provider: 'pg', schema }),
    socialProviders: {
        ...(environment.google && { google: environment.google }),
        ...(environment.github && { github: environment.github }),
    },
    emailAndPassword: {
        enabled: true,
        minPasswordLength: MIN_PASSWORD_LENGTH,
        maxPasswordLength: MAX_PASSWORD_LENGTH,
        password: {
            hash: hashPassword,
            // Accounts created before the rebuild carry bcrypt hashes.
            verify: ({ hash, password }) =>
                hash.startsWith(BCRYPT_PREFIX)
                    ? compare(password, hash)
                    : verifyPassword({ hash, password }),
        },
    },
    user: { deleteUser: { enabled: true } },
    account: {
        updateAccountOnSignIn: false,
        // Nobody can squat an address: an account joins by email only when both the provider and
        // the existing account have proven it. `trustedProviders` would waive the provider's half.
        accountLinking: { enabled: true, requireLocalEmailVerified: true },
    },
    databaseHooks: {
        account: {
            create: {
                // Providers are used to identify people, never to call their APIs.
                before: (account) =>
                    Promise.resolve({
                        // eslint-disable-next-line id-denylist -- field name fixed by better-auth
                        data: {
                            ...account,
                            accessToken: null,
                            refreshToken: null,
                            idToken: null,
                        },
                    }),
            },
        },
    },
    session: {
        expiresIn: SESSION_LIFETIME_SECONDS,
        updateAge: SESSION_REFRESH_SECONDS,
    },
    rateLimit: {
        enabled: environment.isProduction,
        storage: 'database',
        customRules: {
            '/sign-in/email': PASSWORD_RATE_LIMIT,
            '/sign-up/email': PASSWORD_RATE_LIMIT,
            '/change-password': PASSWORD_RATE_LIMIT,
            '/delete-user': PASSWORD_RATE_LIMIT,
        },
    },
    onAPIError: { errorURL: '/sign-in' },
    advanced: { ipAddress: { ipAddressHeaders: ['x-real-ip', 'x-forwarded-for'] } },
    telemetry: { enabled: false },
});

/** Sign-in providers with credentials configured on this deployment. */
export const enabledProviders = {
    google: environment.google !== undefined,
    github: environment.github !== undefined,
};

/**
 * Posts to a better-auth endpoint on behalf of a form submission.
 * Goes through the handler, so its rate limits and origin checks apply to our forms too.
 */
export const postToAuth = (
    request: Request,
    path: string,
    payload: Record<string, unknown>,
): Promise<Response> => {
    const headers = new Headers(request.headers);

    headers.delete('content-length');
    headers.set('content-type', 'application/json');

    return auth.handler(
        new Request(new URL(`/api/auth${path}`, environment.publicUrl), {
            method: 'POST',
            headers,
            body: JSON.stringify(payload),
        }),
    );
};

/** Copies the session cookies of an auth response onto a redirect or data response. */
export const forwardCookies = (response: Pick<Response, 'headers'>): Headers =>
    response.headers.getSetCookie().reduce((headers, cookie) => {
        headers.append('Set-Cookie', cookie);

        return headers;
    }, new Headers());

/**
 * The session of a request, or `null` for a visitor.
 * Reading a session can extend it. Loaders send `headers` back, or the cookie expires on its
 * original date however often the person returns.
 */
export const readSession = async (request: Request) => {
    const refreshed = await auth.api.getSession({ headers: request.headers, returnHeaders: true });

    return { session: refreshed.response, headers: forwardCookies(refreshed) };
};
