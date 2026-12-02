import { Form, useLocation, useNavigation } from 'react-router';
import { Button } from '~/components/button';
import type { ProviderId } from './credentials';
import { PROVIDER_LOGOS, PROVIDER_NAMES } from './providers';

/** Starts sign-in with an external provider. Works before JavaScript loads. */
export const ProviderButtons = ({ providers }: { providers: readonly ProviderId[] }) => {
    const { search } = useLocation();
    const navigation = useNavigation();

    if (providers.length === 0) {
        return null;
    }

    const pendingProvider = navigation.formData?.get('provider');

    return (
        <>
            <Form method="post" action={`/sign-in${search}`} className="grid gap-2">
                {providers.map((provider) => (
                    <Button
                        key={provider}
                        type="submit"
                        name="provider"
                        value={provider}
                        size="medium"
                        isPending={pendingProvider === provider}
                    >
                        <img src={PROVIDER_LOGOS[provider]} alt="" width={16} height={16} />
                        Continue with {PROVIDER_NAMES[provider]}
                    </Button>
                ))}
            </Form>
            <p className="grid grid-cols-[1fr_auto_1fr] items-center gap-3 text-aln-footnote text-aln-text-muted before:h-px before:bg-aln-line after:h-px after:bg-aln-line">
                or use email
            </p>
        </>
    );
};
