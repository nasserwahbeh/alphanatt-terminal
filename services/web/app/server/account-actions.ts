import { data as respond, redirect } from 'react-router';
import { z } from 'zod';
import type { AccountResult } from '~/modules/account/account-result';
import { AccountForm } from '~/modules/account/credentials';
import type { AccountIntent } from '~/modules/account/credentials';
import { getFieldErrors } from '~/modules/account/field-errors';
import { forwardCookies, postToAuth } from './auth';
import { readAuthFailure } from './auth-failure';

type AccountChange = z.infer<typeof AccountForm>;

interface AuthCall {
    path: string;
    payload: Record<string, unknown>;
}

const ACCOUNT_PATH = '/account';
const FALLBACK_ERROR = 'The change was not saved. Try again in a moment.';

const FORM_ERRORS: Partial<Record<string, string>> = {
    RATE_LIMITED: 'Too many attempts. Wait a minute, then try again.',
    SESSION_EXPIRED: 'For safety, sign out and back in, then delete the account.',
};

const CONFIRMATIONS: Partial<Record<AccountIntent, string>> = {
    rename: 'Name saved',
    'change-password': 'Password changed. Other devices were signed out.',
    'revoke-other-sessions': 'Other devices signed out',
};

/** Field that holds the password a change re-checks. */
const PASSWORD_FIELDS: Partial<Record<AccountIntent, string>> = {
    'change-password': 'currentPassword',
    delete: 'password',
};

const ProviderRedirect = z.object({ url: z.url() });

const describeCall = (change: AccountChange): AuthCall => {
    switch (change.intent) {
        case 'rename':
            return { path: '/update-user', payload: { name: change.name } };
        case 'change-password':
            return {
                path: '/change-password',
                payload: {
                    currentPassword: change.currentPassword,
                    newPassword: change.newPassword,
                    revokeOtherSessions: true,
                },
            };
        case 'link-provider':
            return {
                path: '/link-social',
                payload: {
                    provider: change.provider,
                    callbackURL: ACCOUNT_PATH,
                    errorCallbackURL: ACCOUNT_PATH,
                    disableRedirect: true,
                },
            };
        case 'revoke-other-sessions':
            return { path: '/revoke-other-sessions', payload: {} };
        case 'delete':
            return {
                path: '/delete-user',
                payload: change.password ? { password: change.password } : {},
            };
    }
};

const describeFailure = (intent: AccountIntent, code: string): AccountResult => {
    const passwordField = PASSWORD_FIELDS[intent];

    if (code === 'INVALID_PASSWORD' && passwordField) {
        return {
            intent,
            fieldErrors: { [passwordField]: 'That is not your current password' },
            formError: null,
            confirmation: null,
        };
    }

    return {
        intent,
        fieldErrors: {},
        formError: FORM_ERRORS[code] ?? FALLBACK_ERROR,
        confirmation: null,
    };
};

/** Applies one submitted account change through the auth service. */
export const applyAccountChange = async (request: Request) => {
    const submission = AccountForm.safeParse(Object.fromEntries(await request.formData()));

    if (!submission.success) {
        const result: AccountResult = {
            intent: null,
            fieldErrors: getFieldErrors(submission.error),
            formError: null,
            confirmation: null,
        };

        return respond(result, { status: 422 });
    }

    const change = submission.data;
    const { path, payload } = describeCall(change);
    const response = await postToAuth(request, path, payload);

    if (response.status === 401) {
        return redirect(`/sign-in?next=${ACCOUNT_PATH}`);
    }

    if (!response.ok) {
        const code = await readAuthFailure(response);

        return respond(describeFailure(change.intent, code), { status: response.status });
    }

    const headers = forwardCookies(response);

    if (change.intent === 'delete') {
        return redirect('/', { headers });
    }

    if (change.intent === 'link-provider') {
        const { url } = ProviderRedirect.parse(await response.json());

        return redirect(url, { headers });
    }

    const result: AccountResult = {
        intent: change.intent,
        fieldErrors: {},
        formError: null,
        confirmation: CONFIRMATIONS[change.intent] ?? null,
    };

    return respond(result, { headers });
};
