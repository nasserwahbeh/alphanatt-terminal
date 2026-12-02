import { useEffect } from 'react';
import { useFetcher } from 'react-router';
import { Button } from '~/components/button';
import { FormAlert } from '~/components/form-alert';
import { PasswordField } from '~/components/password-field';
import type { AccountResult } from './account-result';
import { MIN_PASSWORD_LENGTH } from './password-length';
import { useFocusOnError } from './use-focus-on-error';

export const PasswordForm = () => {
    const fetcher = useFetcher<AccountResult>();
    const confirmation = fetcher.data?.confirmation;
    const formRef = useFocusOnError(confirmation ? null : fetcher.data);

    useEffect(() => {
        if (confirmation) {
            formRef.current?.reset();
        }
    }, [confirmation, formRef]);

    return (
        <fetcher.Form ref={formRef} method="post" noValidate className="grid gap-4">
            {fetcher.data?.formError && <FormAlert>{fetcher.data.formError}</FormAlert>}
            <PasswordField
                label="Current password"
                name="currentPassword"
                autoComplete="current-password"
                required
                error={fetcher.data?.fieldErrors['currentPassword']}
            />
            <PasswordField
                label="New password"
                name="newPassword"
                autoComplete="new-password"
                required
                hint={`At least ${MIN_PASSWORD_LENGTH} characters`}
                error={fetcher.data?.fieldErrors['newPassword']}
            />
            <div className="flex items-center gap-3">
                <Button
                    type="submit"
                    name="intent"
                    value="change-password"
                    isPending={fetcher.state !== 'idle'}
                >
                    Change password
                </Button>
                <output className="text-aln-text-secondary">{confirmation}</output>
            </div>
        </fetcher.Form>
    );
};
