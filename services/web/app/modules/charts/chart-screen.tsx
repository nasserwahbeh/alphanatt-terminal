import type { ReactNode } from 'react';
import { cn } from '~/cn';

interface ChartScreenProps {
    title: string;
    summary: string;
    /** Choices that change what is plotted. */
    controls?: ReactNode;
    /** `ChartReading` items. */
    readings: ReactNode;
    /** The plot. Fills the height left in the viewport. */
    children: ReactNode;
    /** `ChartNote` items under the fold. */
    notes: ReactNode;
}

/** Full-bleed screen of a single chart: title and controls, readings, plot, notes. */
export const ChartScreen = ({
    title,
    summary,
    controls,
    readings,
    children,
    notes,
}: ChartScreenProps) => (
    <main className="grid min-w-0">
        <div className="grid min-w-0 grid-rows-[auto_auto_minmax(--spacing(120),1fr)] md:min-h-[calc(100dvh---spacing(12))]">
            <header className="flex flex-wrap items-center justify-between gap-x-8 gap-y-3 px-4 py-3">
                <div className="grid min-w-0">
                    <h1 className="text-aln-title font-semibold">{title}</h1>
                    <p className="text-aln-body text-pretty text-aln-text-muted">{summary}</p>
                </div>
                {controls && <div className="flex flex-wrap items-center gap-2">{controls}</div>}
            </header>

            <dl className="grid grid-cols-2 gap-px border-y border-aln-line bg-aln-line md:auto-cols-fr md:grid-flow-col md:grid-cols-none [&>:last-child:nth-child(odd)]:max-md:col-span-2">
                {readings}
            </dl>

            <div className="grid min-h-0 min-w-0">{children}</div>
        </div>

        <section
            aria-label={`About ${title.toLowerCase()}`}
            className="grid gap-8 border-t border-aln-line px-4 py-8 md:grid-cols-2 lg:grid-cols-[repeat(3,minmax(0,--spacing(96)))] lg:gap-12"
        >
            {notes}
        </section>
    </main>
);

interface ChartReadingProps {
    label: string;
    value: ReactNode;
    /** Colours the value by direction. Only for signed readings. */
    tone?: 'up' | 'down' | 'caution' | undefined;
    detail?: ReactNode;
}

const TONE_CLASSES = { up: 'text-aln-up', down: 'text-aln-down', caution: 'text-aln-caution' };

/** One current reading in the strip above a plot. */
export const ChartReading = ({ label, value, tone, detail }: ChartReadingProps) => (
    <div className="grid content-start bg-aln-canvas px-4 py-2">
        <dt className="text-aln-footnote text-aln-text-muted">{label}</dt>
        <dd data-numeric className={cn('text-aln-title font-semibold', tone && TONE_CLASSES[tone])}>
            {value}
        </dd>
        {detail && (
            <dd data-numeric className="text-aln-footnote text-pretty text-aln-text-secondary">
                {detail}
            </dd>
        )}
    </div>
);

/** Titled paragraph explaining a chart. */
export const ChartNote = ({ title, children }: { title: string; children: ReactNode }) => (
    <div className="grid content-start gap-2">
        <h2 className="text-aln-reading font-semibold">{title}</h2>
        <div className="grid gap-2 text-aln-body text-pretty text-aln-text-secondary">
            {children}
        </div>
    </div>
);
