import type { OptionQuote } from '~/schema/index.ts';
import { formatDate } from '~/time.ts';
import { getGamma, getYearsToExpiry } from './black-scholes.ts';

const ONE_PERCENT = 0.01;
const LOWEST_STRIKE_RATIO = 0.6;
const HIGHEST_STRIKE_RATIO = 1.6;
const FLIP_SEARCH_LOW = 0.7;
const FLIP_SEARCH_HIGH = 1.3;
const FLIP_SEARCH_STEPS = 120;

export interface GammaStrike {
    strikeUsd: number;
    callGammaUsd: number;
    putGammaUsd: number;
    netGammaUsd: number;
    callOpenInterest: number;
    putOpenInterest: number;
}

export interface GammaExposureResult {
    spotUsd: number;
    netGammaUsd: number;
    gammaFlipUsd: number | null;
    callWallUsd: number | null;
    putWallUsd: number | null;
    strikes: GammaStrike[];
    expiries: { expiry: string; netGammaUsd: number }[];
    matrix: number[][];
}

interface ExposedOption extends OptionQuote {
    expiry: string;
    years: number;
    basis: number;
    gammaUsd: number;
}

type GammaInput = Pick<
    ExposedOption,
    'strikeUsd' | 'markIvPct' | 'openInterest' | 'type' | 'years' | 'basis'
>;

/**
 * Signed dealer gamma for a 1% move with the underlying at `spotUsd`. Spot and forward move by the
 * same share, so scaling by the forward prices the move each expiry's gamma is defined on.
 */
const getDealerGamma = (option: GammaInput, spotUsd: number): number => {
    const forwardUsd = spotUsd * option.basis;
    const gamma = getGamma({
        forwardUsd,
        strikeUsd: option.strikeUsd,
        volatility: option.markIvPct / 100,
        years: option.years,
    });
    const direction = option.type === 'call' ? 1 : -1;

    return direction * gamma * option.openInterest * forwardUsd ** 2 * ONE_PERCENT;
};

const sumGamma = (options: readonly ExposedOption[]): number =>
    options.reduce((total, { gammaUsd }) => total + gammaUsd, 0);

const sumOpenInterest = (options: readonly ExposedOption[]): number =>
    options.reduce((total, { openInterest }) => total + openInterest, 0);

/** Spot level nearest to the current one where total dealer gamma changes sign. */
const findGammaFlip = (options: readonly GammaInput[], spotUsd: number): number | null => {
    const levels = Array.from({ length: FLIP_SEARCH_STEPS + 1 }, (_, step) => {
        const share = step / FLIP_SEARCH_STEPS;
        const levelUsd = spotUsd * (FLIP_SEARCH_LOW + share * (FLIP_SEARCH_HIGH - FLIP_SEARCH_LOW));

        return {
            levelUsd,
            gammaUsd: options.reduce(
                (total, option) => total + getDealerGamma(option, levelUsd),
                0,
            ),
        };
    });
    const crossings = levels.flatMap((level, index) => {
        const next = levels[index + 1];

        if (!next || level.gammaUsd * next.gammaUsd >= 0) {
            return [];
        }

        const share = level.gammaUsd / (level.gammaUsd - next.gammaUsd);

        return [level.levelUsd + share * (next.levelUsd - level.levelUsd)];
    });

    return crossings.reduce<number | null>(
        (nearest, crossing) =>
            nearest === null || Math.abs(crossing - spotUsd) < Math.abs(nearest - spotUsd)
                ? crossing
                : nearest,
        null,
    );
};

/**
 * Dealer gamma by strike and expiry from listed open interest and mark volatility, under the
 * usual assumption that dealers are long the calls and short the puts customers trade.
 */
export const computeGammaExposure = (
    quotes: readonly OptionQuote[],
    now: Date,
): GammaExposureResult => {
    const spotUsd = quotes[0]?.spotUsd ?? Number.NaN;
    const options = quotes
        .filter(({ openInterest, expiresAt }) => openInterest > 0 && expiresAt > now)
        .map((quote) => {
            const years = getYearsToExpiry(quote.expiresAt, now);
            const basis = quote.forwardUsd / quote.spotUsd;

            return {
                ...quote,
                years,
                basis,
                expiry: formatDate(quote.expiresAt),
                gammaUsd: getDealerGamma({ ...quote, years, basis }, spotUsd),
            };
        });
    const optionsByExpiry = Map.groupBy(options, ({ expiry }) => expiry);
    const expiries = [...optionsByExpiry.keys()].sort();
    const visibleOptions = options.filter(
        ({ strikeUsd }) =>
            strikeUsd >= spotUsd * LOWEST_STRIKE_RATIO &&
            strikeUsd <= spotUsd * HIGHEST_STRIKE_RATIO,
    );
    const optionsByStrike = [...Map.groupBy(visibleOptions, ({ strikeUsd }) => strikeUsd)].sort(
        ([left], [right]) => left - right,
    );
    const strikes = optionsByStrike.map(([strikeUsd, strikeOptions]) => {
        const calls = strikeOptions.filter(({ type }) => type === 'call');
        const puts = strikeOptions.filter(({ type }) => type === 'put');

        return {
            strikeUsd,
            callGammaUsd: sumGamma(calls),
            putGammaUsd: sumGamma(puts),
            netGammaUsd: sumGamma(strikeOptions),
            callOpenInterest: sumOpenInterest(calls),
            putOpenInterest: sumOpenInterest(puts),
        };
    });
    const callWall = strikes.toSorted((left, right) => right.callGammaUsd - left.callGammaUsd)[0];
    const putWall = strikes.toSorted((left, right) => left.putGammaUsd - right.putGammaUsd)[0];

    return {
        spotUsd,
        netGammaUsd: sumGamma(options),
        gammaFlipUsd: findGammaFlip(options, spotUsd),
        callWallUsd: callWall?.strikeUsd ?? null,
        putWallUsd: putWall?.strikeUsd ?? null,
        strikes,
        expiries: expiries.map((expiry) => ({
            expiry,
            netGammaUsd: sumGamma(optionsByExpiry.get(expiry) ?? []),
        })),
        matrix: optionsByStrike.map(([, strikeOptions]) => {
            const strikeOptionsByExpiry = Map.groupBy(strikeOptions, ({ expiry }) => expiry);

            return expiries.map((expiry) => sumGamma(strikeOptionsByExpiry.get(expiry) ?? []));
        }),
    };
};
