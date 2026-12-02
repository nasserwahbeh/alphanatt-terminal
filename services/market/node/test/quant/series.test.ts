import { describe, expect, it } from 'vitest';
import {
    getCorrelation,
    getExponentialMeans,
    fitLine,
    getQuantile,
    getRollingDeviations,
    getRollingMeans,
    getTrueRanges,
} from '~/quant/series.ts';

describe('rolling statistics', () => {
    it('averages only full windows unless a minimum is given', () => {
        expect(getRollingMeans([1, 2, 3, 4], 3)).toEqual([Number.NaN, Number.NaN, 2, 3]);
        expect(getRollingMeans([1, 2, 3, 4], 3, 1)).toEqual([1, 1.5, 2, 3]);
    });

    it('uses the sample deviation', () => {
        expect(getRollingDeviations([2, 4, 6], 3)[2]).toBe(2);
    });
});

describe('getExponentialMeans', () => {
    it('seeds with the first finite value', () => {
        expect(getExponentialMeans([Number.NaN, 10, 20], 3)).toEqual([Number.NaN, 10, 15]);
    });
});

describe('getQuantile', () => {
    it('interpolates between neighbours', () => {
        expect(getQuantile([0, 10, 20, 30], 0.5)).toBe(15);
    });
});

describe('fitLine', () => {
    it('recovers an exact line', () => {
        const fit = fitLine([1, 2, 3], [5, 7, 9]);

        expect(fit.slope).toBeCloseTo(2);
        expect(fit.intercept).toBeCloseTo(3);
        expect(fit.rSquared).toBeCloseTo(1);
    });
});

describe('getCorrelation', () => {
    it('is zero when one side is constant', () => {
        expect(getCorrelation([1, 2, 3], [4, 4, 4])).toBe(0);
    });
});

describe('getTrueRanges', () => {
    it('includes the gap from the previous close', () => {
        const series = {
            dates: ['2024-01-01', '2024-01-02'],
            highs: [12, 22],
            lows: [10, 20],
            closes: [11, 21],
            volumesBase: [1, 1],
            volumesUsd: [11, 21],
        };

        expect(getTrueRanges(series)).toEqual([2, 11]);
    });
});
