import type { VolatilityAdjustedMomentum } from '@alphanatt/market-sdk';
import { useMemo } from 'react';
import { formatDate, formatPrice, formatPriceTicks, formatSigned, formatSignedPct } from '~/format';
import { AssetPicker } from '~/modules/charts/asset-picker';
import { revalidateOn, toTimeWindow, useHistoryRange } from '~/modules/charts/chart-range';
import { ChartNote, ChartReading, ChartScreen } from '~/modules/charts/chart-screen';
import { toUnixSeconds } from '~/modules/charts/chart-time';
import { SIGNAL_NAMES } from '~/modules/charts/model-names';
import type { ChartColor } from '~/modules/charts/palette';
import { cssColor } from '~/modules/charts/palette';
import { RangeControl } from '~/modules/charts/range-control';
import { readSymbolParam } from '~/modules/charts/chart-params.server';
import type { PlotPane } from '~/modules/charts/time-series/plot-spec';
import { TimeSeriesChart } from '~/modules/charts/time-series/time-series-chart';
import { useSearchParamSetter } from '~/modules/charts/use-search-param';
import { describePage } from '~/page-meta';
import { market, readMarket } from '~/server/market';
import type { Route } from './+types/vams';

export { RouteError as ErrorBoundary } from '~/components/route-error';

const TITLE = 'Volatility-adjusted momentum';
const SUMMARY = 'Momentum per unit of risk, with a probable trading range.';

type Signal = VolatilityAdjustedMomentum['signal'];

const SIGNAL_COLORS: Record<Signal, ChartColor> = {
    bullish: 'up',
    neutral: 'price',
    bearish: 'down',
};

const SIGNAL_TONES = { bullish: 'up', neutral: undefined, bearish: 'down' } as const;

export const meta: Route.MetaFunction = () => describePage({ title: TITLE, description: SUMMARY });

export const loader = ({ request }: Route.LoaderArgs) =>
    readMarket(
        market.GET('/v1/volatility-adjusted-momentum', {
            params: { query: { symbol: readSymbolParam(request) } },
        }),
    );

export const shouldRevalidate = revalidateOn('symbol');

const buildPanes = (momentum: VolatilityAdjustedMomentum): PlotPane[] => [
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
                label: momentum.symbol,
                color: 'price',
                points: momentum.history.map((day) => ({
                    time: toUnixSeconds(day.date),
                    value: day.priceUsd,
                    color: SIGNAL_COLORS[day.signal],
                })),
            },
        ],
        bands: [
            {
                key: 'range',
                label: 'Probable range',
                color: 'price',
                points: momentum.history.map((day) => ({
                    time: toUnixSeconds(day.date),
                    low: day.rangeLowUsd,
                    high: day.rangeHighUsd,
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
                kind: 'baseline',
                base: 0,
                label: 'Score',
                points: momentum.history.map((day) => ({
                    time: toUnixSeconds(day.date),
                    value: day.score,
                })),
            },
        ],
        levels: [
            { value: 0.5, label: 'Bullish', color: 'up' },
            { value: -0.5, label: 'Bearish', color: 'down' },
        ],
    },
];

const OutcomeTable = ({ outcomes }: Pick<VolatilityAdjustedMomentum, 'outcomes'>) => (
    <table className="w-full text-end">
        <caption className="pb-2 text-start text-aln-body font-medium">
            What followed each signal
        </caption>
        <thead className="text-aln-footnote text-aln-text-muted">
            <tr className="[&>th]:pb-2 [&>th]:font-normal">
                <th scope="col" className="text-start">
                    Signal
                </th>
                <th scope="col">Days</th>
                <th scope="col">Return, 21d</th>
                <th scope="col">Drawdown, 21d</th>
            </tr>
        </thead>
        <tbody>
            {outcomes.map((outcome) => (
                <tr
                    key={outcome.signal}
                    className="[&>*]:border-t [&>*]:border-aln-line [&>*]:py-2"
                >
                    <th scope="row" className="text-start font-normal">
                        <span className="inline-flex items-center gap-2">
                            <span
                                aria-hidden
                                className="size-2 rounded-aln-pill"
                                style={{ backgroundColor: cssColor(SIGNAL_COLORS[outcome.signal]) }}
                            />
                            {SIGNAL_NAMES[outcome.signal]}
                        </span>
                    </th>
                    <td className="text-aln-text-secondary">{outcome.dayCount}</td>
                    <td>{formatSignedPct(outcome.meanForwardReturn21dPct)}</td>
                    <td>{formatSignedPct(outcome.meanForwardDrawdown21dPct)}</td>
                </tr>
            ))}
        </tbody>
    </table>
);

export default function VamsRoute({ loaderData: momentum }: Route.ComponentProps) {
    const [range, setRange] = useHistoryRange('1y');
    const setSymbol = useSearchParamSetter('symbol');
    const panes = useMemo(() => buildPanes(momentum), [momentum]);
    const lastDay = momentum.history.at(-1);
    const priceUsd = lastDay?.priceUsd ?? null;
    const toDistance = (levelUsd: number) =>
        priceUsd === null ? null : (levelUsd / priceUsd - 1) * 100;

    return (
        <ChartScreen
            title={TITLE}
            summary={SUMMARY}
            controls={
                <>
                    <AssetPicker symbol={momentum.symbol} onSymbolChange={setSymbol} />
                    <RangeControl value={range} onValueChange={setRange} />
                </>
            }
            readings={
                <>
                    <ChartReading
                        label="Signal"
                        value={SIGNAL_NAMES[momentum.signal]}
                        tone={SIGNAL_TONES[momentum.signal]}
                        detail={`Since ${formatDate(momentum.signalSince)}`}
                    />
                    <ChartReading
                        label="Score"
                        value={formatSigned(momentum.score)}
                        detail="Beyond ±0.5 counts as a signal"
                    />
                    <ChartReading
                        label="Price"
                        value={formatPrice(priceUsd)}
                        detail={momentum.symbol}
                    />
                    <ChartReading
                        label="Range low"
                        value={formatPrice(momentum.rangeLowUsd)}
                        detail={`${formatSignedPct(toDistance(momentum.rangeLowUsd))} from price`}
                    />
                    <ChartReading
                        label="Range high"
                        value={formatPrice(momentum.rangeHighUsd)}
                        detail={`${formatSignedPct(toDistance(momentum.rangeHighUsd))} from price`}
                    />
                </>
            }
            notes={
                <>
                    <OutcomeTable outcomes={momentum.outcomes} />
                    <ChartNote title="How to read it">
                        <p>
                            The price line is green on bullish days, red on bearish days and grey in
                            between. The shaded band is where the next close is likely to land.
                        </p>
                        <p>
                            Dividing momentum by volatility means a calm climb scores higher than a
                            violent one of the same size.
                        </p>
                    </ChartNote>
                    <ChartNote title="Method and limits">
                        <p>
                            The 21 day return is divided by the 21 day volatility, compared with its
                            last 150 readings and smoothed. The range is a 10 day average plus and
                            minus 1.9 times the asset’s average daily high-to-low move.
                        </p>
                        <p>
                            The outcomes are averages over overlapping windows from the same history
                            the settings were tuned on. They describe the past and flatter the
                            model.
                        </p>
                    </ChartNote>
                </>
            }
        >
            <TimeSeriesChart
                label={`${momentum.symbol} price coloured by momentum signal with its probable range, and the score below`}
                panes={panes}
                window={toTimeWindow(range, toUnixSeconds(lastDay?.date ?? ''))}
            />
        </ChartScreen>
    );
}
