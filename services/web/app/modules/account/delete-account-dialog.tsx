import { AlertDialog } from 'radix-ui';
import { useFetcher } from 'react-router';
import { Button } from '~/components/button';
import { FormAlert } from '~/components/form-alert';
import { PasswordField } from '~/components/password-field';
import type { AccountResult } from './account-result';
import { useFocusOnError } from './use-focus-on-error';

/** Confirms the one change on the account page that cannot be undone. */
export const DeleteAccountDialog = ({ hasPassword }: { hasPassword: boolean }) => {
    const fetcher = useFetcher<AccountResult>();
    const formRef = useFocusOnError(fetcher.data);

    return (
        <AlertDialog.Root>
            <AlertDialog.Trigger asChild>
                <Button variant="destructive" className="justify-self-start">
                    Delete account
                </Button>
            </AlertDialog.Trigger>
            <AlertDialog.Portal>
                <AlertDialog.Overlay className="fixed inset-0 z-(--z-aln-modal) bg-aln-scrim motion-safe:animate-aln-fade-in" />
                <AlertDialog.Content className="fixed inset-x-4 top-24 z-(--z-aln-modal) mx-auto max-w-md rounded-aln-sheet bg-aln-raised p-6 shadow-aln-overlay motion-safe:animate-aln-overlay-in">
                    <fetcher.Form
                        ref={formRef}
                        method="post"
                        action="/account"
                        noValidate
                        className="grid gap-4"
                    >
                        <div className="grid gap-1">
                            <AlertDialog.Title className="text-aln-title font-semibold">
                                Delete your account?
                            </AlertDialog.Title>
                            <AlertDialog.Description className="text-pretty text-aln-text-secondary">
                                Your name, email, sign-in methods and sessions are erased
                                immediately. This cannot be undone.
                            </AlertDialog.Description>
                        </div>
                        {fetcher.data?.formError && <FormAlert>{fetcher.data.formError}</FormAlert>}
                        {hasPassword && (
                            <PasswordField
                                label="Confirm with your password"
                                name="password"
                                autoComplete="current-password"
                                required
                                error={fetcher.data?.fieldErrors['password']}
                            />
                        )}
                        <div className="flex justify-end gap-2">
                            <AlertDialog.Cancel asChild>
                                <Button>Cancel</Button>
                            </AlertDialog.Cancel>
                            <Button
                                type="submit"
                                name="intent"
                                value="delete"
                                variant="destructive"
                                isPending={fetcher.state !== 'idle'}
                            >
                                Delete account
                            </Button>
                        </div>
                    </fetcher.Form>
                </AlertDialog.Content>
            </AlertDialog.Portal>
        </AlertDialog.Root>
    );
};
