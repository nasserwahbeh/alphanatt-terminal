import { Link } from 'react-router';
import { CONTACT_EMAIL, LegalDocument, LegalSection } from '~/modules/account/legal-document';
import { describePage } from '~/page-meta';
import type { Route } from './+types/privacy-policy';

export { RouteError as ErrorBoundary } from '~/components/route-error';

const UPDATED_ON = 'December 1, 2026';
const SUMMARY =
    'You can use the whole terminal without telling us who you are. If you create an account, we keep only what signing in requires.';

export const meta: Route.MetaFunction = () =>
    describePage({ title: 'Privacy policy', description: SUMMARY });

export default function PrivacyPolicyRoute() {
    return (
        <LegalDocument title="Privacy policy" summary={SUMMARY} updatedOn={UPDATED_ON}>
            <LegalSection title="Without an account">
                <p>
                    Nothing is stored about you in our database. Like any web server, ours writes
                    short-lived logs of requests (time, path, status) to keep the service running.
                    If you fold the chart list away, a cookie in your browser remembers that.
                </p>
            </LegalSection>

            <LegalSection title="With an account">
                <p>We store:</p>
                <ul>
                    <li>your name and email address</li>
                    <li>a one-way hash of your password, if you set one</li>
                    <li>
                        the identifier Google or GitHub gives us, if you sign in that way. We do not
                        keep access to your Google or GitHub account
                    </li>
                    <li>
                        for each signed-in device, the IP address, browser description and time, so
                        that you can recognise and end sessions
                    </li>
                </ul>
                <p>
                    One cookie keeps you signed in. To slow down password guessing, sign-in attempts
                    are also counted by IP address for a short time. Accounts created on the
                    previous version of AlphaNatt were carried over with these same details.
                </p>
            </LegalSection>

            <LegalSection title="What we do not do">
                <ul>
                    <li>no advertising, analytics or tracking scripts</li>
                    <li>no selling or sharing of personal details</li>
                    <li>no payments, so no payment details</li>
                </ul>
            </LegalSection>

            <LegalSection title="Who else is involved">
                <p>
                    The site and its database run on Railway, which processes traffic for us. Market
                    figures are collected by our servers, so your browser never contacts the
                    exchanges. If you choose Google or GitHub to sign in, their own policies cover
                    that step.
                </p>
            </LegalSection>

            <LegalSection title="Deleting your details">
                <p>
                    Delete your account from the <Link to="/account">account page</Link>. Your
                    profile, sign-in methods and sessions are erased from the database at once.
                    Sessions otherwise end after 30 days without use.
                </p>
            </LegalSection>

            <LegalSection title="Contact">
                <p>
                    Questions or requests: <a href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</a>.
                </p>
            </LegalSection>
        </LegalDocument>
    );
}
