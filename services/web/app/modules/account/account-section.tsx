import type { ReactNode } from 'react';

interface AccountSectionProps {
    title: string;
    description: string;
    children: ReactNode;
}

/** One topic of the account page: what it is on the left, its controls on the right. */
export const AccountSection = ({ title, description, children }: AccountSectionProps) => (
    <section className="grid gap-4 border-t border-aln-line py-8 md:grid-cols-[1fr_1.5fr] md:gap-12">
        <div className="grid content-start gap-1">
            <h2 className="text-aln-reading font-medium">{title}</h2>
            <p className="text-pretty text-aln-text-secondary">{description}</p>
        </div>
        <div className="grid min-w-0 content-start gap-4">{children}</div>
    </section>
);
