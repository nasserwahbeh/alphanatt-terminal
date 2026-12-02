import type { OptionQuote } from '~/schema/index.ts';
import { formatDate } from '~/time.ts';
import { getCallDelta, getYearsToExpiry } from './black-scholes.ts';
import { getLogReturns, getRollingDeviations } from './series.ts';

const DAYS_PER_YEAR = 365;
const REALISED_DAYS = 30;
const SKEW_DELTA = 0.25;
const MONEYNESS_LIMIT_PCT = 50;
const MONEYNESS_STEP_PCT = 2.5;
const MINIMUM_SMILE_POINTS = 5;

/** Strike distance from spot of each surface row. */
export const MONEYNESS_LEVELS_PCT = Array.from(
    { length: (2 * MONEYNESS_LIMIT_PCT) / MONEYNESS_STEP_PCT + 1 },
    (_, row) => row * MONEYNESS_STEP_PCT - MONEYNESS_LIMIT_PCT,
);

export interface VolatilitySurfaceResult {
    spotUsd: number;
    expiries: {
        expiry: string;
        daysToExpiry: number;
        atmIvPct: number;
        skew25dPct: number | null;
        openInterestUsd: number;
    }[];
    moneynessPct: number[];
    ivPct: (number | null)[][];
}

interface CurvePoint {
    x: number;
    y: number;
}

/** Linear interpolation on points ascending in `x`. Null beyond either end. */
export const interpolate = (points: readonly CurvePoint[], x: number): number | null => {
    const upperIndex = points.findIndex((point) => point.x >= x);
    const upper = points[upperIndex];
    const lower = points[upperIndex - 1];

    if (!upper) {
        return null;
    }

    if (upper.x === x) {
        return upper.y;
    }

    return lower ? lower.y + ((x - lower.x) / (upper.x - lower.x)) * (upper.y - lower.y) : null;
};

const isOutOfTheMoney = ({ type, strikeUsd, forwardUsd }: OptionQuote): boolean =>
    type === 'put' ? strikeUsd < forwardUsd : strikeUsd >= forwardUsd;

const summariseExpiry = (expiry: string, quotes: readonly OptionQuote[], now: Date) => {
    const smile = quotes
        .filter(isOutOfTheMoney)
        .toSorted((left, right) => left.strikeUsd - right.strikeUsd);
    const first = quotes[0];

    if (!first || smile.length < MINIMUM_SMILE_POINTS) {
        return undefined;
    }

    const years = getYearsToExpiry(first.expiresAt, now);
    const points = smile.map(({ strikeUsd, markIvPct }) => ({
        x: Math.log(strikeUsd / first.forwardUsd),
        y: markIvPct,
    }));
    const pointsByDelta = smile
        .map(({ strikeUsd, forwardUsd, markIvPct }) => ({
            x: getCallDelta({ forwardUsd, strikeUsd, volatility: markIvPct / 100, years }),
            y: markIvPct,
        }))
        .toSorted((left, right) => left.x - right.x);
    const atmIvPct = interpolate(points, 0);
    const callIvPct = interpolate(pointsByDelta, SKEW_DELTA);
    const putIvPct = interpolate(pointsByDelta, 1 - SKEW_DELTA);

    if (atmIvPct === null) {
        return undefined;
    }

    return {
        expiry,
        daysToExpiry: years * DAYS_PER_YEAR,
        atmIvPct,
        skew25dPct: callIvPct === null || putIvPct === null ? null : putIvPct - callIvPct,
        openInterestUsd: quotes.reduce(
            (total, { openInterest, spotUsd }) => total + openInterest * spotUsd,
            0,
        ),
        ivByMoneyness: MONEYNESS_LEVELS_PCT.map((moneynessPct) =>
            interpolate(
                points,
                Math.log((first.spotUsd * (1 + moneynessPct / 100)) / first.forwardUsd),
            ),
        ),
    };
};

/** Interpolates each expiry's out-of-the-money marks in log-moneyness onto a shared grid. */
export const computeVolatilitySurface = (
    quotes: readonly OptionQuote[],
    now: Date,
): VolatilitySurfaceResult => {
    const live = quotes.filter(({ expiresAt }) => expiresAt > now);
    const expiries = [...Map.groupBy(live, ({ expiresAt }) => formatDate(expiresAt))]
        .sort(([left], [right]) => left.localeCompare(right))
        .flatMap(([expiry, expiryQuotes]) => summariseExpiry(expiry, expiryQuotes, now) ?? []);

    return {
        spotUsd: quotes[0]?.spotUsd ?? Number.NaN,
        expiries: expiries.map(({ ivByMoneyness: _, ...expiry }) => expiry),
        moneynessPct: MONEYNESS_LEVELS_PCT,
        ivPct: MONEYNESS_LEVELS_PCT.map((_, row) =>
            expiries.map(({ ivByMoneyness }) => ivByMoneyness[row] ?? null),
        ),
    };
};

/** Annualised 30-day deviation of daily log returns, in percent, aligned to `dates`. */
export const computeRealisedVolatility = (
    dates: readonly string[],
    closes: readonly number[],
): { date: string; value: number }[] => {
    const deviations = getRollingDeviations([Number.NaN, ...getLogReturns(closes)], REALISED_DAYS);

    return dates.flatMap((date, index) => {
        const deviation = deviations[index];

        return deviation !== undefined && Number.isFinite(deviation)
            ? [{ date, value: deviation * Math.sqrt(DAYS_PER_YEAR) * 100 }]
            : [];
    });
};
