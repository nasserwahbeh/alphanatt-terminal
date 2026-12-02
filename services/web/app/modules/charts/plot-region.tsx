import type { ReactNode } from 'react';
import { cn } from '~/cn';

interface PlotRegionProps {
    title: string;
    detail?: string;
    /** Colour key or control at the trailing edge. */
    aside?: ReactNode;
    children: ReactNode;
    className?: string;
}

/** Titled part of a screen that shows several plots side by side. */
export const PlotRegion = ({ title, detail, aside, children, className }: PlotRegionProps) => (
    <section className={cn('grid min-h-0 min-w-0 grid-rows-[auto_1fr] bg-aln-canvas', className)}>
        <header className="flex min-h-10 flex-wrap items-center justify-between gap-x-4 gap-y-1 px-4 pt-3">
            <h2 className="flex flex-wrap items-baseline gap-x-2 font-medium">
                {title}
                {detail && (
                    <span className="text-aln-footnote font-normal text-aln-text-muted">
                        {detail}
                    </span>
                )}
            </h2>
            {aside}
        </header>
        <div className="grid min-h-0 min-w-0">{children}</div>
    </section>
);
