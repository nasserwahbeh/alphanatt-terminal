import type { LiquidationMap } from '@alphanatt/market-sdk';
import { formatPrice, formatSignedPct } from '~/format';
import { rampColor } from '../ramps';

interface ClusterListProps {
    title: string;
    clusters: LiquidationMap['longClusters'];
    emptyText: string;
}

/** Heaviest liquidation levels on one side of price. */
export const ClusterList = ({ title, clusters, emptyText }: ClusterListProps) => (
    <section className="grid content-start gap-2">
        <h2 className="text-aln-footnote text-aln-text-muted">{title}</h2>
        {clusters.length === 0 ? (
            <p className="text-aln-text-secondary">{emptyText}</p>
        ) : (
            <ol className="grid gap-px">
                {clusters.map((cluster) => (
                    <li
                        key={cluster.priceUsd}
                        className="relative grid h-8 grid-cols-[1fr_auto_2rem] items-center gap-3 tabular-nums"
                    >
                        <span className="font-medium">{formatPrice(cluster.priceUsd)}</span>
                        <span className="text-aln-text-secondary">
                            {formatSignedPct(cluster.distancePct)}
                        </span>
                        <span className="text-end">{Math.round(cluster.intensity)}</span>
                        <span
                            aria-hidden
                            className="absolute inset-x-0 bottom-0 h-0.5 origin-left"
                            style={{
                                transform: `scaleX(${cluster.intensity / 100})`,
                                backgroundColor: rampColor(0.3 + cluster.intensity / 145),
                            }}
                        />
                    </li>
                ))}
            </ol>
        )}
    </section>
);
