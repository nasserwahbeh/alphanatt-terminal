import { z } from 'zod';
import { MAX_PASSWORD_LENGTH, MIN_PASSWORD_LENGTH } from './password-length';

const Email = z.string().trim().toLowerCase().pipe(z.email('Enter a valid email address'));

const Name = z.string().trim().min(1, 'Enter your name').max(80, 'Use 80 characters or fewer');

const ExistingPassword = z.string().min(1, 'Enter your password');

const NewPassword = z
    .string()
    .min(MIN_PASSWORD_LENGTH, `Use at least ${MIN_PASSWORD_LENGTH} characters`)
    .max(MAX_PASSWORD_LENGTH, `Use ${MAX_PASSWORD_LENGTH} characters or fewer`);

export const SignInForm = z.object({ email: Email, password: ExistingPassword });

export const SignUpForm = z.object({ name: Name, email: Email, password: NewPassword });

export const ProviderId = z.enum(['google', 'github']);

export type ProviderId = z.infer<typeof ProviderId>;

/** Every change the account page can submit, told apart by its submit button. */
export const AccountForm = z.discriminatedUnion('intent', [
    z.object({ intent: z.literal('rename'), name: Name }),
    z.object({
        intent: z.literal('change-password'),
        currentPassword: ExistingPassword,
        newPassword: NewPassword,
    }),
    z.object({ intent: z.literal('link-provider'), provider: ProviderId }),
    z.object({ intent: z.literal('revoke-other-sessions') }),
    z.object({ intent: z.literal('delete'), password: ExistingPassword.optional() }),
]);

export type AccountIntent = z.infer<typeof AccountForm>['intent'];
