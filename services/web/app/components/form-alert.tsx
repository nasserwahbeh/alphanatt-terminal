import { CircleAlert } from 'lucide-react';
import type { ReactNode } from 'react';

/** Problem with a submission as a whole, announced and focusable. */
export const FormAlert = ({ children }: { children: ReactNode }) => (
    <p
        role="alert"
        tabIndex={-1}
        className="grid grid-cols-[auto_1fr] gap-2 rounded-aln-control bg-aln-down-soft px-3 py-2 text-aln-body"
    >
        <CircleAlert className="mt-0.5 size-4 text-aln-down" aria-hidden />
        <span>{children}</span>
    </p>
);
