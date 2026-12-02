import type { DcaValuation } from '@alphanatt/market-sdk';
import { useMemo } from 'react';
import { formatPrice, formatPriceTicks, formatSigned } from '~/format';
import { revalidateOn, toTimeWindow, useHistoryRange } from '~/modules/charts/chart-range';
import { ChartNote, ChartReading, ChartScreen } from '~/modules/charts/chart-screen';
import { toUnixSeconds } from '~/modules/charts/chart-time';
import { VALUATION_NAMES } from '~/modules/charts/model-names';
import { RangeControl } from '~/modules/charts/range-control';
import type { PlotPane } from '~/modules/charts/time-series/plot-spec';
import { TimeSeriesChart } from '~/modules/charts/time-series/time-series-chart';
import { AccumulationPlanner } from '~/modules/indicators/dca/accumulation-planner';
import { describePage } from '~/page-meta';
import { market, readMarket } from '~/server/market';
import type { Route } from './+types/dca';

export { RouteError as ErrorBoundary } from '~/components/route-error';

const TITLE = 'DCA valuation';
const SUMMARY = 'How much Bitcoin to accumulate at today’s price, from its distance to trend.';
const THRESHOLD = 1.5;

const TONES = { undervalued: 'up', fair: undefined, overvalued: 'down' } as const;

export const meta: Route.MetaFunction = () =>
    describePage({ title: `Bitcoin ${TITLE}`, description: SUMMARY });

export const loader = () => readMarket(market.GET('/v1/dca-valuation'));

export const shouldRevalidate = revalidateOn();

const buildPanes = (valuation: DcaValuation): PlotPane[] => [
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
                points: valuation.history.map((day) => ({
                    time: toUnixSeconds(day.date),
                    value: day.priceUsd,
                    ...(day.zScore <= -THRESHOLD && { color: 'up' as const }),
                    ...(day.zScore >= THRESHOLD && { color: 'down' as const }),
                })),
            },
        ],
    },
    {
        key: 'score',
        weight: 1,
        formatValue: (value) => formatSigned(value),
        series: [
            {
                key: 'score',
                kind: 'line',
                label: 'Valuation z-score',
                color: 'price',
                points: valuation.history.map((day) => ({
                    time: toUnixSeconds(day.date),
                    value: day.zScore,
                })),
            },
        ],
        levels: [
            { value: THRESHOLD, label: 'Overvalued', color: 'down' },
            { value: -THRESHOLD, label: 'Undervalued', color: 'up' },
        ],
        zones: [
            { from: THRESHOLD, to: 4, color: 'down' },
            { from: -4, to: -THRESHOLD, color: 'up' },
        ],
    },
];

export default function DcaValuationRoute({ loaderData: valuation }: Route.ComponentProps) {
    const [range, setRange] = useHistoryRange('2y');
    const panes = useMemo(() => buildPanes(valuation), [valuation]);
    const lastDay = valuation.history.at(-1);

    return (
        <ChartScreen
            title={TITLE}
            summary={SUMMARY}
            controls={<RangeControl value={range} onValueChange={setRange} />}
            readings={
                <>
                    <ChartReading
                        label="Valuation"
                        value={VALUATION_NAMES[valuation.label]}
                        tone={TONES[valuation.label]}
                        detail={`Buy ${valuation.multiplier.toFixed(2)}x the usual amount`}
                    />
                    <ChartReading
                        label="Z-score"
                        value={formatSigned(valuation.zScore)}
                        detail={`Bitcoin ${formatPrice(valuation.priceUsd)}`}
                    />
                    {valuation.components.map((component) => (
                        <ChartReading
                            key={component.key}
                            label={`Against ${component.name.toLowerCase()}`}
                            value={formatSigned(component.zScore)}
                            detail={`${Math.round(component.weight * 100)}% of the score`}
                        />
                    ))}
                </>
            }
            notes={
                <>
                    <ChartNote title="How to read it">
                        <p>
                            The line turns green on days Bitcoin was stretched below its averages
                            and red when it was stretched above them.
                        </p>
                        <p>
                            The suggested multiple doubles at a score of −1.5, halves at +1.5, and
                            stays between a quarter and three times your usual amount.
                        </p>
                    </ChartNote>
                    <ChartNote title="Method">
                        <p>
                            Price is compared with its 50, 200 and 365 day averages, each gap
                            measured in standard deviations over the same window. The score is their
                            weighted sum, limited to ±4.
                        </p>
                    </ChartNote>
                    <ChartNote title="Limits">
                        <p>
                            This is a mean-reversion rule. In a long decline it keeps asking for
                            more, and in a long rally it keeps asking for less. One asset’s history
                            is a small sample to judge it by.
                        </p>
                    </ChartNote>
                </>
            }
        >
            <div className="grid min-h-0 xl:grid-cols-[1fr_--spacing(96)]">
                <div className="h-120 min-w-0 md:h-auto md:min-h-120">
                    <TimeSeriesChart
                        label="Bitcoin price coloured by valuation, with the valuation score below"
                        panes={panes}
                        window={toTimeWindow(range, toUnixSeconds(lastDay?.date ?? ''))}
                    />
                </div>
                <aside className="border-t border-aln-line xl:border-s xl:border-t-0">
                    <AccumulationPlanner valuation={valuation} />
                </aside>
            </div>
        </ChartScreen>
    );
}
