import { describe, expect, it } from 'vitest';
import { BreadthCounter } from '~/quant/breadth.ts';
import {
    computeDcaValuation,
    getContributionMultiplier,
    labelValuation,
} from '~/quant/dca-valuation.ts';
import { computePowerLaw } from '~/quant/power-law.ts';
import {
    computeMarketRegime,
    getEfficiencyRatio,
    getFractalDimension,
    getHalfLife,
    getVarianceRatio,
} from '~/quant/regime.ts';
import { computeSeasonality } from '~/quant/seasonality.ts';
import { computeVolatilityAdjustedMomentum } from '~/quant/volatility-adjusted-momentum.ts';
import { computeVwapMomentum, labelMomentumZone } from '~/quant/vwap-momentum.ts';
import { buildSeries, listDates } from '../fixtures/series.ts';

describe('market regime', () => {
    it('reads a straight climb as perfectly efficient and one-dimensional', () => {
        const climb = Array.from({ length: 30 }, (_, index) => 100 + index);

        expect(getEfficiencyRatio(climb)).toBe(1);
        expect(getFractalDimension(climb)).toBe(1);
    });

    it('reads an alternating series as mean reverting', () => {
        const alternating = Array.from({ length: 101 }, (_, index) => (index % 2 ? 101 : 100));

        expect(getVarianceRatio(alternating)).toBe(0.2);
        expect(getHalfLife(alternating)).toBe(1);
    });

    it('scores each day from past values only', () => {
        const series = buildSeries(400);
        const truncated = computeMarketRegime(buildSeries(300)).history.at(-1);
        const full = computeMarketRegime(series).history;

        expect(full.find(({ date }) => date === truncated?.date)).toEqual(truncated);
        expect(full).toHaveLength(300);
    });
});

describe('volatility-adjusted momentum', () => {
    it('is undefined until the score has warmed up', () => {
        expect(computeVolatilityAdjustedMomentum(buildSeries(100))).toBeUndefined();
    });

    it('labels days by threshold and dates the current signal', () => {
        const momentum = computeVolatilityAdjustedMomentum(buildSeries(600));
        const history = momentum?.history ?? [];
        const since = history.findIndex(({ date }) => date === momentum?.signalSince);
        const current = history.at(-1)?.signal;

        expect(history.slice(since).every(({ signal }) => signal === current)).toBe(true);
        expect(history[since - 1]?.signal).not.toBe(current);
        expect(
            history.every(({ score, signal }) => {
                const expected = score > 0.5 ? 'bullish' : score < -0.5 ? 'bearish' : 'neutral';

                return signal === expected;
            }),
        ).toBe(true);
    });
});

describe('VWAP momentum', () => {
    it('weights price by traded quantity', () => {
        const series = buildSeries(400);
        const last = computeVwapMomentum(series).at(-1);
        const notional = series.volumesUsd.slice(-155).reduce((total, value) => total + value, 0);
        const quantity = series.volumesBase.slice(-155).reduce((total, value) => total + value, 0);

        expect(last?.vwapUsd).toBeCloseTo(notional / quantity, 2);
    });

    it('never revises a closed day', () => {
        const earlier = computeVwapMomentum(buildSeries(400)).at(-1);

        expect(
            computeVwapMomentum(buildSeries(500)).find(({ date }) => date === earlier?.date),
        ).toEqual(earlier);
    });

    it('changes zone at one and two deviations', () => {
        expect([-2.1, -1, 0, 1, 2].map(labelMomentumZone)).toEqual([
            'extreme_oversold',
            'oversold',
            'neutral',
            'overbought',
            'extreme_overbought',
        ]);
    });
});

describe('DCA valuation', () => {
    it('halves and doubles the contribution at the thresholds', () => {
        expect(getContributionMultiplier(-1.5)).toBe(2);
        expect(getContributionMultiplier(0)).toBe(1);
        expect(getContributionMultiplier(1.5)).toBe(0.5);
        expect(getContributionMultiplier(-4)).toBe(3);
    });

    it('scores a crash below every average as undervalued', () => {
        const closes = [...Array.from({ length: 400 }, (_, index) => 100 + (index % 3)), 50];
        const { history } = computeDcaValuation({ dates: listDates(closes.length), closes });
        const latest = history.at(-1);

        expect(latest?.zScore).toBe(-4);
        expect(labelValuation(latest?.zScore ?? 0)).toBe('undervalued');
    });
});

describe('power law', () => {
    it('recovers the exponent of an exact power law', () => {
        const prices = Array.from({ length: 500 }, (_, index) => {
            const days = index + 10;

            return {
                date: new Date(Date.parse('2010-07-17') + days * 86_400_000)
                    .toISOString()
                    .slice(0, 10),
                priceUsd: 0.001 * days ** 2,
            };
        });
        const regression = computePowerLaw(prices);

        expect(regression.exponent).toBeCloseTo(2, 6);
        expect(regression.rSquared).toBeCloseTo(1, 6);
        expect(regression.trendUsd).toBeCloseTo(prices.at(-1)?.priceUsd ?? 0, 3);
        expect(regression.projection).toHaveLength(49);
    });
});

describe('breadth', () => {
    it('counts only assets with enough history', () => {
        const counter = new BreadthCounter();
        const dates = listDates(60);

        for (let asset = 0; asset < 12; asset += 1) {
            const direction = asset < 9 ? 1 : -1;

            counter.addAsset(
                dates,
                dates.map((_, index) => 100 + direction * index),
            );
        }

        counter.addAsset(
            dates.slice(-10),
            Array.from({ length: 10 }, () => 1),
        );

        expect(counter.listDays().at(-1)).toEqual({
            date: dates.at(-1),
            aboveEma50Pct: 75,
            aboveSma200Pct: null,
            aboveEma50Count: 9,
            trackedCount: 12,
        });
    });
});

describe('seasonality', () => {
    it('compounds daily returns into calendar months', () => {
        const { years, months } = computeSeasonality(
            ['2023-12-31', '2024-01-15', '2024-01-31', '2024-02-29', '2025-01-31', '2025-02-01'],
            [100, 110, 121, 60.5, 66.55, 133.1],
        );

        expect(years[0]?.months[0]).toBeCloseTo(21);
        expect(years[0]?.months[1]).toBeCloseTo(-50);
        expect(years[0]?.months[2]).toBeNull();
        expect(years[0]?.totalPct).toBeCloseTo(-39.5);
        expect(months[0]?.sampleCount).toBe(2);
        expect(months[0]?.meanPct).toBeCloseTo(15.5);
        expect(months[0]?.positiveSharePct).toBe(100);
        expect(years[1]?.months[1]).toBeCloseTo(100);
        expect(months[1]?.sampleCount).toBe(1);
    });
});
