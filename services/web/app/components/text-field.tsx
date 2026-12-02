import type { ComponentProps } from 'react';
import { useId } from 'react';
import { cn } from '~/cn';

interface TextFieldProps extends ComponentProps<'input'> {
    label: string;
    /** Guidance shown until an error replaces it. */
    hint?: string;
    error?: string | undefined;
}

export const TextField = ({ label, hint, error, className, ...props }: TextFieldProps) => {
    const inputId = useId();
    const messageId = useId();
    const message = error ?? hint;

    return (
        <div className="grid gap-1">
            <label htmlFor={inputId} className="text-aln-body font-medium">
                {label}
            </label>
            <input
                id={inputId}
                aria-invalid={error ? true : undefined}
                aria-describedby={message ? messageId : undefined}
                className={cn(
                    'h-10 w-full rounded-aln-control border border-aln-outline bg-aln-canvas px-3 text-aln-reading text-aln-text transition-colors duration-100 placeholder:text-aln-text-muted hover:border-aln-text-secondary disabled:opacity-50 aria-invalid:border-aln-down',
                    className,
                )}
                {...props}
            />
            {message && (
                <p
                    id={messageId}
                    className={
                        error
                            ? 'text-aln-footnote text-aln-down'
                            : 'text-aln-footnote text-aln-text-muted'
                    }
                >
                    {message}
                </p>
            )}
        </div>
    );
};
