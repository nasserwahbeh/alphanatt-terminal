import { KeyRound } from 'lucide-react';
import { useFetcher } from 'react-router';
import { Button } from '~/components/button';
import { FormAlert } from '~/components/form-alert';
import type { AccountResult } from './account-result';
import type { ProviderId } from './credentials';
import { PROVIDER_LOGOS, PROVIDER_NAMES } from './providers';

interface SignInMethodsProps {
    hasPassword: boolean;
    providers: readonly { id: ProviderId; isConnected: boolean }[];
}

const ROW_CLASSES = 'grid min-h-12 grid-cols-[1rem_1fr_auto] items-center gap-3 px-4 py-2';

export const SignInMethods = ({ hasPassword, providers }: SignInMethodsProps) => {
    const fetcher = useFetcher<AccountResult>();

    return (
        <>
            {fetcher.data?.formError && <FormAlert>{fetcher.data.formError}</FormAlert>}
            <ul className="divide-y divide-aln-line rounded-aln-panel border border-aln-line bg-aln-surface">
                {hasPassword && (
                    <li className={ROW_CLASSES}>
                        <KeyRound className="size-4 text-aln-text-secondary" aria-hidden />
                        Email and password
                        <span className="text-aln-text-muted">Active</span>
                    </li>
                )}
                {providers.map((provider) => (
                    <li key={provider.id} className={ROW_CLASSES}>
                        <img src={PROVIDER_LOGOS[provider.id]} alt="" width={16} height={16} />
                        {PROVIDER_NAMES[provider.id]}
                        {provider.isConnected ? (
                            <span className="text-aln-text-muted">Connected</span>
                        ) : (
                            <fetcher.Form method="post">
                                <input type="hidden" name="provider" value={provider.id} />
                                <Button
                                    type="submit"
                                    name="intent"
                                    value="link-provider"
                                    aria-label={`Connect ${PROVIDER_NAMES[provider.id]}`}
                                    isPending={fetcher.formData?.get('provider') === provider.id}
                                >
                                    Connect
                                </Button>
                            </fetcher.Form>
                        )}
                    </li>
                ))}
            </ul>
        </>
    );
};
