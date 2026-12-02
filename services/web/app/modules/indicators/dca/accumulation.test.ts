import { describe, expect, it } from 'vitest';
import {
    getContributionMultiple,
    getPurchaseDays,
    simulateAccumulation,
} from '~/modules/indicators/dca/accumulation';

const history = [100, 50, 100, 200].map((priceUsd, position) => ({
    date: `2026-01-0${position + 1}`,
    priceUsd,
    zScore: 0,
}));

describe('getContributionMultiple', () => {
    it('doubles when undervalued, halves when overvalued and stays within its limits', () => {
        expect(getContributionMultiple(0)).toBe(1);
        expect(getContributionMultiple(-1.5)).toBe(2);
        expect(getContributionMultiple(1.5)).toBe(0.5);
        expect(getContributionMultiple(-4)).toBe(3);
        expect(getContributionMultiple(4)).toBe(0.25);
    });
});

describe('getPurchaseDays', () => {
    it('buys on every nth day of the trailing span', () => {
        const days = getPurchaseDays(history, { everyDays: 2, years: 1 });

        expect(days.map((day) => day.priceUsd)).toEqual([100, 100]);
    });
});

describe('simulateAccumulation', () => {
    const plan = { baseUsd: 100, everyDays: 1, years: 1 };

    it('values fixed purchases at the last price', () => {
        const result = simulateAccumulation(history, plan, () => 1);

        expect(result.investedUsd).toBe(400);
        expect(result.coins).toBe(4.5);
        expect(result.valueUsd).toBe(900);
        expect(result.returnPct).toBe(125);
        expect(result.averageCostUsd).toBeCloseTo(88.89);
    });

    it('lowers the average cost when more is spent on cheaper days', () => {
        const fixed = simulateAccumulation(history, plan, () => 1);
        const weighted = simulateAccumulation(history, plan, (day) => (day.priceUsd < 100 ? 2 : 1));

        expect(weighted.averageCostUsd).toBeLessThan(fixed.averageCostUsd);
    });

    it('reports zeroes when nothing is invested', () => {
        expect(simulateAccumulation(history, { ...plan, baseUsd: 0 }, () => 1)).toEqual({
            investedUsd: 0,
            coins: 0,
            averageCostUsd: 0,
            valueUsd: 0,
            returnPct: 0,
        });
    });
});
