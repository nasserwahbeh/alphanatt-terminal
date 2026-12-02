import type { AccountIntent } from './credentials';
import type { FieldErrors } from './field-errors';

/** Outcome of one account form submission. */
export interface AccountResult {
    intent: AccountIntent | null;
    fieldErrors: FieldErrors;
    formError: string | null;
    confirmation: string | null;
}
