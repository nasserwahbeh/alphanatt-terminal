/** Daily bars in columnar form, oldest first. Every column has the length of `dates`. */
export interface DailySeries {
    dates: readonly string[];
    highs: readonly number[];
    lows: readonly number[];
    closes: readonly number[];
    volumesBase: readonly number[];
    volumesUsd: readonly number[];
}

/** Element at `index`, or NaN outside the series, so gaps propagate through arithmetic. */
export const getAt = (values: ArrayLike<number>, index: number): number =>
    values[index] ?? Number.NaN;

export const clamp = (value: number, low: number, high: number): number =>
    Math.min(Math.max(value, low), high);

/** Rounds to seven significant digits, below what any chart can show, to keep payloads small. */
export const roundToSignificant = (value: number): number => Number(value.toPrecision(7));

export const sum = (values: readonly number[]): number =>
    values.reduce((total, value) => total + value, 0);

export const getMean = (values: readonly number[]): number => sum(values) / values.length;

/** Variance with `values.length - lostDegrees` in the denominator. */
export const getVariance = (values: readonly number[], lostDegrees: 0 | 1): number => {
    const center = getMean(values);

    return (
        values.reduce((total, value) => total + (value - center) ** 2, 0) /
        (values.length - lostDegrees)
    );
};

export const getStandardDeviation = (values: readonly number[], lostDegrees: 0 | 1): number =>
    Math.sqrt(getVariance(values, lostDegrees));

/** Linearly interpolated quantile of an ascending list. */
export const getQuantile = (ascending: ArrayLike<number>, share: number): number => {
    const position = (ascending.length - 1) * share;
    const below = Math.floor(position);
    const lower = getAt(ascending, below);
    const upper = getAt(ascending, Math.min(below + 1, ascending.length - 1));

    return lower + (upper - lower) * (position - below);
};

/** First differences, one element shorter than the input. */
export const getDifferences = (values: readonly number[]): number[] =>
    values.slice(1).map((value, index) => value - getAt(values, index));

/** Log returns, one element shorter than the input. */
export const getLogReturns = (values: readonly number[]): number[] =>
    getDifferences(values.map((value) => Math.log(value)));

/** Pearson correlation, or 0 when either side is constant. */
export const getCorrelation = (left: readonly number[], right: readonly number[]): number => {
    const leftMean = getMean(left);
    const rightMean = getMean(right);
    const moments = left.reduce(
        (total, value, index) => {
            const leftDeviation = value - leftMean;
            const rightDeviation = getAt(right, index) - rightMean;

            return {
                covariance: total.covariance + leftDeviation * rightDeviation,
                leftSquares: total.leftSquares + leftDeviation ** 2,
                rightSquares: total.rightSquares + rightDeviation ** 2,
            };
        },
        { covariance: 0, leftSquares: 0, rightSquares: 0 },
    );
    const scale = Math.sqrt(moments.leftSquares * moments.rightSquares);

    return scale === 0 ? 0 : moments.covariance / scale;
};

/** Ordinary least squares fit of `y` on `x`. */
export const fitLine = (x: readonly number[], y: readonly number[]) => {
    const xMean = getMean(x);
    const yMean = getMean(y);
    const moments = x.reduce(
        (total, value, index) => ({
            cross: total.cross + (value - xMean) * (getAt(y, index) - yMean),
            squares: total.squares + (value - xMean) ** 2,
        }),
        { cross: 0, squares: 0 },
    );
    const slope = moments.cross / moments.squares;

    return { slope, intercept: yMean - slope * xMean, rSquared: getCorrelation(x, y) ** 2 };
};

const mapTrailingWindows = (
    values: readonly number[],
    size: number,
    minimumSize: number,
    summarise: (trailing: readonly number[]) => number,
): number[] =>
    values.map((_, index) => {
        const trailing = values
            .slice(Math.max(0, index - size + 1), index + 1)
            .filter((value) => Number.isFinite(value));

        return trailing.length < minimumSize ? Number.NaN : summarise(trailing);
    });

/** Trailing mean, NaN until `minimumSize` observations are available. */
export const getRollingMeans = (
    values: readonly number[],
    size: number,
    minimumSize = size,
): number[] => mapTrailingWindows(values, size, minimumSize, getMean);

/** Trailing sample standard deviation, NaN until `minimumSize` observations are available. */
export const getRollingDeviations = (
    values: readonly number[],
    size: number,
    minimumSize = size,
): number[] =>
    mapTrailingWindows(values, size, minimumSize, (trailing) => getStandardDeviation(trailing, 1));

/** Recursive exponential mean seeded with the first finite value. */
export const getExponentialMeans = (values: readonly number[], span: number): number[] => {
    const weight = 2 / (span + 1);
    let previous = Number.NaN;

    return values.map((value) => {
        previous = Number.isNaN(previous) ? value : weight * value + (1 - weight) * previous;

        return previous;
    });
};

/** Wilder's true range. The first bar has no previous close, so it is high minus low. */
export const getTrueRanges = ({ highs, lows, closes }: DailySeries): number[] =>
    highs.map((high, index) => {
        const low = getAt(lows, index);
        const previousClose = index === 0 ? low : getAt(closes, index - 1);

        return Math.max(high - low, Math.abs(high - previousClose), Math.abs(low - previousClose));
    });
