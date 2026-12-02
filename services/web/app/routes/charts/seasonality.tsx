import type { Seasonality } from '@alphanatt/market-sdk';
import { cn } from '~/cn';
import { formatPct, formatSigned, formatSignedPct } from '~/format';
import { AssetPicker } from '~/modules/charts/asset-picker';
import { revalidateOn } from '~/modules/charts/chart-range';
import { ChartNote, ChartReading, ChartScreen } from '~/modules/charts/chart-screen';
import { DivergingBar } from '~/modules/charts/diverging-bar';
import { divergingColor } from '~/modules/charts/ramps';
import { readSymbolParam } from '~/modules/charts/chart-params.server';
import { useSearchParamSetter } from '~/modules/charts/use-search-param';
import { describePage } from '~/page-meta';
import { market, readMarket } from '~/server/market';
import type { Route } from './+types/seasonality';

export { RouteError as ErrorBoundary } from '~/components/route-error';

const TITLE = 'Seasonality';
const SUMMARY = 'Returns by month and weekday across every year of history.';
const MONTH_EXTENT_PCT = 40;
const YEAR_EXTENT_PCT = 200;

const MONTH_NAMES = [
    'January',
    'February',
    'March',
    'April',
    'May',
    'June',
    'July',
    'August',
    'September',
    'October',
    'November',
    'December',
];
const WEEKDAY_NAMES = [
    'Monday',
    'Tuesday',
    'Wednesday',
    'Thursday',
    'Friday',
    'Saturday',
    'Sunday',
];

export const meta: Route.MetaFunction = ({ loaderData }) =>
    describePage({ title: `${loaderData?.symbol ?? 'Crypto'} seasonality`, description: SUMMARY });

export const loader = ({ request }: Route.LoaderArgs) =>
    readMarket(
        market.GET('/v1/seasonality', {
            params: { query: { symbol: readSymbolParam(request) } },
        }),
    );

export const shouldRevalidate = revalidateOn('symbol');

interface ReturnCellProps {
    percentage: number | null;
    extent: number;
    isEmphasized?: boolean;
    isForming?: boolean;
}

const ReturnCell = ({
    percentage,
    extent,
    isEmphasized = false,
    isForming = false,
}: ReturnCellProps) => (
    <td
        className={cn(
            'h-9 min-w-14 px-1 text-center',
            isEmphasized && 'font-semibold',
            isForming && 'outline-2 -outline-offset-2 outline-aln-text',
        )}
        style={
            percentage === null
                ? undefined
                : { backgroundColor: divergingColor(percentage, extent) }
        }
    >
        {percentage === null ? '' : formatSigned(percentage, 1)}
    </td>
);

interface SummaryRowProps {
    label: string;
    cells: readonly string[];
    currentMonth: number;
}

const SummaryRow = ({ label, cells, currentMonth }: SummaryRowProps) => (
    <tr>
        <th
            scope="row"
            className="sticky start-0 bg-aln-canvas px-4 text-start font-normal whitespace-nowrap text-aln-text-secondary"
        >
            {label}
        </th>
        {cells.map((cell, month) => (
            <td
                key={MONTH_NAMES[month]}
                className={cn(
                    'h-8 text-center text-aln-text-secondary',
                    month === currentMonth && 'font-semibold text-aln-text',
                )}
            >
                {cell}
            </td>
        ))}
        <td />
    </tr>
);

const getDirection = (percentage: number | null) => {
    if (percentage === null || percentage === 0) {
        return undefined;
    }

    return percentage < 0 ? 'down' : 'up';
};

const getRankedMonths = (months: Seasonality['months']) =>
    months
        .map((month, position) => ({ ...month, name: MONTH_NAMES[position] ?? '' }))
        .toSorted((left, right) => right.medianPct - left.medianPct);

