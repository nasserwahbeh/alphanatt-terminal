import type { DcaValuation } from '@alphanatt/market-sdk';
import { ArrowRight } from 'lucide-react';
import type { ReactNode } from 'react';
import { Link } from 'react-router';
import { Skeleton } from '~/components/skeleton';
import { Sparkline } from '~/components/sparkline';
import { formatPrice, formatSigned } from '~/format';
import { VALUATION_NAMES } from '~/modules/charts/model-names';

const SPARKLINE_DAYS = 365;

interface DcaHighlightFrameProps {
    children: ReactNode;
}

/** Static part of the panel, shown while the reading streams in and when it is unavailable. */
const DcaHighlightFrame = ({ children }: DcaHighlightFrameProps) => (
    <Link
        to="/indicators/dca"
        prefetch="intent"
        viewTransition
        className="grid gap-6 rounded-aln-panel border border-aln-line bg-aln-surface p-4 transition-colors duration-100 hover:bg-aln-raised active:bg-aln-overlay md:grid-cols-[minmax(0,1fr)_minmax(0,1.4fr)] md:items-center md:p-6"
    >
        <div className="grid gap-1">
            <p className="text-aln-footnote text-aln-text-muted">Live on the terminal</p>
            <h2 className="flex items-center gap-2 text-aln-title font-semibold">
                DCA valuation
                <ArrowRight className="size-4 text-aln-text-muted" aria-hidden />
            </h2>
            <p className="text-pretty text-aln-text-secondary">
                Scores Bitcoin against its own 50, 200 and 365 day history to size a recurring
                purchase: more when price is low for its range, less when it is stretched.
            </p>
        </div>
        {children}
    </Link>
);

export const DcaHighlightSkeleton = () => (
    <DcaHighlightFrame>
        <Skeleton className="h-16" />
    </DcaHighlightFrame>
);

/** Current Bitcoin accumulation reading, linking to the full tool. */
export const DcaHighlight = ({ valuation }: { valuation: DcaValuation | null }) => {
    if (!valuation) {
        return (
            <DcaHighlightFrame>
                <p className="text-aln-text-muted">
                    Today’s reading is not available right now. Open the tool to try again.
                </p>
            </DcaHighlightFrame>
        );
    }

    const readings = [
        { label: 'Bitcoin', value: formatPrice(valuation.priceUsd) },
        { label: 'Z-score', value: formatSigned(valuation.zScore) },
        { label: 'Valuation', value: VALUATION_NAMES[valuation.label] },
    ];

    return (
        <DcaHighlightFrame>
            <div className="grid grid-cols-[auto_1fr] items-center gap-6">
                <dl className="grid auto-cols-auto grid-flow-col gap-6">
                    {readings.map((reading) => (
                        <div key={reading.label} className="grid gap-1">
                            <dt className="text-aln-footnote text-aln-text-muted">
                                {reading.label}
                            </dt>
                            <dd
                                data-numeric
                                className="text-aln-title font-semibold whitespace-nowrap"
                            >
                                {reading.value}
                            </dd>
                        </div>
                    ))}
                </dl>
                <div className="hidden gap-1 sm:grid">
                    <Sparkline
                        values={valuation.history.slice(-SPARKLINE_DAYS).map((day) => day.zScore)}
                        width={240}
                        height={48}
                        className="w-full"
                    />
                    <p className="text-aln-footnote text-aln-text-muted">Z-score, past year</p>
                </div>
            </div>
        </DcaHighlightFrame>
    );
};
