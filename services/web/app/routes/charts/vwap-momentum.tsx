import type { VwapMomentum } from '@alphanatt/market-sdk';
import { useMemo } from 'react';
import { formatPrice, formatPriceTicks, formatSigned, formatSignedPct } from '~/format';
import { AssetPicker } from '~/modules/charts/asset-picker';
import { revalidateOn, toTimeWindow, useHistoryRange } from '~/modules/charts/chart-range';
import { ChartNote, ChartReading, ChartScreen } from '~/modules/charts/chart-screen';
import { toUnixSeconds } from '~/modules/charts/chart-time';
import { RangeControl } from '~/modules/charts/range-control';
import { readSymbolParam } from '~/modules/charts/chart-params.server';
import type { PlotPane } from '~/modules/charts/time-series/plot-spec';
import { TimeSeriesChart } from '~/modules/charts/time-series/time-series-chart';
import { useSearchParamSetter } from '~/modules/charts/use-search-param';
import { describePage } from '~/page-meta';
import { market, readMarket } from '~/server/market';
import type { Route } from './+types/vwap-momentum';

export { RouteError as ErrorBoundary } from '~/components/route-error';

const TITLE = 'VWAP momentum';
const SUMMARY = 'How stretched price is from its 155 day volume-weighted average.';

const ZONE_NAMES: Record<VwapMomentum['zone'], string> = {
    extreme_oversold: 'Extremely oversold',
    oversold: 'Oversold',
    neutral: 'Neutral',
    overbought: 'Overbought',
    extreme_overbought: 'Extremely overbought',
};

export const meta: Route.MetaFunction = () => describePage({ title: TITLE, description: SUMMARY });

export const loader = ({ request }: Route.LoaderArgs) =>
    readMarket(
        market.GET('/v1/vwap-momentum', {
            params: { query: { symbol: readSymbolParam(request) } },
        }),
    );

export const shouldRevalidate = revalidateOn('symbol');

const buildPanes = (momentum: VwapMomentum): PlotPane[] => [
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
                })),
            },
            {
                key: 'vwap',
                kind: 'line',
                label: '155 day VWAP',
                color: 'series1',
                points: momentum.history.map((day) => ({
                    time: toUnixSeconds(day.date),
                    value: day.vwapUsd,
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
                label: 'Z-score',
                points: momentum.history.map((day) => ({
                    time: toUnixSeconds(day.date),
                    value: day.zScore,
                })),
            },
        ],
        levels: [
            { value: 2, label: 'Extreme high', color: 'muted' },
            { value: -2, label: 'Extreme low', color: 'muted' },
        ],
    },
];

export default function VwapMomentumRoute({ loaderData: momentum }: Route.ComponentProps) {
    const [range, setRange] = useHistoryRange('2y');
    const setSymbol = useSearchParamSetter('symbol');
    const panes = useMemo(() => buildPanes(momentum), [momentum]);
    const lastDay = momentum.history.at(-1);
    const gapPct = lastDay ? (lastDay.priceUsd / momentum.vwapUsd - 1) * 100 : null;
    const belowCount = momentum.history.filter((day) => day.zScore <= momentum.zScore).length;
    const percentile = Math.round((belowCount / momentum.history.length) * 100);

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
                        label="Z-score"
                        value={formatSigned(momentum.zScore)}
                        tone={momentum.zScore < 0 ? 'down' : 'up'}
                        detail={ZONE_NAMES[momentum.zone]}
                    />
                    <ChartReading
                        label="Price"
                        value={formatPrice(lastDay?.priceUsd ?? null)}
                        detail={momentum.symbol}
                    />
                    <ChartReading
                        label="155 day VWAP"
                        value={formatPrice(momentum.vwapUsd)}
                        detail={`Price is ${formatSignedPct(gapPct)} away`}
                    />
                    <ChartReading
                        label="Higher than"
                        value={`${percentile}% of days`}
                        detail="Since the series began"
                    />
                </>
            }
            notes={
                <>
                    <ChartNote title="How to read it">
                        <p>
                            The volume-weighted average approximates what recent buyers paid. Above
                            zero the typical buyer is in profit, below zero they are under water.
                        </p>
                        <p>
                            Beyond ±2 the gap is large by the asset’s own standards. In strong
                            trends it can stay there for weeks.
                        </p>
                    </ChartNote>
                    <ChartNote title="Method">
                        <p>
                            The average weights each daily close by the dollar volume traded that
                            day over a rolling 155 days. The gap between price and average is
                            divided by its own rolling one-year deviation.
                        </p>
                    </ChartNote>
                    <ChartNote title="Limits">
                        <p>
                            Volume comes from Binance spot only, so it is a sample of trading, not
                            the cost basis of every holder.
                        </p>
                    </ChartNote>
                </>
            }
        >
            <TimeSeriesChart
                label={`${momentum.symbol} price and 155 day VWAP, with the z-score of the gap below`}
                panes={panes}
                window={toTimeWindow(range, toUnixSeconds(lastDay?.date ?? ''))}
            />
        </ChartScreen>
    );
}
