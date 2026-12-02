import { MonitorSmartphone } from 'lucide-react';
import { useFetcher } from 'react-router';
import { Button } from '~/components/button';
import { FormAlert } from '~/components/form-alert';
import { formatDate } from '~/format';
import type { AccountResult } from './account-result';

export interface SessionSummary {
    id: string;
    device: string;
    signedInAt: string;
    isCurrent: boolean;
}

export const SessionList = ({ sessions }: { sessions: readonly SessionSummary[] }) => {
    const fetcher = useFetcher<AccountResult>();

    return (
        <>
            {fetcher.data?.formError && <FormAlert>{fetcher.data.formError}</FormAlert>}
            <ul className="divide-y divide-aln-line rounded-aln-panel border border-aln-line bg-aln-surface">
                {sessions.map((session) => (
                    <li
                        key={session.id}
                        className="grid min-h-14 grid-cols-[1rem_1fr_auto] items-center gap-3 px-4 py-2"
                    >
                        <MonitorSmartphone className="size-4 text-aln-text-secondary" aria-hidden />
                        <span className="grid">
                            {session.device}
                            <span className="text-aln-footnote text-aln-text-muted">
                                Signed in {formatDate(session.signedInAt)}
                            </span>
                        </span>
                        {session.isCurrent && (
                            <span className="text-aln-text-muted">This device</span>
                        )}
                    </li>
                ))}
            </ul>
            {sessions.length > 1 && (
                <fetcher.Form method="post">
                    <Button
                        type="submit"
                        name="intent"
                        value="revoke-other-sessions"
                        isPending={fetcher.state !== 'idle'}
                    >
                        Sign out other devices
                    </Button>
                </fetcher.Form>
            )}
        </>
    );
};
