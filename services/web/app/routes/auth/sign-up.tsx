import { data as respond, Form, Link, redirect, useLocation, useNavigation } from 'react-router';
import { Button } from '~/components/button';
import { FormAlert } from '~/components/form-alert';
import { PasswordField } from '~/components/password-field';
import { TextField } from '~/components/text-field';
import { ProviderId, SignUpForm } from '~/modules/account/credentials';
import { getFieldErrors } from '~/modules/account/field-errors';
import type { FieldErrors } from '~/modules/account/field-errors';
import { getNextPath } from '~/modules/account/next-path';
import { MIN_PASSWORD_LENGTH } from '~/modules/account/password-length';
import { ProviderButtons } from '~/modules/account/provider-buttons';
import { useFocusOnError } from '~/modules/account/use-focus-on-error';
import { enabledProviders, forwardCookies, postToAuth } from '~/server/auth';
import { readAuthFailure } from '~/server/auth-failure';
import type { Route } from './+types/sign-up';

export { RouteError as ErrorBoundary } from '~/components/route-error';

const REGISTERED_PATH = '/';
const DUPLICATE_EMAIL_CODE = 'USER_ALREADY_EXISTS_USE_ANOTHER_EMAIL';
const FALLBACK_ERROR = 'The account could not be created. Try again in a moment.';
const RATE_LIMIT_ERROR = 'Too many attempts. Wait a minute, then try again.';

interface SignUpFailure {
    name: string;
    email: string;
    fieldErrors: FieldErrors;
    formError: string | null;
}

export const meta: Route.MetaFunction = () => [
    { title: 'Create account · AlphaNatt' },
    { name: 'robots', content: 'noindex' },
];

export const loader = () => ({
    providers: ProviderId.options.filter((provider) => enabledProviders[provider]),
});

const readText = (value: FormDataEntryValue | undefined) =>
    typeof value === 'string' ? value : '';

const fail = (status: number, failure: SignUpFailure) => respond(failure, { status });

export const action = async ({ request }: Route.ActionArgs) => {
    const submission = Object.fromEntries(await request.formData());
    const registration = SignUpForm.safeParse(submission);
    const typedValues = {
        name: readText(submission['name']),
        email: readText(submission['email']),
    };

    if (!registration.success) {
        return fail(422, {
            ...typedValues,
            fieldErrors: getFieldErrors(registration.error),
            formError: null,
        });
    }

    const response = await postToAuth(request, '/sign-up/email', registration.data);

    if (response.ok) {
        return redirect(getNextPath(request.url, REGISTERED_PATH), {
            headers: forwardCookies(response),
        });
    }

    const code = await readAuthFailure(response);

    if (code === DUPLICATE_EMAIL_CODE) {
        return fail(409, {
            ...typedValues,
            fieldErrors: { email: 'This email already has an account. Sign in instead.' },
            formError: null,
        });
    }

    return fail(response.status, {
        ...typedValues,
        fieldErrors: {},
        formError: code === 'RATE_LIMITED' ? RATE_LIMIT_ERROR : FALLBACK_ERROR,
    });
};

export default function SignUpRoute({ loaderData, actionData }: Route.ComponentProps) {
    const navigation = useNavigation();
    const { search } = useLocation();
    const formRef = useFocusOnError(actionData);
    const isSubmitting = navigation.formData?.has('password') ?? false;

    return (
        <>
            <div className="grid gap-1">
                <h1 className="text-aln-headline font-semibold">Create an account</h1>
                <p className="text-pretty text-aln-text-secondary">
                    Optional and free. Every chart and indicator works without one.
                </p>
            </div>

            <ProviderButtons providers={loaderData.providers} />

            <Form ref={formRef} method="post" noValidate className="grid gap-4">
                {actionData?.formError && <FormAlert>{actionData.formError}</FormAlert>}
                <TextField
                    label="Name"
                    name="name"
                    autoComplete="name"
                    required
                    defaultValue={actionData?.name}
                    error={actionData?.fieldErrors['name']}
                />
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
                    autoComplete="new-password"
                    required
                    hint={`At least ${MIN_PASSWORD_LENGTH} characters`}
                    error={actionData?.fieldErrors['password']}
                />
                <Button type="submit" variant="primary" size="medium" isPending={isSubmitting}>
                    Create account
                </Button>
            </Form>

            <p className="text-aln-footnote text-pretty text-aln-text-muted">
                By continuing you accept the{' '}
                <Link to="/terms-of-service" className="underline underline-offset-4">
                    terms
                </Link>{' '}
                and{' '}
                <Link to="/privacy-policy" className="underline underline-offset-4">
                    privacy policy
                </Link>
                . Already registered?{' '}
                <Link
                    to={`/sign-in${search}`}
                    className="text-aln-text underline underline-offset-4"
                >
                    Sign in
                </Link>
            </p>
        </>
    );
}
