import { Link } from 'react-router';
import { CONTACT_EMAIL, LegalDocument, LegalSection } from '~/modules/account/legal-document';
import { describePage } from '~/page-meta';
import type { Route } from './+types/terms-of-service';

export { RouteError as ErrorBoundary } from '~/components/route-error';

const UPDATED_ON = 'December 1, 2026';
const SUMMARY =
    'AlphaNatt Terminal is a free research tool. Use it lawfully, do not treat it as advice, and expect it to be wrong sometimes.';

export const meta: Route.MetaFunction = () =>
    describePage({ title: 'Terms of service', description: SUMMARY });

export default function TermsOfServiceRoute() {
    return (
        <LegalDocument title="Terms of service" summary={SUMMARY} updatedOn={UPDATED_ON}>
            <LegalSection title="Not investment advice">
                <p>
                    Charts, indicators and labels such as “undervalued” or “bullish” are outputs of
                    statistical models. They are general information, not a recommendation to buy,
                    sell or hold anything, and they do not consider your circumstances. Past
                    behaviour does not predict future results. You can lose everything you put into
                    crypto assets.
                </p>
            </LegalSection>

            <LegalSection title="Accuracy">
                <p>
                    Figures come from third-party exchanges and public sources. They can be delayed,
                    incomplete or wrong, and our models simplify reality. Check anything that
                    matters against another source before you act on it.
                </p>
            </LegalSection>

            <LegalSection title="Fair use">
                <p>
                    Do not attack, overload or try to break into the service, and do not use it to
                    break the law. We may limit or block access that does.
                </p>
            </LegalSection>

            <LegalSection title="Accounts">
                <p>
                    Accounts are free and optional. Keep your password to yourself. You can delete
                    your account at any time, and we may remove accounts used for abuse. The{' '}
                    <Link to="/privacy-policy">privacy policy</Link> says what an account stores.
                </p>
            </LegalSection>

            <LegalSection title="Software licence">
                <p>
                    The source code is released under the MIT licence. That licence covers the code,
                    not the third-party market figures shown with it or the AlphaNatt name.
                </p>
            </LegalSection>

            <LegalSection title="No warranty">
                <p>
                    The service is provided as it is, without warranty, and may change or stop at
                    any time. To the extent the law allows, we are not liable for losses arising
                    from its use, including trading losses.
                </p>
            </LegalSection>

            <LegalSection title="Contact">
                <p>
                    Questions: <a href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</a>.
                </p>
            </LegalSection>
        </LegalDocument>
    );
}
