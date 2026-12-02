import type { VolatilitySurface } from '@alphanatt/market-sdk';
import { useMemo } from 'react';
import { SegmentedControl } from '~/components/segmented-control';
import { formatPct, formatPrice, formatSigned } from '~/format';
import { revalidateOn } from '~/modules/charts/chart-range';
import { ChartNote, ChartReading, ChartScreen } from '~/modules/charts/chart-screen';
import { toUnixSeconds } from '~/modules/charts/chart-time';
import { readCurrencyParam } from '~/modules/charts/chart-params.server';
import { OPTION_CURRENCIES } from '~/modules/charts/option-currencies';
import { formatExpiry } from '~/modules/charts/expiry-label';
import { LinePlot } from '~/modules/charts/line-plot';
import { MatrixPlot } from '~/modules/charts/matrix-plot';
import { PlotRegion } from '~/modules/charts/plot-region';
import { RampKey } from '~/modules/charts/ramp-key';
import { RAMP_GRADIENT, rampColor } from '~/modules/charts/ramps';
import type { PlotPane } from '~/modules/charts/time-series/plot-spec';
import { TimeSeriesChart } from '~/modules/charts/time-series/time-series-chart';
import { useSearchParamSetter } from '~/modules/charts/use-search-param';
import { describePage } from '~/page-meta';
import { market, readMarket } from '~/server/market';
import type { Route } from './+types/iv-heatmap';

export { RouteError as ErrorBoundary } from '~/components/route-error';

const TITLE = 'Volatility surface';
const SUMMARY = 'What Deribit options imply about future movement, by strike and expiry.';
const DAYS_PER_YEAR = 365;
const HIGH_PERCENTILE = 0.97;
const MONEYNESS_TICK_PCT = 10;
const EXPIRY_TICKS = [7, 30, 90, 180, 365];

export const meta: Route.MetaFunction = ({ loaderData }) =>
    describePage({
        title: `${loaderData?.currency ?? 'Crypto'} implied volatility surface`,
        description: SUMMARY,
    });

export const loader = ({ request }: Route.LoaderArgs) =>
    readMarket(
        market.GET('/v1/volatility-surface', {
            params: { query: { currency: readCurrencyParam(request) } },
        }),
    );

export const shouldRevalidate = revalidateOn('currency');

const getSurfaceDomain = (surface: VolatilitySurface): [number, number] => {
    const marks = surface.ivPct
        .flat()
        .filter((mark) => mark !== null)
        .sort((left, right) => left - right);

    return [marks[0] ?? 0, marks[Math.floor(marks.length * HIGH_PERCENTILE)] ?? 1];
};

const buildVolatilityPanes = (surface: VolatilitySurface): PlotPane[] => [
    {
        key: 'volatility',
        weight: 1,
        formatValue: (value) => formatPct(value),
        series: [
            {
                key: 'implied',
                kind: 'line',
                label: 'Implied',
                color: 'series1',
                points: surface.volatilityIndex.map((day) => ({
                    time: toUnixSeconds(day.date),
                    value: day.value,
                })),
            },
            {
                key: 'realized',
                kind: 'line',
                label: 'Realised',
                color: 'series2',
                points: surface.realizedVolatility30d.map((day) => ({
                    time: toUnixSeconds(day.date),
                    value: day.value,
                })),
            },
        ],
    },
];

const formatDays = (days: number) => (days < 1 ? '<1d' : `${Math.round(days)}d`);

