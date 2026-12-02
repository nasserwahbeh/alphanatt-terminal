import type { Candle, CandlePage } from '@alphanatt/market-sdk';
import { useInfiniteQuery, useQuery } from '@tanstack/react-query';
import { ToggleGroup } from 'radix-ui';
import { useMemo } from 'react';
import { useNavigate, useSearchParams } from 'react-router';
import { buttonVariants } from '~/components/button';
import { Change } from '~/components/change';
import { SegmentedControl } from '~/components/segmented-control';
import { cn } from '~/cn';
import {
    formatAxisUsd,
    formatCompactUsd,
    formatPrice,
    formatPriceTicks,
    formatSigned,
} from '~/format';
import { AssetPicker } from '~/modules/charts/asset-picker';
import { latestCandlesQuery, olderCandlesQuery } from '~/modules/charts/candles-query';
import { revalidateOn } from '~/modules/charts/chart-range';
import { ChartNote, ChartReading, ChartScreen } from '~/modules/charts/chart-screen';
import { applyLivePrice, getMovingAverage, joinCandlePages } from '~/modules/charts/price-series';
import { parseSymbol, readIntervalParam } from '~/modules/charts/chart-params.server';
import type { PlotPane } from '~/modules/charts/time-series/plot-spec';
import { TimeSeriesChart } from '~/modules/charts/time-series/time-series-chart';
import { useSearchParamSetter } from '~/modules/charts/use-search-param';
import { assetsQuery } from '~/modules/markets/assets-query';
import { describePage } from '~/page-meta';
import { market, readMarket } from '~/server/market';
import type { Route } from './+types/price';

export { RouteError as ErrorBoundary } from '~/components/route-error';

const VISIBLE_BARS = 160;
const FUNDING_DECIMALS = 4;

const INTERVALS = [
    { value: '1h', label: '1H' },
    { value: '4h', label: '4H' },
    { value: '1d', label: '1D' },
    { value: '1w', label: '1W' },
] as const;

const INTERVAL_SECONDS: Record<CandlePage['interval'], number> = {
    '1h': 3600,
    '4h': 14_400,
    '1d': 86_400,
    '1w': 604_800,
};

const OVERLAYS = [
    { value: '50', label: 'MA 50', length: 50, color: 'series1' },
    { value: '200', label: 'MA 200', length: 200, color: 'series2' },
] as const;

export const meta: Route.MetaFunction = ({ loaderData }) => {
    const asset = loaderData?.asset;

    return describePage({
        title: asset ? `${asset.symbol} ${formatPrice(asset.priceUsd)}` : 'Price',
        description: asset
            ? `${asset.name} price chart with volume, open interest and funding.`
            : 'Crypto price charts.',
    });
};

export const loader = async ({ request, params }: Route.LoaderArgs) => {
    const symbol = parseSymbol(params.symbol);
    const interval = readIntervalParam(request);

    const [candlePage, assetList] = await Promise.all([
        readMarket(
            market.GET('/v1/assets/{symbol}/candles', {
                params: { path: { symbol }, query: { interval } },
            }),
        ),
        readMarket(market.GET('/v1/assets')),
    ]);
    const asset = assetList.assets.find((candidate) => candidate.symbol === symbol);

    if (!asset) {
        // React Router renders a thrown Response through the nearest ErrorBoundary.
        // eslint-disable-next-line @typescript-eslint/only-throw-error
        throw new Response(null, { status: 404 });
    }

    return { candlePage, asset };
};

export const shouldRevalidate = revalidateOn('interval');

const buildPanes = (candles: readonly Candle[], overlays: readonly string[]): PlotPane[] => [
    {
        key: 'price',
        weight: 5,
        formatValue: formatPrice,
        formatTicks: formatPriceTicks,
        series: [
            { key: 'price', kind: 'candles', label: 'Price', candles },
            ...OVERLAYS.filter((overlay) => overlays.includes(overlay.value)).map((overlay) => ({
                key: `average-${overlay.value}`,
                kind: 'line' as const,
                label: overlay.label,
                color: overlay.color,
                isThin: true,
                points: getMovingAverage(candles, overlay.length),
            })),
        ],
    },
    {
        key: 'volume',
        weight: 1,
        formatValue: formatCompactUsd,
        formatTicks: (volumes) => volumes.map(formatAxisUsd),
        series: [
            {
                key: 'volume',
                kind: 'histogram',
                label: 'Volume',
                color: 'price',
                points: candles.map((candle) => ({
                    time: candle.time,
                    value: candle.volumeUsd,
                    color: candle.close >= candle.open ? 'up' : 'down',
                })),
            },
        ],
    },
];

