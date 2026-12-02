import type { MarketRegime } from '@alphanatt/market-sdk';
import { useMemo } from 'react';
import { formatPrice, formatPriceTicks, formatSigned } from '~/format';
import { revalidateOn, toTimeWindow, useHistoryRange } from '~/modules/charts/chart-range';
import { ChartNote, ChartReading, ChartScreen } from '~/modules/charts/chart-screen';
import { toUnixSeconds } from '~/modules/charts/chart-time';
import { DivergingBar } from '~/modules/charts/diverging-bar';
import { REGIME_NAMES } from '~/modules/charts/model-names';
import type { ChartColor } from '~/modules/charts/palette';
import { RangeControl } from '~/modules/charts/range-control';
import { countTrailingDays } from '~/modules/charts/trailing-run';
import type { PlotPane } from '~/modules/charts/time-series/plot-spec';
import { TimeSeriesChart } from '~/modules/charts/time-series/time-series-chart';
import { describePage } from '~/page-meta';
import { market, readMarket } from '~/server/market';
import type { Route } from './+types/market-regime';

export { RouteError as ErrorBoundary } from '~/components/route-error';

const TITLE = 'Market regime';
const SUMMARY = 'Whether Bitcoin is trending or reverting to its mean, from ten statistical tests.';
const TREND_THRESHOLD = 0.25;

type RegimeLabel = MarketRegime['label'];

const REGIMES: Record<RegimeLabel, { color: ChartColor; detail: string }> = {
    trending: {
        color: 'series1',
        detail: 'Moves have tended to continue',
    },
    neutral: {
        color: 'price',
        detail: 'The tests disagree with each other',
    },
    mean_reverting: {
        color: 'series2',
        detail: 'Extremes have tended to snap back',
    },
};

export const meta: Route.MetaFunction = () =>
    describePage({ title: `Bitcoin ${TITLE.toLowerCase()}`, description: SUMMARY });

export const loader = () => readMarket(market.GET('/v1/market-regime'));

export const shouldRevalidate = revalidateOn();

const buildPanes = (regime: MarketRegime): PlotPane[] => [
    {
        key: 'price',
        weight: 2,
        formatValue: formatPrice,
        formatTicks: formatPriceTicks,
        isLogarithmic: true,
        series: [
            {
                key: 'price',
                kind: 'line',
                label: 'Bitcoin',
                color: 'price',
                points: regime.history.map((day) => ({
                    time: toUnixSeconds(day.date),
                    value: day.priceUsd,
                    color: REGIMES[day.label].color,
                })),
            },
        ],
    },
    {
        key: 'signal',
        weight: 1,
        formatValue: (value) => formatSigned(value),
        series: [
            {
                key: 'signal',
                kind: 'line',
                label: 'Regime signal',
                color: 'price',
                points: regime.history.map((day) => ({
                    time: toUnixSeconds(day.date),
                    value: day.signal,
                    color: REGIMES[day.label].color,
                })),
            },
        ],
        levels: [
            { value: TREND_THRESHOLD, label: 'Trending', color: 'series1' },
            { value: -TREND_THRESHOLD, label: 'Reverting', color: 'series2' },
        ],
    },
];

export default function MarketRegimeRoute({ loaderData: regime }: Route.ComponentProps) {
    const [range, setRange] = useHistoryRange('1y');
    const panes = useMemo(() => buildPanes(regime), [regime]);
    const lastDay = regime.history.at(-1);
    const runDays = countTrailingDays(regime.history, (day) => day.label === regime.label);
    const trendingCount = regime.components.filter((component) => component.score > 0).length;

    return (
        <ChartScreen
            title={TITLE}
            summary={SUMMARY}
            controls={<RangeControl value={range} onValueChange={setRange} />}
            readings={
                <>
                    <ChartReading
                        label="Regime"
                        value={REGIME_NAMES[regime.label]}
                        detail={REGIMES[regime.label].detail}
                    />
                    <ChartReading
                        label="Signal"
                        value={formatSigned(regime.signal)}
                        detail="−1 reverting, +1 trending"
                    />
                    <ChartReading
                        label="In this regime for"
                        value={`${runDays} ${runDays === 1 ? 'day' : 'days'}`}
                        detail="Consecutive daily closes"
                    />
                    <ChartReading
                        label="Tests leaning to trend"
                        value={`${trendingCount} of ${regime.components.length}`}
                        detail={`Bitcoin ${formatPrice(lastDay?.priceUsd ?? null)}`}
                    />
                </>
            }
            notes={
                <>
                    <ChartNote title="How to read it">
                        <p>
                            The price line takes the colour of the regime on each day: blue while
                            the market trends, orange while it reverts, grey when the evidence is
                            mixed.
                        </p>
                        <p>
                            The signal says how the market has been moving, not in which direction.
                            A falling market can trend just as strongly as a rising one.
                        </p>
                    </ChartNote>
                    <ChartNote title="Method">
                        <p>
                            Ten measures of persistence are computed on daily closes, each compared
                            with its own last 252 readings and clipped to the range −1 to +1. The
                            signal is their plain average. Above +0.25 counts as trending, below
                            −0.25 as reverting.
                        </p>
                    </ChartNote>
                    <ChartNote title="Limits">
                        <p>
                            The tests share inputs, so they are not ten independent votes. Regimes
                            are only clear after they have begun, and the last reading changes as
                            the current day trades.
                        </p>
                    </ChartNote>
                </>
            }
        >
            <div className="grid min-h-0 xl:grid-cols-[1fr_--spacing(72)]">
                <div className="h-120 min-w-0 md:h-auto">
                    <TimeSeriesChart
                        label="Bitcoin price coloured by regime, with the regime signal below"
                        panes={panes}
                        window={toTimeWindow(range, toUnixSeconds(lastDay?.date ?? ''))}
                    />
                </div>
                <aside className="border-t border-aln-line p-4 xl:border-s xl:border-t-0">
                    <div className="grid gap-4">
                        <div className="flex items-baseline justify-between text-aln-footnote text-aln-text-muted">
                            <span>Reverting</span>
                            <h2 className="text-aln-body font-medium text-aln-text">Ten tests</h2>
                            <span>Trending</span>
                        </div>
                        <ul className="grid gap-4 sm:grid-cols-2 xl:grid-cols-1">
                            {regime.components.map((component) => (
                                <DivergingBar
                                    key={component.key}
                                    label={component.name}
                                    value={component.score}
                                    extent={1}
                                    poles={{ negative: 'series2', positive: 'series1' }}
                                />
                            ))}
                        </ul>
                    </div>
                </aside>
            </div>
        </ChartScreen>
    );
}
