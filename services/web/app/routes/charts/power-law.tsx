import type { PowerLaw } from '@alphanatt/market-sdk';
import { useMemo } from 'react';
import { useSearchParams } from 'react-router';
import { SegmentedControl } from '~/components/segmented-control';
import { formatDate, formatPrice, formatPriceTicks, formatSignedPct } from '~/format';
import { revalidateOn, toTimeWindow, useHistoryRange } from '~/modules/charts/chart-range';
import { ChartNote, ChartReading, ChartScreen } from '~/modules/charts/chart-screen';
import { toUnixSeconds } from '~/modules/charts/chart-time';
import { LinePlot } from '~/modules/charts/line-plot';
import type { LinePlotSeries } from '~/modules/charts/line-plot';
import {
    buildTrend,
    getModelAge,
    getModelDate,
    getPlottedHistory,
} from '~/modules/charts/power-law-trend';
import { RangeControl } from '~/modules/charts/range-control';
import type { PlotPane } from '~/modules/charts/time-series/plot-spec';
import { TimeSeriesChart } from '~/modules/charts/time-series/time-series-chart';
import { useSearchParamSetter } from '~/modules/charts/use-search-param';
import { describePage } from '~/page-meta';
import { market, readMarket } from '~/server/market';
import type { Route } from './+types/power-law';

export { RouteError as ErrorBoundary } from '~/components/route-error';

const TITLE = 'Power law';
const SUMMARY = 'Bitcoin against its long-run log-log trend, and how far it has strayed.';

const axisPrice = new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    notation: 'compact',
    maximumSignificantDigits: 1,
});

const formatAxisPrice = (price: number) => axisPrice.format(price);

const AXES = [
    { value: 'time', label: 'Calendar' },
    { value: 'log', label: 'Log-log' },
] as const;

type AxisMode = (typeof AXES)[number]['value'];

export const meta: Route.MetaFunction = () =>
    describePage({ title: `Bitcoin ${TITLE.toLowerCase()}`, description: SUMMARY });

export const loader = () => readMarket(market.GET('/v1/power-law'));

export const shouldRevalidate = revalidateOn();

const buildPanes = (model: PowerLaw): PlotPane[] => {
    const history = getPlottedHistory(model);
    const trend = buildTrend(model);
    const scaleTrend = (multiplier: number) =>
        trend.map((day) => ({
            time: toUnixSeconds(day.date),
            value: day.trendUsd * multiplier,
        }));

    return [
        {
            key: 'price',
            weight: 3,
            formatValue: formatPrice,
            formatTicks: formatPriceTicks,
            isLogarithmic: true,
            series: [
                {
                    key: 'price',
                    kind: 'line',
                    label: 'Bitcoin',
                    color: 'price',
                    points: history.map((day) => ({
                        time: toUnixSeconds(day.date),
                        value: day.priceUsd,
                    })),
                },
                {
                    key: 'trend',
                    kind: 'line',
                    label: 'Trend',
                    color: 'series1',
                    points: scaleTrend(1),
                },
                {
                    key: 'resistance',
                    kind: 'line',
                    label: '90th percentile',
                    color: 'down',
                    isReference: true,
                    points: scaleTrend(model.resistanceMultiplier),
                },
                {
                    key: 'support',
                    kind: 'line',
                    label: '10th percentile',
                    color: 'up',
                    isReference: true,
                    points: scaleTrend(model.supportMultiplier),
                },
            ],
        },
        {
            key: 'percentile',
            weight: 1,
            formatValue: (value) => value.toFixed(0),
            domain: [0, 100],
            series: [
                {
                    key: 'percentile',
                    kind: 'area',
                    label: 'Percentile of deviation',
                    color: 'series1',
                    points: history.map((day) => ({
                        time: toUnixSeconds(day.date),
                        value: day.percentile,
                    })),
                },
            ],
            zones: [
                { from: 90, to: 100, color: 'down' },
                { from: 0, to: 10, color: 'up' },
            ],
        },
    ];
};