export default function SeasonalityRoute({ loaderData: seasonality }: Route.ComponentProps) {
    const setSymbol = useSearchParamSetter('symbol');
    const updatedAt = new Date(seasonality.updatedAt);
    const currentMonth = updatedAt.getUTCMonth();
    const currentYear = updatedAt.getUTCFullYear();
    const currentStats = seasonality.months[currentMonth];
    const forming =
        seasonality.years.find((year) => year.year === currentYear)?.months[currentMonth] ?? null;
    const rankedMonths = getRankedMonths(seasonality.months);
    const best = rankedMonths.at(0);
    const worst = rankedMonths.at(-1);
    const weekdayExtent = Math.max(
        ...seasonality.weekdays.map((weekday) => Math.abs(weekday.meanPct)),
    );

    return (
        <ChartScreen
            title={TITLE}
            summary={SUMMARY}
            controls={<AssetPicker symbol={seasonality.symbol} onSymbolChange={setSymbol} />}
            readings={
                <>
                    <ChartReading
                        label={`This ${MONTH_NAMES[currentMonth] ?? 'month'}`}
                        value={formatSignedPct(forming)}
                        tone={getDirection(forming)}
                        detail="Month to date"
                    />
                    <ChartReading
                        label={`A typical ${MONTH_NAMES[currentMonth] ?? 'month'}`}
                        value={formatSignedPct(currentStats?.medianPct ?? null)}
                        detail={`Positive in ${formatPct(currentStats?.positiveSharePct ?? null, 0)} of ${currentStats?.sampleCount ?? 0} years`}
                    />
                    <ChartReading
                        label="Strongest month"
                        value={best?.name ?? '–'}
                        detail={`Median ${formatSignedPct(best?.medianPct ?? null)}`}
                    />
                    <ChartReading
                        label="Weakest month"
                        value={worst?.name ?? '–'}
                        detail={`Median ${formatSignedPct(worst?.medianPct ?? null)}`}
                    />
                </>
            }
            notes={
                <>
                    <ChartNote title="How to read it">
                        <p>
                            Each cell is one month’s return in percent, green for a gain and red for
                            a loss, stronger colour for a larger move. The outlined cell is still
                            forming.
                        </p>
                        <p>
                            Prefer the median row. One extraordinary year can pull the mean of a
                            month far from what usually happens.
                        </p>
                    </ChartNote>
                    <ChartNote title="Method">
                        <p>
                            Month returns run from the previous month’s last daily close to this
                            one’s, in UTC. Weekday returns are the average daily change. Colour
                            saturates at ±40% for months and ±200% for years.
                        </p>
                    </ChartNote>
                    <ChartNote title="Limits">
                        <p>
                            With one observation per year, most differences between months are
                            within what chance would produce. Treat this as context, not a calendar
                            of trades.
                        </p>
                    </ChartNote>
                </>
            }
        >
            <div className="grid min-h-0 content-start xl:grid-cols-[1fr_--spacing(72)] xl:content-stretch">
                <div
                    role="region"
                    aria-label="Returns by month and year"
                    // Scrolls sideways on narrow screens, which the keyboard can only do with focus.
                    // eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex
                    tabIndex={0}
                    className="min-w-0 overflow-x-auto py-2 pe-4 -outline-offset-2"
                >
                    <table className="size-full border-separate border-spacing-px text-aln-footnote">
                        <caption className="sr-only">
                            {seasonality.symbol} monthly returns in percent by year
                        </caption>
                        <thead className="text-aln-text-muted">
                            <tr>
                                <th
                                    scope="col"
                                    className="sticky start-0 bg-aln-canvas px-4 text-start font-normal"
                                >
                                    Year
                                </th>
                                {MONTH_NAMES.map((name, month) => (
                                    <th
                                        key={name}
                                        scope="col"
                                        abbr={name}
                                        aria-current={month === currentMonth ? 'date' : undefined}
                                        className={cn(
                                            'h-8 font-normal',
                                            month === currentMonth && 'font-semibold text-aln-text',
                                        )}
                                    >
                                        {name.slice(0, 3)}
                                    </th>
                                ))}
                                <th scope="col" className="font-normal">
                                    Total
                                </th>
                            </tr>
                        </thead>
                        <tbody>
                            {seasonality.years
                                .toSorted((left, right) => right.year - left.year)
                                .map((year) => (
                                    <tr key={year.year}>
                                        <th
                                            scope="row"
                                            className="sticky start-0 bg-aln-canvas px-4 text-start font-medium"
                                        >
                                            {year.year}
                                        </th>
                                        {year.months.map((percentage, month) => (
                                            <ReturnCell
                                                key={MONTH_NAMES[month]}
                                                percentage={percentage}
                                                extent={MONTH_EXTENT_PCT}
                                                isForming={
                                                    year.year === currentYear &&
                                                    month === currentMonth
                                                }
                                            />
                                        ))}
                                        <ReturnCell
                                            percentage={year.totalPct}
                                            extent={YEAR_EXTENT_PCT}
                                            isEmphasized
                                        />
                                    </tr>
                                ))}
                        </tbody>
                        <tfoot>
                            <SummaryRow
                                label="Median"
                                currentMonth={currentMonth}
                                cells={seasonality.months.map((month) =>
                                    formatSigned(month.medianPct, 1),
                                )}
                            />
                            <SummaryRow
                                label="Mean"
                                currentMonth={currentMonth}
                                cells={seasonality.months.map((month) =>
                                    formatSigned(month.meanPct, 1),
                                )}
                            />
                            <SummaryRow
                                label="Positive"
                                currentMonth={currentMonth}
                                cells={seasonality.months.map((month) =>
                                    formatPct(month.positiveSharePct, 0),
                                )}
                            />
                        </tfoot>
                    </table>
                </div>
                <aside className="grid content-start gap-4 border-t border-aln-line p-4 xl:border-s xl:border-t-0">
                    <h2 className="font-medium">
                        By weekday{' '}
                        <span className="text-aln-footnote font-normal text-aln-text-muted">
                            Average daily change
                        </span>
                    </h2>
                    <ul className="grid gap-4 sm:grid-cols-2 xl:grid-cols-1">
                        {seasonality.weekdays.map((weekday, position) => (
                            <DivergingBar
                                key={WEEKDAY_NAMES[position]}
                                label={WEEKDAY_NAMES[position] ?? ''}
                                value={weekday.meanPct}
                                extent={weekdayExtent}
                                valueText={formatSignedPct(weekday.meanPct)}
                                detail={`Up ${formatPct(weekday.positiveSharePct, 0)} of the time`}
                            />
                        ))}
                    </ul>
                </aside>
            </div>
        </ChartScreen>
    );
}
