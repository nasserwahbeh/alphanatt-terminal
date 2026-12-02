import { data as respond, Form, redirect } from 'react-router';
import { Button } from '~/components/button';
import { FormAlert } from '~/components/form-alert';
import { formatDate } from '~/format';
import { AccountSection } from '~/modules/account/account-section';
import { ProviderId } from '~/modules/account/credentials';
import { DeleteAccountDialog } from '~/modules/account/delete-account-dialog';
import { describeDevice } from '~/modules/account/describe-device';
import { PasswordForm } from '~/modules/account/password-form';
import { ProfileForm } from '~/modules/account/profile-form';
import { SessionList } from '~/modules/account/session-list';
import { SignInMethods } from '~/modules/account/sign-in-methods';
import { applyAccountChange } from '~/server/account-actions';
import { auth, enabledProviders, readSession } from '~/server/auth';
import type { Route } from './+types/account';

export { RouteError as ErrorBoundary } from '~/components/route-error';

/** Looked up with a code from the URL. An object would also answer for `constructor`. */
const LINK_ERRORS = new Map([
    ['access_denied', 'Connecting the provider was cancelled.'],
    ['email_does_not_match', 'That provider account uses a different email address.'],
    [
        'account_already_linked_to_different_user',
        'That provider account already belongs to another AlphaNatt account.',
    ],
]);

const FALLBACK_LINK_ERROR = 'The provider could not be connected. Try again in a moment.';

export const meta: Route.MetaFunction = () => [
    { title: 'Account · AlphaNatt' },
    { name: 'robots', content: 'noindex' },
];

export const loader = async ({ request }: Route.LoaderArgs) => {
    const { session: current, headers } = await readSession(request);

    if (!current) {
        return redirect('/sign-in?next=/account', { headers });
    }

    const [methods, sessions] = await Promise.all([
        auth.api.listUserAccounts({ headers: request.headers }),
        auth.api.listSessions({ headers: request.headers }),
    ]);

    const connectedIds = new Set(methods.map((method) => method.providerId));
    const linkError = new URL(request.url).searchParams.get('error');

    const account = {
        name: current.user.name,
        email: current.user.email,
        memberSince: current.user.createdAt.toISOString(),
        hasPassword: connectedIds.has('credential'),
        providers: ProviderId.options
            .map((id) => ({ id, isConnected: connectedIds.has(id) }))
            .filter((provider) => provider.isConnected || enabledProviders[provider.id]),
        sessions: sessions
            .map((session) => ({
                id: session.id,
                device: describeDevice(session.userAgent),
                signedInAt: session.createdAt.toISOString(),
                isCurrent: session.id === current.session.id,
            }))
            .toSorted((left, right) => Number(right.isCurrent) - Number(left.isCurrent)),
        linkError: linkError ? (LINK_ERRORS.get(linkError) ?? FALLBACK_LINK_ERROR) : null,
    };

    return respond(account, { headers });
};

export const action = ({ request }: Route.ActionArgs) => applyAccountChange(request);

export default function AccountRoute({ loaderData }: Route.ComponentProps) {
    return (
        <main className="mx-auto w-full max-w-4xl px-4 pt-8 pb-16">
            <header className="flex flex-wrap items-end justify-between gap-4 pb-8">
                <div className="grid gap-1">
                    <h1 className="text-aln-headline font-semibold">Account</h1>
                    <p className="text-aln-text-secondary">
                        Member since {formatDate(loaderData.memberSince)}. Nothing in the terminal
                        requires an account.
                    </p>
                </div>
                <Form method="post" action="/sign-out">
                    <Button type="submit">Sign out</Button>
                </Form>
            </header>

            <AccountSection
                title="Profile"
                description="Your name appears in the header. Your email identifies the account and cannot be changed."
            >
                <ProfileForm name={loaderData.name} email={loaderData.email} />
            </AccountSection>

            <AccountSection
                title="Sign-in methods"
                description={
                    loaderData.providers.length > 0
                        ? 'A provider must use the same email address as this account.'
                        : 'How this account is recognised.'
                }
            >
                {loaderData.linkError && <FormAlert>{loaderData.linkError}</FormAlert>}
                <SignInMethods
                    hasPassword={loaderData.hasPassword}
                    providers={loaderData.providers}
                />
            </AccountSection>

            {loaderData.hasPassword && (
                <AccountSection
                    title="Password"
                    description="Changing it signs out every other device."
                >
                    <PasswordForm />
                </AccountSection>
            )}

            <AccountSection
                title="Devices"
                description="Where this account is signed in. Sessions end after 30 days without use."
            >
                <SessionList sessions={loaderData.sessions} />
            </AccountSection>

            <AccountSection
                title="Delete account"
                description="Erases everything stored about you."
            >
                <DeleteAccountDialog hasPassword={loaderData.hasPassword} />
            </AccountSection>
        </main>
    );
}
