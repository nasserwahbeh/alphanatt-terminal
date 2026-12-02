import type { ReactNode } from 'react';

interface LegalDocumentProps {
    title: string;
    /** One-sentence version of the whole document. */
    summary: string;
    updatedOn: string;
    children: ReactNode;
}

export const CONTACT_EMAIL = 'contact@alphanatt.com';

/** Long-form text page. */
export const LegalDocument = ({ title, summary, updatedOn, children }: LegalDocumentProps) => (
    <main className="mx-auto grid w-full max-w-2xl gap-8 px-4 pt-8 pb-16 text-aln-reading">
        <header className="grid gap-2">
            <h1 className="text-aln-display font-semibold">{title}</h1>
            <p className="text-pretty text-aln-text-secondary">{summary}</p>
            <p className="text-aln-footnote text-aln-text-muted">Last updated {updatedOn}</p>
        </header>
        {children}
    </main>
);

interface LegalSectionProps {
    title: string;
    children: ReactNode;
}

export const LegalSection = ({ title, children }: LegalSectionProps) => (
    <section className="grid gap-3 text-pretty text-aln-text-secondary [&_a]:text-aln-text [&_a]:underline [&_a]:underline-offset-4 [&_ul]:grid [&_ul]:list-disc [&_ul]:gap-1 [&_ul]:ps-5">
        <h2 className="text-aln-title font-semibold text-aln-text">{title}</h2>
        {children}
    </section>
);