export default function PriceRoute({ loaderData }: Route.ComponentProps) {
    const { candlePage } = loaderData;
    const { symbol, interval } = candlePage;
    const navigate = useNavigate();
    const [searchParams] = useSearchParams();
    const setInterval = useSearchParamSetter('interval');
    const setOverlays = useSearchParamSetter('average');
    const overlayParam = searchParams.get('average') ?? '50,200';

    const { data: latestPage } = useQuery({
        ...latestCandlesQuery(symbol, interval),
        initialData: candlePage,
    });
    const {
        data: olderPages,
        fetchNextPage,
        hasNextPage,
        isFetching,
    } = useInfiniteQuery(olderCandlesQuery(symbol, interval, candlePage.nextCursor));
    const hasOlderCandles = olderPages ? hasNextPage : candlePage.nextCursor !== null;
    const { data: assetList } = useQuery(assetsQuery);
    const asset =
        assetList?.assets.find((candidate) => candidate.symbol === symbol) ?? loaderData.asset;

    const panes = useMemo(
        () =>
            buildPanes(
                applyLivePrice(
                    joinCandlePages([latestPage, candlePage, ...(olderPages?.pages ?? [])]),
                    asset.priceUsd,
                ),
                overlayParam.split(','),
            ),
        [latestPage, candlePage, olderPages, asset.priceUsd, overlayParam],
    );
    const lastTime = candlePage.candles.at(-1)?.time ?? 0;

    return (
        <ChartScreen
            title={`${asset.name} price`}
            summary={`${symbol} against the US dollar, Binance spot.`}
            controls={
                <>
                    <AssetPicker
                        symbol={symbol}
                        onSymbolChange={(next) => {
                            void navigate({
                                pathname: `/charts/price/${next}`,
                                search: searchParams.toString(),
                            });
                        }}
                    />
                    <SegmentedControl
                        label="Candle interval"
                        value={interval}
                        options={INTERVALS}
                        onValueChange={setInterval}
                    />
                    <ToggleGroup.Root
                        type="multiple"
                        aria-label="Moving averages"
                        value={overlayParam.split(',')}
                        onValueChange={(values) => {
                            setOverlays(values.filter(Boolean).join(','));
                        }}
                        className="flex gap-1"
                    >
                        {OVERLAYS.map((overlay) => (
                            <ToggleGroup.Item
                                key={overlay.value}
                                value={overlay.value}
                                className={cn(
                                    buttonVariants({ variant: 'ghost' }),
                                    'px-2 data-[state=on]:bg-aln-hover data-[state=on]:text-aln-text',
                                )}
                            >
                                {overlay.label}
                            </ToggleGroup.Item>
                        ))}
                    </ToggleGroup.Root>
                </>
            }
            readings={
                <>
                    <ChartReading
                        label="Price"
                        value={formatPrice(asset.priceUsd)}
                        detail={<Change percentage={asset.change24hPct} hasArrow />}
                    />
                    <ChartReading
                        label="7 days"
                        value={<Change percentage={asset.change7dPct} />}
                        detail={
                            <span className="inline-flex gap-1">
                                1h <Change percentage={asset.change1hPct} />
                            </span>
                        }
                    />
                    <ChartReading
                        label="Market cap"
                        value={formatCompactUsd(asset.marketCapUsd)}
                        detail={`Rank ${asset.rank}`}
                    />
                    <ChartReading
                        label="Volume, 24h"
                        value={formatCompactUsd(asset.volume24hUsd)}
                        detail="All venues"
                    />
                    <ChartReading
                        label="Open interest"
                        value={formatCompactUsd(asset.openInterestUsd)}
                        detail={<Change percentage={asset.openInterestChange24hPct} hasArrow />}
                    />
                    <ChartReading
                        label="Funding, 8h"
                        value={
                            asset.fundingRate8hPct === null
                                ? '–'
                                : `${formatSigned(asset.fundingRate8hPct, FUNDING_DECIMALS)}%`
                        }
                        detail="Longs pay when positive"
                    />
                </>
            }
            notes={
                <>
                    <ChartNote title="Getting around">
                        <p>
                            Drag to pan and scroll to zoom. Older candles load as you approach them.
                            With the chart focused, the arrow keys step through candles, plus and
                            minus zoom, and Escape clears the cursor.
                        </p>
                    </ChartNote>
                    <ChartNote title="Sources">
                        <p>
                            Candles and volume are Binance spot pairs quoted in USDT. Four-hour and
                            weekly candles are built from smaller ones. Open interest and funding
                            are sampled from perpetual futures venues.
                        </p>
                    </ChartNote>
                    <ChartNote title="Limits">
                        <p>
                            USDT can trade slightly away from a dollar, and the last candle keeps
                            changing until it closes.
                        </p>
                    </ChartNote>
                </>
            }
        >
            <TimeSeriesChart
                key={`${symbol}-${interval}`}
                label={`${symbol} candles with volume below`}
                panes={panes}
                isIntraday={interval === '1h' || interval === '4h'}
                window={{
                    from: lastTime - VISIBLE_BARS * INTERVAL_SECONDS[interval],
                    to: lastTime,
                }}
                onReachStart={() => {
                    if (hasOlderCandles && !isFetching) {
                        void fetchNextPage();
                    }
                }}
            />
        </ChartScreen>
    );
}
