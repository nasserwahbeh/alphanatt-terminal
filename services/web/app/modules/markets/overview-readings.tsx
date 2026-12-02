import type { Overview } from '@alphanatt/market-sdk';
import type { ReactNode } from 'react';
import { Link } from 'react-router';
import { Change } from '~/components/change';
import { Sparkline } from '~/components/sparkline';
import { formatCompactUsd, formatPct, formatSigned } from '~/format';
import { REGIME_NAMES } from '~/modules/charts/model-names';

interface ReadingProps {
    label: string;
    value: string;
    /** Context under the value: a change, a classification, a count. */
    detail: ReactNode;
    history?: readonly { value: number }[] | undefined;
    /** Chart that explains the reading. */
    to?: string;
}

const Reading = ({ label, value, detail, history, to }: ReadingProps) => {
    const content = (
        <>
            <p className="text-aln-footnote text-aln-text-muted">{label}</p>
            <p data-numeric className="text-aln-title font-semibold">
                {value}
            </p>
            <div className="text-aln-footnote text-aln-text-secondary">{detail}</div>
            {history && (
                <Sparkline
                    values={history.map((point) => point.value)}
                    width={72}
                    height={28}
                    className="absolute end-4 bottom-4 hidden w-10 aln-phone:block sm:w-18"
                />
            )}
        </>
    );

    const classes = 'relative grid content-start gap-1 bg-aln-surface p-4';

    if (!to) {
        return <div className={classes}>{content}</div>;
    }

    return (
        <Link
            to={to}
            prefetch="intent"
            viewTransition
            className={`${classes} -outline-offset-2 transition-colors duration-100 hover:bg-aln-raised active:bg-aln-overlay`}
        >
            {content}
        </Link>
    );
};

/** Market-wide headline readings. */
export const OverviewReadings = ({ overview }: { overview: Overview }) => (
    <section
        aria-label="Market overview"
        className="grid grid-cols-2 gap-px overflow-hidden rounded-aln-panel border border-aln-line bg-aln-line lg:grid-cols-4"
    >
        <Reading
            label="Market cap"
            value={formatCompactUsd(overview.marketCapUsd)}
            detail={<Change percentage={overview.marketCapChange24hPct} hasArrow />}
        />
        <Reading
            label="24h volume"
            value={formatCompactUsd(overview.volume24hUsd)}
            detail="Across all assets"
        />
        <Reading
            label="Bitcoin dominance"
            value={formatPct(overview.btcDominancePct)}
            detail="Share of market cap"
        />
        <Reading
            label="Open interest"
            value={formatCompactUsd(overview.openInterestUsd)}
            detail={<Change percentage={overview.openInterestChange24hPct} hasArrow />}
            to="/charts/liquidation"
        />
        <Reading
            label="Fear and greed"
            value={overview.sentiment?.value.toString() ?? '–'}
            detail={overview.sentiment?.classification ?? 'Not available'}
            history={overview.sentiment?.history}
        />
        <Reading
            label="Bitcoin implied volatility"
            value={overview.btcVolatilityIndex?.value.toFixed(1) ?? '–'}
            detail={
                overview.btcVolatilityIndex
                    ? `${formatSigned(overview.btcVolatilityIndex.change24h, 1)} today`
                    : 'Not available'
            }
            history={overview.btcVolatilityIndex?.history}
            to="/charts/iv-heatmap"
        />
        <Reading
            label="Above 50 day average"
            value={formatPct(overview.breadth?.aboveEma50Pct ?? null, 0)}
            detail={
                overview.breadth ? `Of ${overview.breadth.trackedCount} assets` : 'Not available'
            }
            history={overview.breadth?.history}
            to="/charts/crypto-breadth"
        />
        <Reading
            label="Bitcoin regime"
            value={overview.regime ? REGIME_NAMES[overview.regime.label] : '–'}
            detail={
                overview.regime ? `Signal ${formatSigned(overview.regime.signal)}` : 'Not available'
            }
            history={overview.regime?.history}
            to="/charts/market-regime"
        />
    </section>
);
