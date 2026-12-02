import { getAt, getMean, getQuantile } from './series.ts';

const MONTH_INDICES = Array.from({ length: 12 }, (_, month) => month);
const WEEKDAY_INDICES = Array.from({ length: 7 }, (_, weekday) => weekday);

export interface SeasonalityResult {
    years: { year: number; months: (number | null)[]; totalPct: number }[];
    months: {
        meanPct: number;
        medianPct: number;
        positiveSharePct: number;
        sampleCount: number;
    }[];
    weekdays: { meanPct: number; positiveSharePct: number }[];
}

interface DailyReturn {
    /** `YYYY-MM` */
    calendarMonth: string;
    year: number;
    month: number;
    weekday: number;
    growth: number;
}

const compoundPct = (growths: readonly number[]): number =>
    (growths.reduce((total, growth) => total * growth, 1) - 1) * 100;

const getPositiveSharePct = (values: readonly number[]): number =>
    values.length === 0 ? 0 : (values.filter((value) => value > 0).length / values.length) * 100;

const listDailyReturns = (dates: readonly string[], closes: readonly number[]): DailyReturn[] =>
    dates.slice(1).map((date, index) => {
        const day = new Date(date);

        return {
            calendarMonth: date.slice(0, 7),
            year: day.getUTCFullYear(),
            month: day.getUTCMonth(),
            weekday: (day.getUTCDay() + 6) % 7,
            growth: getAt(closes, index + 1) / getAt(closes, index),
        };
    });

/**
 * Compounds daily returns into calendar months and summarises them by month and weekday. The last
 * day of the series is still trading, so it, its month and a month the series starts inside show
 * in `years` but stay out of the averages.
 */
export const computeSeasonality = (
    dates: readonly string[],
    closes: readonly number[],
): SeasonalityResult => {
    const returns = listDailyReturns(dates, closes);
    const partialMonths = new Set([dates[0]?.slice(0, 7), dates.at(-1)?.slice(0, 7)]);
    const completeMonths = [
        ...Map.groupBy(
            returns.filter(({ calendarMonth }) => !partialMonths.has(calendarMonth)),
            ({ calendarMonth }) => calendarMonth,
        ).values(),
    ];
    const closedReturns = returns.slice(0, -1);
    const years = [...Map.groupBy(returns, ({ year }) => year)].map(([year, yearReturns]) => {
        const returnsByMonth = Map.groupBy(yearReturns, ({ month }) => month);

        return {
            year,
            months: MONTH_INDICES.map((month) => {
                const monthReturns = returnsByMonth.get(month);

                return monthReturns ? compoundPct(monthReturns.map(({ growth }) => growth)) : null;
            }),
            totalPct: compoundPct(yearReturns.map(({ growth }) => growth)),
        };
    });

    return {
        years,
        months: MONTH_INDICES.map((month) => {
            const samples = completeMonths
                .filter(([first]) => first?.month === month)
                .map((monthReturns) => compoundPct(monthReturns.map(({ growth }) => growth)));

            return {
                meanPct: samples.length === 0 ? 0 : getMean(samples),
                medianPct:
                    samples.length === 0
                        ? 0
                        : getQuantile(
                              samples.toSorted((left, right) => left - right),
                              0.5,
                          ),
                positiveSharePct: getPositiveSharePct(samples),
                sampleCount: samples.length,
            };
        }),
        weekdays: WEEKDAY_INDICES.map((weekday) => {
            const samples = closedReturns
                .filter((day) => day.weekday === weekday)
                .map(({ growth }) => (growth - 1) * 100);

            return {
                meanPct: samples.length === 0 ? 0 : getMean(samples),
                positiveSharePct: getPositiveSharePct(samples),
            };
        }),
    };
};
