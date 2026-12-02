import type { z } from 'zod';

export type FieldErrors = Partial<Record<string, string>>;

/** First message for each invalid field of a submitted form. */
export const getFieldErrors = (error: z.ZodError): FieldErrors =>
    error.issues.reduceRight<FieldErrors>(
        (messages, issue) => ({ ...messages, [issue.path.join('.')]: issue.message }),
        {},
    );
