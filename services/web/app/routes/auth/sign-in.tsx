import { data as respond, Form, Link, redirect, useLocation, useNavigation } from 'react-router';
import { z } from 'zod';
import { Button } from '~/components/button';
import { FormAlert } from '~/components/form-alert';
import { PasswordField } from '~/components/password-field';
import { TextField } from '~/components/text-field';
import { ProviderId, SignInForm } from '~/modules/account/credentials';
import { getFieldErrors } from '~/modules/account/field-errors';
import type { FieldErrors } from '~/modules/account/field-errors';
import { getNextPath } from '~/modules/account/next-path';
import { ProviderButtons } from '~/modules/account/provider-buttons';
import { useFocusOnError } from '~/modules/account/use-focus-on-error';
import { enabledProviders, forwardCookies, postToAuth } from '~/server/auth';
import { readAuthFailure } from '~/server/auth-failure';
import type { Route } from './+types/sign-in';

export { RouteError as ErrorBoundary } from '~/components/route-error';

const AUTHENTICATED_PATH = '/';

const FORM_ERRORS: Partial<Record<string, string>> = {
    INVALID_EMAIL_OR_PASSWORD: 'That email and password do not match an account.',
    RATE_LIMITED: 'Too many attempts. Wait a minute, then try again.',
};

/** Looked up with a code from the URL. An object would also answer for `constructor`. */
const PROVIDER_ERRORS = new Map([
    [
        'account_not_linked',
        'An account with that email already exists. Sign in with your password, then connect the provider from your account page.',
    ],
    ['access_denied', 'Sign-in was cancelled.'],
    ['email_not_found', 'The provider did not share an email address.'],
    ['email_not_verified', 'Verify your email address with the provider first.'],
]);

const FALLBACK_ERROR = 'Sign-in failed. Try again in a moment.';

const SocialRedirect = z.object({ url: z.url() });

interface SignInFailure {
    email: string;
    fieldErrors: FieldErrors;
    formError: string | null;
}

export const meta: Route.MetaFunction = () => [
    { title: 'Sign in · AlphaNatt' },
    { name: 'robots', content: 'noindex' },
];

export const loader = ({ request }: Route.LoaderArgs) => {
    const errorCode = new URL(request.url).searchParams.get('error');

    return {
        providers: ProviderId.options.filter((provider) => enabledProviders[provider]),
        providerError: errorCode ? (PROVIDER_ERRORS.get(errorCode) ?? FALLBACK_ERROR) : null,
    };
};

const fail = (status: number, failure: SignInFailure) => respond(failure, { status });

export const action = async ({ request }: Route.ActionArgs) => {
    const submission = Object.fromEntries(await request.formData());
    const nextPath = getNextPath(request.url, AUTHENTICATED_PATH);
    const provider = ProviderId.safeParse(submission['provider']);

    if (provider.success) {
        const response = await postToAuth(request, '/sign-in/social', {
            provider: provider.data,
            callbackURL: nextPath,
            errorCallbackURL: `/sign-in?${new URLSearchParams({ next: nextPath }).toString()}`,
            disableRedirect: true,
        });

        if (!response.ok) {
            return fail(response.status, {
                email: '',
                fieldErrors: {},
                formError: FORM_ERRORS[await readAuthFailure(response)] ?? FALLBACK_ERROR,
            });
        }

        const { url } = SocialRedirect.parse(await response.json());

        return redirect(url, { headers: forwardCookies(response) });
    }

    const credentials = SignInForm.safeParse(submission);

    if (!credentials.success) {
        return fail(422, {
            email: typeof submission['email'] === 'string' ? submission['email'] : '',
            fieldErrors: getFieldErrors(credentials.error),
            formError: null,
        });
    }

    const response = await postToAuth(request, '/sign-in/email', credentials.data);

    if (!response.ok) {
        return fail(response.status, {
            email: credentials.data.email,
            fieldErrors: {},
            formError: FORM_ERRORS[await readAuthFailure(response)] ?? FALLBACK_ERROR,
        });
    }

    return redirect(nextPath, { headers: forwardCookies(response) });
};

export default function SignInRoute({ loaderData, actionData }: Route.ComponentProps) {
    const navigation = useNavigation();
    const formRef = useFocusOnError(actionData);
    const { search } = useLocation();
    const formError = actionData?.formError ?? loaderData.providerError;
    const isSubmitting = navigation.formData?.has('password') ?? false;

    return (
        <>
            <div className="grid gap-1">
                <h1 className="text-aln-headline font-semibold">Sign in</h1>
                <p className="text-aln-text-secondary">
                    New here?{' '}
                    <Link
                        to={`/sign-up${search}`}
                        className="text-aln-text underline underline-offset-4"
                    >
                        Create an account
                    </Link>
                </p>
            </div>

            <ProviderButtons providers={loaderData.providers} />

            <Form ref={formRef} method="post" noValidate className="grid gap-4">
                {formError && <FormAlert>{formError}</FormAlert>}
                <TextField
                    label="Email"
                    name="email"
                    type="email"
                    autoComplete="username"
                    required
                    defaultValue={actionData?.email}
                    error={actionData?.fieldErrors['email']}
                />
                <PasswordField
                    label="Password"
                    name="password"
                    autoComplete="current-password"
                    required
                    error={actionData?.fieldErrors['password']}
                />
                <Button type="submit" variant="primary" size="medium" isPending={isSubmitting}>
                    Sign in
                </Button>
            </Form>
        </>
    );
}