const buildLogSeries = (model: PowerLaw): LinePlotSeries[] => {
    const history = getPlottedHistory(model);
    const trend = buildTrend(model);
    const scaleTrend = (multiplier: number) =>
        trend.map((day) => ({ x: day.age, y: day.trendUsd * multiplier }));

    return [
        {
            key: 'price',
            label: 'Bitcoin',
            color: 'price',
            points: history.map((day) => ({
                x: getModelAge(model.genesisDate, day.date),
                y: day.priceUsd,
            })),
        },
        { key: 'trend', label: 'Trend', color: 'series1', points: scaleTrend(1) },
        {
            key: 'resistance',
            label: '90th percentile',
            color: 'down',
            isReference: true,
            points: scaleTrend(model.resistanceMultiplier),
        },
        {
            key: 'support',
            label: '10th percentile',
            color: 'up',
            isReference: true,
            points: scaleTrend(model.supportMultiplier),
        },
    ];
};

const getYearTicks = (model: PowerLaw): number[] => {
    const firstYear = Number(model.genesisDate.slice(0, 4)) + 1;

    return [0, 1, 2, 4, 7, 11, 17].map((offset) =>
        getModelAge(model.genesisDate, `${firstYear + offset}-01-01`),
    );
};

export default function PowerLawRoute({ loaderData: model }: Route.ComponentProps) {
    const [searchParams] = useSearchParams();
    const setAxis = useSearchParamSetter('axis');
    const axis: AxisMode = searchParams.get('axis') === 'log' ? 'log' : 'time';
    const [range, setRange] = useHistoryRange('all');
    const panes = useMemo(() => buildPanes(model), [model]);
    const logSeries = useMemo(() => buildLogSeries(model), [model]);
    const lastDay = model.history.at(-1);
    const horizon = model.projection.at(-1);

    return (
        <ChartScreen
            title={TITLE}
            summary={SUMMARY}
            controls={
                <>
                    <SegmentedControl
                        label="Horizontal axis"
                        value={axis}
                        options={AXES}
                        onValueChange={setAxis}
                    />
                    {axis === 'time' && <RangeControl value={range} onValueChange={setRange} />}
                </>
            }
            readings={
                <>
                    <ChartReading
                        label="Price"
                        value={formatPrice(model.priceUsd)}
                        detail={`${formatSignedPct((model.priceUsd / model.trendUsd - 1) * 100)} from trend`}
                    />
                    <ChartReading
                        label="Trend today"
                        value={formatPrice(model.trendUsd)}
                        detail="Fitted price"
                    />
                    <ChartReading
                        label="Percentile"
                        value={Math.round(model.percentile)}
                        detail="Of every gap from trend"
                    />
                    <ChartReading
                        label="Fit"
                        value={`R² ${model.rSquared.toFixed(3)}`}
                        detail={`Exponent ${model.exponent.toFixed(2)}`}
                    />
                    <ChartReading
                        label="Trend projection"
                        value={formatPrice(horizon?.trendUsd ?? null)}
                        detail={horizon ? formatDate(horizon.date) : undefined}
                    />
                </>
            }
            notes={
                <>
                    <ChartNote title="How to read it">
                        <p>
                            On a log-log plot a power law is a straight line. Bitcoin has wandered
                            around one for its whole history, and the dashed lines contain 80% of
                            days.
                        </p>
                    </ChartNote>
                    <ChartNote title="Method">
                        <p>
                            A least-squares line through the logarithm of price against the
                            logarithm of days since {formatDate(model.genesisDate)}. The percentile
                            ranks today’s gap from the line against every other day. Prices before
                            exchange data come from Coin Metrics.
                        </p>
                    </ChartNote>
                    <ChartNote title="Limits">
                        <p>
                            The line is refitted every day with hindsight, so past percentiles were
                            not knowable at the time. A high R² is easy for any two growing series
                            and does not make the projection a forecast.
                        </p>
                    </ChartNote>
                </>
            }
        >
            {axis === 'time' ? (
                <TimeSeriesChart
                    label="Bitcoin price with its power law trend and percentile bands, and the deviation percentile below"
                    panes={panes}
                    window={toTimeWindow(range, toUnixSeconds(lastDay?.date ?? ''))}
                />
            ) : (
                <LinePlot
                    label="Bitcoin price against days since the model origin, both on logarithmic axes"
                    series={logSeries}
                    xAxis={{
                        scale: 'log',
                        format: (age) => getModelDate(model.genesisDate, age).slice(0, 4),
                        ticks: getYearTicks(model),
                    }}
                    yAxis={{ scale: 'log', format: formatAxisPrice }}
                    formatValue={formatPrice}
                    formatPosition={(age) => formatDate(getModelDate(model.genesisDate, age))}
                />
            )}
        </ChartScreen>
    );
}
