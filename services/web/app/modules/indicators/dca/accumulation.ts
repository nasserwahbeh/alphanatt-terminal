import type { DcaValuation } from '@alphanatt/market-sdk';

const DAYS_PER_YEAR = 365;
const NEUTRAL_BAND = 1.5;
const LOWEST_MULTIPLE = 0.25;
const HIGHEST_MULTIPLE = 3;

type ValuedDay = DcaValuation['history'][number];

export interface AccumulationPlan {
    baseUsd: number;
    everyDays: number;
    years: number;
}

export interface AccumulationResult {
    investedUsd: number;
    coins: number;
    averageCostUsd: number;
    valueUsd: number;
    returnPct: number;
}

/**
 * Contribution as a multiple of the base amount: doubles at −1.5 deviations, halves at +1.5.
 * Mirrors the market service so the past is simulated with the rule used today.
 */
export const getContributionMultiple = (zScore: number): number =>
    Math.min(HIGHEST_MULTIPLE, Math.max(LOWEST_MULTIPLE, 2 ** (-zScore / NEUTRAL_BAND)));

/** Days on which a plan buys, oldest first. */
export const getPurchaseDays = (
    history: readonly ValuedDay[],
    { everyDays, years }: Pick<AccumulationPlan, 'everyDays' | 'years'>,
): ValuedDay[] =>
    history
        .slice(-Math.round(years * DAYS_PER_YEAR))
        .filter((_day, position) => position % everyDays === 0);

/** Outcome of buying on every purchase day, sized by `getMultiple`. */
export const simulateAccumulation = (
    history: readonly ValuedDay[],
    plan: AccumulationPlan,
    getMultiple: (day: ValuedDay) => number,
): AccumulationResult => {
    const lastPriceUsd = history.at(-1)?.priceUsd ?? 0;
    const { investedUsd, coins } = getPurchaseDays(history, plan).reduce(
        (totals, day) => {
            const spentUsd = plan.baseUsd * getMultiple(day);

            return {
                investedUsd: totals.investedUsd + spentUsd,
                coins: totals.coins + spentUsd / day.priceUsd,
            };
        },
        { investedUsd: 0, coins: 0 },
    );
    const valueUsd = coins * lastPriceUsd;

    return {
        investedUsd,
        coins,
        averageCostUsd: coins === 0 ? 0 : investedUsd / coins,
        valueUsd,
        returnPct: investedUsd === 0 ? 0 : (valueUsd / investedUsd - 1) * 100,
    };
};
