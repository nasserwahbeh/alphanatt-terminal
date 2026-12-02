import type { DailySeries } from './series.ts';
import {
    getExponentialMeans,
    getLogReturns,
    getMean,
    getRollingDeviations,
    getRollingMeans,
    roundToSignificant,
    getTrueRanges,
    getAt,
} from './series.ts';

const DAYS_PER_YEAR = 365;
const RETURN_DAYS = 21;
const NORMALISATION_DAYS = 150;
const SMOOTHING_SPAN = 21;
const SIGNAL_THRESHOLD = 0.5;
const RANGE_CENTER_SPAN = 10;
const RANGE_ATR_DAYS = 14;
const RANGE_ATR_MULTIPLE = 1.9;
const FORWARD_DAYS = 21;
const SIGNALS = ['bullish', 'neutral', 'bearish'] as const;

export type MomentumSignal = (typeof SIGNALS)[number];

export interface MomentumDay {
    date: string;
    priceUsd: number;
    score: number;
    signal: MomentumSignal;
    rangeLowUsd: number;
    rangeHighUsd: number;
}

export interface SignalOutcome {
    signal: MomentumSignal;
    dayCount: number;
    meanForwardReturn21dPct: number;
    meanForwardDrawdown21dPct: number;
}

export interface MomentumResult {
    history: MomentumDay[];
    outcomes: SignalOutcome[];
    signalSince: string;
}

const labelScore = (score: number): MomentumSignal => {
    if (score > SIGNAL_THRESHOLD) {
        return 'bullish';
    }

    return score < -SIGNAL_THRESHOLD ? 'bearish' : 'neutral';
};

const getMeanOrZero = (values: readonly number[]): number =>
    values.length === 0 ? 0 : getMean(values);

const summariseOutcomes = (history: readonly MomentumDay[]): SignalOutcome[] => {
    const forwardDays = history.slice(0, -FORWARD_DAYS).map((day, index) => {
        const future = history
            .slice(index + 1, index + 1 + FORWARD_DAYS)
            .map(({ priceUsd }) => priceUsd);

        return {
            signal: day.signal,
            returnPct: (getAt(future, future.length - 1) / day.priceUsd - 1) * 100,
            drawdownPct: Math.min(0, (Math.min(...future) / day.priceUsd - 1) * 100),
        };
    });

    return SIGNALS.map((signal) => {
        const matching = forwardDays.filter((day) => day.signal === signal);

        return {
            signal,
            dayCount: history.filter((day) => day.signal === signal).length,
            meanForwardReturn21dPct: getMeanOrZero(matching.map(({ returnPct }) => returnPct)),
            meanForwardDrawdown21dPct: getMeanOrZero(
                matching.map(({ drawdownPct }) => drawdownPct),
            ),
        };
    });
};

/**
 * Annualised momentum over annualised volatility, standardised against its trailing 150 days and
 * smoothed. Returns `undefined` until the series is long enough for a first score.
 */
export const computeVolatilityAdjustedMomentum = (
    series: DailySeries,
): MomentumResult | undefined => {
    const returns = [Number.NaN, ...getLogReturns(series.closes)];
    const deviations = getRollingDeviations(returns, RETURN_DAYS);
    const ratios = getRollingMeans(returns, RETURN_DAYS).map(
        (momentum, index) =>
            (momentum * DAYS_PER_YEAR) / (getAt(deviations, index) * Math.sqrt(DAYS_PER_YEAR)),
    );
    const ratioMeans = getRollingMeans(ratios, NORMALISATION_DAYS);
    const ratioDeviations = getRollingDeviations(ratios, NORMALISATION_DAYS);
    const scores = getExponentialMeans(
        ratios.map(
            (ratio, index) => (ratio - getAt(ratioMeans, index)) / getAt(ratioDeviations, index),
        ),
        SMOOTHING_SPAN,
    );
    const centers = getExponentialMeans(series.closes, RANGE_CENTER_SPAN);
    const ranges = getRollingMeans(getTrueRanges(series), RANGE_ATR_DAYS);
    const history = series.dates.flatMap((date, index) => {
        const score = getAt(scores, index);

        if (!Number.isFinite(score)) {
            return [];
        }

        const halfWidth = RANGE_ATR_MULTIPLE * getAt(ranges, index);

        return [
            {
                date,
                priceUsd: getAt(series.closes, index),
                score: roundToSignificant(score),
                signal: labelScore(score),
                rangeLowUsd: roundToSignificant(Math.max(0, getAt(centers, index) - halfWidth)),
                rangeHighUsd: roundToSignificant(getAt(centers, index) + halfWidth),
            },
        ];
    });
    const latest = history.at(-1);

    if (!latest) {
        return undefined;
    }

    const lastOtherIndex = history.findLastIndex((day) => day.signal !== latest.signal);

    return {
        history,
        outcomes: summariseOutcomes(history),
        signalSince: history[lastOtherIndex + 1]?.date ?? latest.date,
    };
};
