import { useFetcher } from 'react-router';
import { Button } from '~/components/button';
import { FormAlert } from '~/components/form-alert';
import { TextField } from '~/components/text-field';
import type { AccountResult } from './account-result';
import { useFocusOnError } from './use-focus-on-error';

interface ProfileFormProps {
    name: string;
    email: string;
}

export const ProfileForm = ({ name, email }: ProfileFormProps) => {
    const fetcher = useFetcher<AccountResult>();
    const formRef = useFocusOnError(fetcher.data?.confirmation ? null : fetcher.data);

    return (
        <fetcher.Form ref={formRef} method="post" noValidate className="grid gap-4">
            {fetcher.data?.formError && <FormAlert>{fetcher.data.formError}</FormAlert>}
            <TextField
                label="Name"
                name="name"
                autoComplete="name"
                required
                defaultValue={name}
                error={fetcher.data?.fieldErrors['name']}
            />
            <TextField label="Email" type="email" value={email} readOnly disabled />
            <div className="flex items-center gap-3">
                <Button
                    type="submit"
                    name="intent"
                    value="rename"
                    isPending={fetcher.state !== 'idle'}
                >
                    Save name
                </Button>
                <output className="text-aln-text-secondary">{fetcher.data?.confirmation}</output>
            </div>
        </fetcher.Form>
    );
};
