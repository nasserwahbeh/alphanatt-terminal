import type { DailySeries } from './series.ts';
import {
    clamp,
    getRollingDeviations,
    getRollingMeans,
    roundToSignificant,
    getAt,
} from './series.ts';

const Z_SCORE_LIMIT = 4;
const VALUATION_THRESHOLD = 1.5;
const LOWEST_MULTIPLIER = 0.25;
const HIGHEST_MULTIPLIER = 3;
const COMPONENTS = [
    { key: 'sma_200', name: '200-day average', days: 200, minimumDays: 5, weight: 0.4 },
    { key: 'sma_50', name: '50-day average', days: 50, minimumDays: 3, weight: 0.3 },
    { key: 'sma_365', name: 'One-year average', days: 365, minimumDays: 10, weight: 0.3 },
];

export type ValuationLabel = 'undervalued' | 'fair' | 'overvalued';

export interface ValuationResult {
    components: { key: string; name: string; weight: number; zScore: number }[];
    history: { date: string; priceUsd: number; zScore: number }[];
}

export const labelValuation = (zScore: number): ValuationLabel => {
    if (zScore <= -VALUATION_THRESHOLD) {
        return 'undervalued';
    }

    return zScore >= VALUATION_THRESHOLD ? 'overvalued' : 'fair';
};

/**
 * Contribution size as a multiple of the base amount. Doubles at the undervalued threshold,
 * halves at the overvalued one.
 */
export const getContributionMultiplier = (zScore: number): number =>
    clamp(2 ** (-zScore / VALUATION_THRESHOLD), LOWEST_MULTIPLIER, HIGHEST_MULTIPLIER);

/** Weighted z-score of price against three moving averages, clipped to four deviations. */
export const computeDcaValuation = (
    series: Pick<DailySeries, 'dates' | 'closes'>,
): ValuationResult => {
    const { dates, closes } = series;
    const scored = COMPONENTS.map(({ key, name, days, minimumDays, weight }) => {
        const averages = getRollingMeans(closes, days, minimumDays);
        const deviations = getRollingDeviations(closes, days, minimumDays);

        return {
            key,
            name,
            weight,
            zScores: closes.map((close, index) => {
                const zScore = (close - getAt(averages, index)) / getAt(deviations, index);

                return Number.isFinite(zScore) ? zScore : 0;
            }),
        };
    });

    return {
        components: scored.map(({ key, name, weight, zScores }) => ({
            key,
            name,
            weight,
            zScore: getAt(zScores, zScores.length - 1),
        })),
        history: dates.map((date, index) => ({
            date,
            priceUsd: getAt(closes, index),
            zScore: roundToSignificant(
                clamp(
                    scored.reduce(
                        (total, { weight, zScores }) => total + weight * getAt(zScores, index),
                        0,
                    ),
                    -Z_SCORE_LIMIT,
                    Z_SCORE_LIMIT,
                ),
            ),
        })),
    };
};
