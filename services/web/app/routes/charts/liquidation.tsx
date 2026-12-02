import type { LiquidationMap } from '@alphanatt/market-sdk';
import { useEffect, useMemo, useState } from 'react';
import { SegmentedControl } from '~/components/segmented-control';
import { formatPrice, formatPriceTicks, formatSignedPct } from '~/format';
import { AssetPicker } from '~/modules/charts/asset-picker';
import { revalidateOn } from '~/modules/charts/chart-range';
import { ChartNote, ChartReading, ChartScreen } from '~/modules/charts/chart-screen';
import { ClusterList } from '~/modules/charts/liquidation/cluster-list';
import { DensityDrawing } from '~/modules/charts/liquidation/density-drawing';
import { decodeDensity, readDensity } from '~/modules/charts/liquidation/density';
import { ThresholdSlider } from '~/modules/charts/liquidation/threshold-slider';
import { RampKey } from '~/modules/charts/ramp-key';
import { RAMP_GRADIENT } from '~/modules/charts/ramps';
import { readLiquidationRangeParam, readSymbolParam } from '~/modules/charts/chart-params.server';
import type { PlotPane } from '~/modules/charts/time-series/plot-spec';
import { TimeSeriesChart } from '~/modules/charts/time-series/time-series-chart';
import type { PlotCursor } from '~/modules/charts/time-series/time-series-plot';
import { useSearchParamSetter } from '~/modules/charts/use-search-param';
import { describePage } from '~/page-meta';
import { market, readMarket } from '~/server/market';
import type { Route } from './+types/liquidation';

export { RouteError as ErrorBoundary } from '~/components/route-error';

const TITLE = 'Liquidation map';
const SUMMARY = 'Where leveraged positions opened over the range would be forced to close.';
const DEFAULT_THRESHOLD = 12;
const PROFILE_OFFSET_SHARE = 0.16;
const INTRADAY_RANGES: readonly string[] = ['7d', '14d', '1m', '3m'];

const RANGES = [
    { value: '7d', label: '7D' },
    { value: '14d', label: '14D' },
    { value: '1m', label: '1M' },
    { value: '3m', label: '3M' },
    { value: '6m', label: '6M' },
    { value: '1y', label: '1Y' },
] as const;

export const meta: Route.MetaFunction = ({ loaderData }) =>
    describePage({
        title: `${loaderData?.symbol ?? 'Crypto'} liquidation map`,
        description: SUMMARY,
    });

export const loader = ({ request }: Route.LoaderArgs) =>
    readMarket(
        market.GET('/v1/liquidation-map', {
            params: {
                query: {
                    symbol: readSymbolParam(request),
                    range: readLiquidationRangeParam(request),
                },
            },
        }),
    );

export const shouldRevalidate = revalidateOn('symbol', 'range');

const buildPanes = (map: LiquidationMap): PlotPane[] => [
    {
        key: 'price',
        weight: 1,
        formatValue: formatPrice,
        formatTicks: formatPriceTicks,
        series: [{ key: 'price', kind: 'candles', label: 'Price', candles: map.candles }],
    },
];

const describeBalance = (map: LiquidationMap) => {
    const { above, below } = map.profile.reduce(
        (totals, intensity, bucket) => {
            const isAbove = map.priceMinUsd + bucket * map.priceStepUsd > map.priceUsd;

            return {
                above: totals.above + (isAbove ? intensity : 0),
                below: totals.below + (isAbove ? 0 : intensity),
            };
        },
        { above: 0, below: 0 },
    );
    const aboveShare = above + below === 0 ? 0 : (above / (above + below)) * 100;

    return {
        value: `${Math.round(aboveShare)} / ${Math.round(100 - aboveShare)}`,
        detail: aboveShare >= 50 ? 'More shorts at risk above' : 'More longs at risk below',
    };
};

