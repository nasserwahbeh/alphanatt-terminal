import { MS_PER_DAY } from '~/time.ts';

const MS_PER_YEAR = 365 * MS_PER_DAY;
const MINIMUM_YEARS = 1 / (365 * 24);

export interface OptionTerms {
    forwardUsd: number;
    strikeUsd: number;
    volatility: number;
    years: number;
}

/** Years until expiry, floored at one hour so greeks stay finite on expiry day. */
export const getYearsToExpiry = (expiresAt: Date, now: Date): number =>
    Math.max((expiresAt.getTime() - now.getTime()) / MS_PER_YEAR, MINIMUM_YEARS);

const getStandardisedMoneyness = ({
    forwardUsd,
    strikeUsd,
    volatility,
    years,
}: OptionTerms): number =>
    (Math.log(forwardUsd / strikeUsd) + (volatility ** 2 / 2) * years) /
    (volatility * Math.sqrt(years));

const getNormalDensity = (x: number): number => Math.exp((-x * x) / 2) / Math.sqrt(2 * Math.PI);

/** Standard normal distribution, Abramowitz and Stegun 26.2.17, accurate to 7.5e-8. */
export const getNormalProbability = (x: number): number => {
    const scale = 1 / (1 + 0.2316419 * Math.abs(x));
    const tail =
        getNormalDensity(x) *
        scale *
        (0.31938153 +
            scale *
                (-0.356563782 +
                    scale * (1.781477937 + scale * (-1.821255978 + scale * 1.330274429))));

    return x >= 0 ? 1 - tail : tail;
};

/** Undiscounted forward delta of a call. A put's is this minus one. */
export const getCallDelta = (terms: OptionTerms): number =>
    getNormalProbability(getStandardisedMoneyness(terms));

/** Change in forward delta per dollar move of the forward. */
export const getGamma = (terms: OptionTerms): number =>
    getNormalDensity(getStandardisedMoneyness(terms)) /
    (terms.forwardUsd * terms.volatility * Math.sqrt(terms.years));
