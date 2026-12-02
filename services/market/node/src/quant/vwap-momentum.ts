import type { DailySeries } from './series.ts';
import { getRollingDeviations, roundToSignificant, getAt } from './series.ts';

const VWAP_DAYS = 155;
const DEVIATION_DAYS = 365;
const MINIMUM_DEVIATION_DAYS = 90;

export type MomentumZone =
    'extreme_oversold' | 'oversold' | 'neutral' | 'overbought' | 'extreme_overbought';

export interface VwapDay {
    date: string;
    priceUsd: number;
    vwapUsd: number;
    zScore: number;
}

/** Buckets a z-score at one and two standard deviations. */
export const labelMomentumZone = (zScore: number): MomentumZone => {
    if (Math.abs(zScore) < 1) {
        return 'neutral';
    }

    if (zScore > 0) {
        return zScore >= 2 ? 'extreme_overbought' : 'overbought';
    }

    return zScore <= -2 ? 'extreme_oversold' : 'oversold';
};

const getRollingVwap = ({ volumesUsd, volumesBase }: DailySeries): number[] => {
    let notional = 0;
    let quantity = 0;

    return volumesUsd.map((volumeUsd, index) => {
        notional += volumeUsd;
        quantity += getAt(volumesBase, index);

        if (index >= VWAP_DAYS) {
            notional -= getAt(volumesUsd, index - VWAP_DAYS);
            quantity -= getAt(volumesBase, index - VWAP_DAYS);
        }

        return index < VWAP_DAYS - 1 ? Number.NaN : notional / quantity;
    });
};

/**
 * Log distance of price from its 155-day volume-weighted average, in units of that distance's own
 * trailing one-year deviation. Scores never change once their day has closed.
 */
export const computeVwapMomentum = (series: DailySeries): VwapDay[] => {
    const averages = getRollingVwap(series);
    const distances = averages.map((average, index) =>
        Math.log(getAt(series.closes, index) / average),
    );
    const deviations = getRollingDeviations(distances, DEVIATION_DAYS, MINIMUM_DEVIATION_DAYS);

    return series.dates.flatMap((date, index) => {
        const zScore = getAt(distances, index) / getAt(deviations, index);

        return Number.isFinite(zScore)
            ? [
                  {
                      date,
                      priceUsd: getAt(series.closes, index),
                      vwapUsd: roundToSignificant(getAt(averages, index)),
                      zScore: roundToSignificant(zScore),
                  },
              ]
            : [];
    });
};