export default function VolatilitySurfaceRoute({ loaderData: surface }: Route.ComponentProps) {
    const setCurrency = useSearchParamSetter('currency');
    const panes = useMemo(() => buildVolatilityPanes(surface), [surface]);
    const [lowestIv, highestIv] = getSurfaceDomain(surface);

    const rowOrder = surface.moneynessPct.map((_distance, position) => position).toReversed();
    const atTheMoneyRow = rowOrder.findIndex((row) => surface.moneynessPct[row] === 0);
    const implied = surface.volatilityIndex.at(-1)?.value ?? null;
    const realized = surface.realizedVolatility30d.at(-1)?.value ?? null;
    const monthExpiry = surface.expiries.reduce(
        (nearest, expiry) =>
            Math.abs(expiry.daysToExpiry - 30) < Math.abs(nearest.daysToExpiry - 30)
                ? expiry
                : nearest,
        surface.expiries[0] ?? {
            expiry: '',
            daysToExpiry: 0,
            atmIvPct: 0,
            skew25dPct: null,
            openInterestUsd: 0,
        },
    );
    const lastExpiry = surface.expiries.at(-1);
    const expiryTicks = EXPIRY_TICKS.filter((days) => days <= (lastExpiry?.daysToExpiry ?? 0));
    const slope = lastExpiry ? lastExpiry.atmIvPct - monthExpiry.atmIvPct : null;
    const dailyMove = implied === null ? null : implied / Math.sqrt(DAYS_PER_YEAR);

    return (
        <ChartScreen
            title={TITLE}
            summary={SUMMARY}
            controls={
                <SegmentedControl
                    label="Underlying"
                    value={surface.currency}
                    options={OPTION_CURRENCIES}
                    onValueChange={setCurrency}
                />
            }
            readings={
                <>
                    <ChartReading
                        label="Implied volatility"
                        value={formatPct(implied)}
                        detail={`About ${formatPct(dailyMove)} a day`}
                    />
                    <ChartReading
                        label="Realised volatility"
                        value={formatPct(realized)}
                        detail="Last 30 days, annualised"
                    />
                    <ChartReading
                        label="Implied minus realised"
                        value={`${formatSigned(
                            implied !== null && realized !== null ? implied - realized : null,
                            1,
                        )} pts`}
                        detail="What option sellers are paid"
                    />
                    <ChartReading
                        label={`Skew, ${formatDays(monthExpiry.daysToExpiry)}`}
                        value={`${formatSigned(monthExpiry.skew25dPct, 1)} pts`}
                        detail={
                            (monthExpiry.skew25dPct ?? 0) > 0
                                ? 'Puts cost more than calls'
                                : 'Calls cost more than puts'
                        }
                    />
                    <ChartReading
                        label="Term slope"
                        value={`${formatSigned(slope, 1)} pts`}
                        detail={
                            (slope ?? 0) >= 0 ? 'Near term is calmer' : 'Near term is more tense'
                        }
                    />
                </>
            }
            notes={
                <>
                    <ChartNote title="How to read it">
                        <p>
                            Each cell is the volatility an option’s price implies. Bright cells are
                            expensive. Rows are strikes by distance from spot, columns are expiries.
                        </p>
                        <p>
                            Brighter rows below spot mean the market pays up for protection against
                            a fall.
                        </p>
                    </ChartNote>
                    <ChartNote title="Method">
                        <p>
                            Mark volatilities come from every listed Deribit option,
                            out-of-the-money side only, interpolated between listed strikes and left
                            blank outside them. Skew compares puts and calls with a delta of 25,
                            roughly those given a one in four chance of paying out.
                        </p>
                    </ChartNote>
                    <ChartNote title="Limits">
                        <p>
                            Far strikes and distant expiries trade rarely, so their marks are the
                            exchange’s estimate rather than recent trades. The surface is the latest
                            snapshot, not history.
                        </p>
                    </ChartNote>
                </>
            }
        >
            <div className="grid min-h-0 gap-px bg-aln-line xl:grid-cols-[3fr_2fr] xl:grid-rows-3">
                <PlotRegion
                    title="Implied volatility"
                    detail={`Spot ${formatPrice(surface.spotUsd)}`}
                    aside={
                        <RampKey
                            gradient={RAMP_GRADIENT}
                            lowLabel={formatPct(lowestIv, 0)}
                            highLabel={formatPct(highestIv, 0)}
                        />
                    }
                    className="h-120 xl:row-span-3 xl:h-auto"
                >
                    <MatrixPlot
                        label={`${surface.currency} implied volatility by strike distance and expiry`}
                        rows={rowOrder.map((row) => {
                            const distancePct = surface.moneynessPct[row] ?? 0;

                            return {
                                key: String(row),
                                label: `${formatSigned(distancePct, distancePct % 1 === 0 ? 0 : 1)}%`,
                                isTick: distancePct % MONEYNESS_TICK_PCT === 0,
                            };
                        })}
                        columns={surface.expiries.map((expiry) => ({
                            key: expiry.expiry,
                            label: formatExpiry(expiry.expiry),
                        }))}
                        values={rowOrder.map((row) => surface.ivPct[row] ?? [])}
                        getColor={(value) =>
                            rampColor(0.12 + (0.88 * (value - lowestIv)) / (highestIv - lowestIv))
                        }
                        formatValue={(value) => formatPct(value)}
                        markers={[{ row: atTheMoneyRow, label: 'Spot' }]}
                    />
                </PlotRegion>
                <PlotRegion
                    title="Term structure"
                    detail="At-the-money volatility by expiry"
                    className="h-64 xl:h-auto"
                >
                    <LinePlot
                        label="At-the-money implied volatility by days to expiry"
                        series={[
                            {
                                key: 'term',
                                label: 'At the money',
                                color: 'series1',
                                hasMarkers: true,
                                points: surface.expiries.map((expiry) => ({
                                    x: expiry.daysToExpiry,
                                    y: expiry.atmIvPct,
                                })),
                            },
                        ]}
                        xAxis={{ scale: 'sqrt', format: formatDays, ticks: expiryTicks }}
                        yAxis={{ scale: 'linear', format: (value) => formatPct(value, 0) }}
                        formatPosition={formatDays}
                    />
                </PlotRegion>
                <PlotRegion
                    title="Skew"
                    detail="25-delta puts minus calls"
                    className="h-64 xl:h-auto"
                >
                    <LinePlot
                        label="25-delta skew by days to expiry"
                        series={[
                            {
                                key: 'skew',
                                label: 'Skew, points',
                                color: 'series2',
                                hasMarkers: true,
                                points: surface.expiries.flatMap((expiry) =>
                                    expiry.skew25dPct === null
                                        ? []
                                        : [{ x: expiry.daysToExpiry, y: expiry.skew25dPct }],
                                ),
                            },
                        ]}
                        xAxis={{ scale: 'sqrt', format: formatDays, ticks: expiryTicks }}
                        yAxis={{ scale: 'linear', format: (value) => formatSigned(value, 1) }}
                        formatPosition={formatDays}
                    />
                </PlotRegion>
                <PlotRegion
                    title="Implied against realised"
                    detail="30 day volatility, one year"
                    className="h-64 xl:h-auto"
                >
                    <TimeSeriesChart
                        label="Implied volatility index against realised volatility over one year"
                        panes={panes}
                        window={null}
                    />
                </PlotRegion>
            </div>
        </ChartScreen>
    );
}
