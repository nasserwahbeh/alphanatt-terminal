import type { ComponentProps, ReactNode } from 'react';
import { cn } from '~/cn';

/** Bounded region of a screen. */
export const Panel = ({ className, ...props }: ComponentProps<'section'>) => (
    <section
        className={cn('min-w-0 rounded-aln-panel border border-aln-line bg-aln-surface', className)}
        {...props}
    />
);

interface PanelHeaderProps {
    title: string;
    description?: string;
    /** Controls aligned to the trailing edge. */
    children?: ReactNode;
}

export const PanelHeader = ({ title, description, children }: PanelHeaderProps) => (
    <header className="flex min-h-12 flex-wrap items-center justify-between gap-x-4 gap-y-2 border-b border-aln-line px-4 py-2">
        <div className="grid">
            <h2 className="text-aln-body font-medium text-aln-text">{title}</h2>
            {description && <p className="text-aln-footnote text-aln-text-muted">{description}</p>}
        </div>
        {children}
    </header>
);
