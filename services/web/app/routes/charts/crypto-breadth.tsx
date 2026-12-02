import type { MarketBreadth } from '@alphanatt/market-sdk';
import { useMemo } from 'react';
import { formatPct, formatPrice, formatPriceTicks, formatSigned } from '~/format';
import { revalidateOn, toTimeWindow, useHistoryRange } from '~/modules/charts/chart-range';
import { ChartNote, ChartReading, ChartScreen } from '~/modules/charts/chart-screen';
import { toUnixSeconds } from '~/modules/charts/chart-time';
import { RangeControl } from '~/modules/charts/range-control';
import type { PlotPane } from '~/modules/charts/time-series/plot-spec';
import { TimeSeriesChart } from '~/modules/charts/time-series/time-series-chart';
import { describePage } from '~/page-meta';
import { market, readMarket } from '~/server/market';
import type { Route } from './+types/crypto-breadth';

export { RouteError as ErrorBoundary } from '~/components/route-error';

const TITLE = 'Market breadth';
const SUMMARY = 'How many tracked assets trade above their 50 and 200 day averages.';
const DAYS_PER_WEEK = 7;

export const meta: Route.MetaFunction = () =>
    describePage({ title: `Crypto ${TITLE.toLowerCase()}`, description: SUMMARY });

export const loader = () => readMarket(market.GET('/v1/market-breadth'));

export const shouldRevalidate = revalidateOn();

const buildPanes = (breadth: MarketBreadth): PlotPane[] => [
    {
        key: 'price',
        weight: 1,
        formatValue: formatPrice,
        formatTicks: formatPriceTicks,
        isLogarithmic: true,
        series: [
            {
                key: 'price',
                kind: 'line',
                label: 'Bitcoin',
                color: 'price',
                points: breadth.history.map((day) => ({
                    time: toUnixSeconds(day.date),
                    value: day.priceUsd,
                })),
            },
        ],
    },
    {
        key: 'breadth',
        weight: 1,
        formatValue: (value) => formatPct(value, 0),
        domain: [0, 100],
        series: [
            {
                key: 'ema50',
                kind: 'line',
                label: 'Above 50 day average',
                color: 'series1',
                points: breadth.history.map((day) => ({
                    time: toUnixSeconds(day.date),
                    value: day.aboveEma50Pct,
                })),
            },
            {
                key: 'sma200',
                kind: 'line',
                label: 'Above 200 day average',
                color: 'series2',
                points: breadth.history.flatMap((day) =>
                    day.aboveSma200Pct === null
                        ? []
                        : [{ time: toUnixSeconds(day.date), value: day.aboveSma200Pct }],
                ),
            },
        ],
        zones: [
            { from: 80, to: 100, color: 'muted' },
            { from: 0, to: 20, color: 'muted' },
        ],
    },
];

const describeBreadth = (aboveEma50Pct: number): string => {
    if (aboveEma50Pct >= 80) {
        return 'Nearly everything is rising';
    }

    if (aboveEma50Pct >= 50) {
        return 'Most assets are above trend';
    }

    return aboveEma50Pct >= 20 ? 'Most assets are below trend' : 'Nearly everything is falling';
};

export default function CryptoBreadthRoute({ loaderData: breadth }: Route.ComponentProps) {
    const [range, setRange] = useHistoryRange('1y');
    const panes = useMemo(() => buildPanes(breadth), [breadth]);
    const lastDay = breadth.history.at(-1);
    const weekAgo = breadth.history.at(-1 - DAYS_PER_WEEK);
    const weekChange = weekAgo ? breadth.aboveEma50Pct - weekAgo.aboveEma50Pct : null;

    return (
        <ChartScreen
            title={TITLE}
            summary={SUMMARY}
            controls={<RangeControl value={range} onValueChange={setRange} />}
            readings={
                <>
                    <ChartReading
                        label="Above 50 day average"
                        value={formatPct(breadth.aboveEma50Pct, 0)}
                        detail={describeBreadth(breadth.aboveEma50Pct)}
                    />
                    <ChartReading
                        label="Above 200 day average"
                        value={formatPct(breadth.aboveSma200Pct, 0)}
                        detail="Long-term participation"
                    />
                    <ChartReading
                        label="Assets above"
                        value={`${breadth.aboveEma50Count} of ${breadth.trackedCount}`}
                        detail="50 day average"
                    />
                    <ChartReading
                        label="Change over a week"
                        value={`${formatSigned(weekChange, 0)} pts`}
                        detail={`Bitcoin ${formatPrice(lastDay?.priceUsd ?? null)}`}
                    />
                </>
            }
            notes={
                <>
                    <ChartNote title="How to read it">
                        <p>
                            A rally that lifts most assets is usually sturdier than one carried by
                            Bitcoin alone. Watch for price making new highs while breadth falls.
                        </p>
                        <p>
                            The shaded bands mark readings above 80% and below 20%, where moves have
                            often been stretched.
                        </p>
                    </ChartNote>
                    <ChartNote title="Method">
                        <p>
                            Each day counts the tracked assets whose close is above their 50 day
                            exponential average, and separately their 200 day simple average. An
                            asset joins once it has enough history for the average.
                        </p>
                    </ChartNote>
                    <ChartNote title="Limits">
                        <p>
                            The list is made of today’s largest assets, so coins that have since
                            collapsed are missing from the past. Older readings look healthier than
                            they felt at the time.
                        </p>
                    </ChartNote>
                </>
            }
        >
            <TimeSeriesChart
                label="Bitcoin price above the share of assets over their moving averages"
                panes={panes}
                window={toTimeWindow(range, toUnixSeconds(lastDay?.date ?? ''))}
            />
        </ChartScreen>
    );
}