export default function LiquidationRoute({ loaderData: map }: Route.ComponentProps) {
    const setSymbol = useSearchParamSetter('symbol');
    const setRange = useSearchParamSetter('range');
    const [threshold, setThreshold] = useState(DEFAULT_THRESHOLD);
    const [cursor, setCursor] = useState<PlotCursor | null>(null);

    const panes = useMemo(() => buildPanes(map), [map]);
    const grid = useMemo(
        () => ({
            cells: decodeDensity(map.density),
            bucketCount: map.bucketCount,
            priceMinUsd: map.priceMinUsd,
            priceStepUsd: map.priceStepUsd,
        }),
        [map],
    );
    const drawing = useMemo(() => new DensityDrawing(grid, map.profile), [grid, map.profile]);

    useEffect(() => {
        drawing.setThreshold(threshold);
    }, [drawing, threshold]);

    const cursorPrice = cursor?.price ?? null;
    const intensity =
        cursor && cursorPrice !== null
            ? readDensity(
                  grid,
                  map.candles.findIndex((candle) => candle.time === cursor.time),
                  cursorPrice,
              )
            : null;
    const [heaviestShort] = map.shortClusters;
    const [heaviestLong] = map.longClusters;
    const balance = describeBalance(map);

    return (
        <ChartScreen
            title={TITLE}
            summary={SUMMARY}
            controls={
                <>
                    <AssetPicker symbol={map.symbol} onSymbolChange={setSymbol} />
                    <SegmentedControl
                        label="Lookback"
                        value={map.range}
                        options={RANGES}
                        onValueChange={setRange}
                    />
                </>
            }
            readings={
                <>
                    <ChartReading
                        label="Price"
                        value={formatPrice(map.priceUsd)}
                        detail={map.symbol}
                    />
                    <ChartReading
                        label="Heaviest level above"
                        value={formatPrice(heaviestShort?.priceUsd ?? null)}
                        detail={
                            heaviestShort
                                ? `Shorts close ${formatSignedPct(heaviestShort.distancePct)} away`
                                : 'None in this range'
                        }
                    />
                    <ChartReading
                        label="Heaviest level below"
                        value={formatPrice(heaviestLong?.priceUsd ?? null)}
                        detail={
                            heaviestLong
                                ? `Longs close ${formatSignedPct(heaviestLong.distancePct)} away`
                                : 'None in this range'
                        }
                    />
                    <ChartReading
                        label="Above / below price"
                        value={balance.value}
                        detail={balance.detail}
                    />
                </>
            }
            notes={
                <>
                    <ChartNote title="How to read it">
                        <p>
                            Bright rows are prices where many positions would be force-closed. They
                            run forward in time until price trades through them, then fade. Forced
                            orders feed a move, so price often accelerates into a bright row.
                        </p>
                        <p>
                            The bars on the right edge are the levels still open after the last
                            candle.
                        </p>
                    </ChartNote>
                    <ChartNote title="Method">
                        <p>
                            Every candle is assumed to open long and short positions at its mid
                            price, spread over leverage from 2x to 125x and weighted by traded
                            volume. Each position’s liquidation price adds to the map. Brightness is
                            relative to the strongest rows in view.
                        </p>
                    </ChartNote>
                    <ChartNote title="Limits">
                        <p>
                            This is a model. Exchanges do not publish open positions, so real
                            entries, leverage and added margin are unknown. Use it to see where
                            pressure could be, not how many dollars are waiting there.
                        </p>
                    </ChartNote>
                </>
            }
        >
            <div className="grid min-h-0 xl:grid-cols-[1fr_--spacing(72)]">
                <div className="grid min-h-0 min-w-0 grid-rows-[auto_1fr]">
                    <div className="flex flex-wrap items-center justify-between gap-x-4 border-b border-aln-line px-4 py-1">
                        <RampKey gradient={RAMP_GRADIENT} lowLabel="Few" highLabel="Many" />
                        <ThresholdSlider value={threshold} onValueChange={setThreshold} />
                    </div>
                    <div className="h-120 min-w-0 md:h-auto">
                        <TimeSeriesChart
                            label={`${map.symbol} candles over modelled liquidation density`}
                            panes={panes}
                            window={null}
                            isIntraday={INTRADAY_RANGES.includes(map.range)}
                            rightOffsetBars={Math.round(map.candles.length * PROFILE_OFFSET_SHARE)}
                            drawing={drawing}
                            onCursorChange={setCursor}
                            readout={
                                intensity !== null && (
                                    <span className="text-aln-text-muted">
                                        Density at {formatPrice(cursorPrice)}{' '}
                                        <span className="font-medium text-aln-text">
                                            {Math.round(intensity)}
                                        </span>
                                    </span>
                                )
                            }
                        />
                    </div>
                </div>
                <aside className="grid content-start gap-6 border-t border-aln-line p-4 sm:grid-cols-2 xl:grid-cols-1 xl:border-s xl:border-t-0">
                    <ClusterList
                        title="Shorts close above"
                        clusters={map.shortClusters}
                        emptyText="No levels above price in this range."
                    />
                    <ClusterList
                        title="Longs close below"
                        clusters={map.longClusters}
                        emptyText="No levels below price in this range."
                    />
                </aside>
            </div>
        </ChartScreen>
    );
}
