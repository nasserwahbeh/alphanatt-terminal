import { formatDate, MS_PER_DAY } from '~/time.ts';
import { getAt, fitLine, getQuantile } from './series.ts';

const SUPPORT_QUANTILE = 0.1;
const RESISTANCE_QUANTILE = 0.9;
const PROJECTION_STEP_DAYS = 30;
const PROJECTION_STEPS = 48;

/** Day zero of the regression, the eve of the first exchange-quoted bitcoin price. */
export const GENESIS_DATE = '2010-07-17';

export interface PowerLawResult {
    exponent: number;
    intercept: number;
    rSquared: number;
    trendUsd: number;
    supportMultiplier: number;
    resistanceMultiplier: number;
    history: { date: string; priceUsd: number; percentile: number }[];
    projection: { date: string; trendUsd: number }[];
}

const getDaysSinceGenesis = (date: string): number =>
    (Date.parse(date) - Date.parse(GENESIS_DATE)) / MS_PER_DAY;

const countBelow = (ascending: readonly number[], value: number): number => {
    let low = 0;
    let high = ascending.length;

    while (low < high) {
        const middle = (low + high) >>> 1;

        if (getAt(ascending, middle) < value) {
            low = middle + 1;
        } else {
            high = middle;
        }
    }

    return low;
};

/** Regresses log price on log age and ranks each day's residual within the whole history. */
export const computePowerLaw = (
    prices: readonly { date: string; priceUsd: number }[],
): PowerLawResult => {
    const logDays = prices.map(({ date }) => Math.log10(getDaysSinceGenesis(date)));
    const logPrices = prices.map(({ priceUsd }) => Math.log10(priceUsd));
    const { slope, intercept, rSquared } = fitLine(logDays, logPrices);
    const residuals = logPrices.map(
        (value, index) => value - intercept - slope * getAt(logDays, index),
    );
    const ascending = residuals.toSorted((left, right) => left - right);
    const getTrend = (days: number): number => 10 ** (intercept + slope * Math.log10(days));
    const lastDate = prices.at(-1)?.date ?? GENESIS_DATE;

    return {
        exponent: slope,
        intercept,
        rSquared,
        trendUsd: getTrend(getDaysSinceGenesis(lastDate)),
        supportMultiplier: 10 ** getQuantile(ascending, SUPPORT_QUANTILE),
        resistanceMultiplier: 10 ** getQuantile(ascending, RESISTANCE_QUANTILE),
        history: prices.map(({ date, priceUsd }, index) => ({
            date,
            priceUsd,
            percentile:
                ((countBelow(ascending, getAt(residuals, index)) + 1) / ascending.length) * 100,
        })),
        projection: Array.from({ length: PROJECTION_STEPS + 1 }, (_, step) => {
            const time = Date.parse(lastDate) + step * PROJECTION_STEP_DAYS * MS_PER_DAY;
            const date = formatDate(time);

            return { date, trendUsd: getTrend(getDaysSinceGenesis(date)) };
        }),
    };
};
