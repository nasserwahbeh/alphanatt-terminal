const LOCALE = 'en-US';

const compactUsd = new Intl.NumberFormat(LOCALE, {
    style: 'currency',
    currency: 'USD',
    notation: 'compact',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
});

const axisUsd = new Intl.NumberFormat(LOCALE, {
    style: 'currency',
    currency: 'USD',
    notation: 'compact',
    maximumSignificantDigits: 3,
});

const ordinalRules = new Intl.PluralRules(LOCALE, { type: 'ordinal' });

const signedPercent = new Intl.NumberFormat(LOCALE, {
    signDisplay: 'exceptZero',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
});

const calendarDate = new Intl.DateTimeFormat(LOCALE, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    timeZone: 'UTC',
});

const MISSING = '–';

/** Price axes spanning more than this factor label magnitudes instead of exact prices. */
const WIDE_AXIS_FACTOR = 1000;
const MAX_PRICE_DECIMALS = 10;

const ORDINAL_SUFFIXES: Partial<Record<Intl.LDMLPluralRule, string>> = {
    one: 'st',
    two: 'nd',
    few: 'rd',
};

/** Swaps the hyphen that number formatting emits for a minus sign, which matches the plus. */
const setMinusSign = (text: string): string => text.replace('-', '−');

/** Decimal places that keep roughly four significant digits for a price. */
export const getPriceDecimals = (price: number): number => {
    const magnitude = Math.abs(price);

    if (magnitude >= 1000 || magnitude === 0) {
        return magnitude >= 10_000 ? 0 : 1;
    }

    if (magnitude >= 1) {
        return magnitude >= 10 ? 2 : 3;
    }

    return Math.min(MAX_PRICE_DECIMALS, 3 - Math.floor(Math.log10(magnitude)));
};

export const formatPrice = (price: number | null): string => {
    if (price === null) {
        return MISSING;
    }

    const decimals = getPriceDecimals(price);

    return `$${price.toLocaleString(LOCALE, { minimumFractionDigits: decimals, maximumFractionDigits: decimals })}`;
};

export const formatCompactUsd = (amount: number | null): string =>
    amount === null ? MISSING : setMinusSign(compactUsd.format(amount));

/** Short dollar amount for an axis, such as `$2B`. */
export const formatAxisUsd = (amount: number): string => setMinusSign(axisUsd.format(amount));

/** Labels one price axis, with the fewest decimals that tell every tick apart. */
export const formatPriceTicks = (prices: readonly number[]): string[] => {
    const lowest = Math.min(...prices);

    if (lowest > 0 && Math.max(...prices) / lowest > WIDE_AXIS_FACTOR) {
        return prices.map(formatAxisUsd);
    }

    const decimals = Math.max(
        0,
        ...prices.map(
            (price) =>
                price.toFixed(MAX_PRICE_DECIMALS).replace(/0+$/, '').split('.')[1]?.length ?? 0,
        ),
    );

    return prices.map(
        (price) =>
            `$${price.toLocaleString(LOCALE, { minimumFractionDigits: decimals, maximumFractionDigits: decimals })}`,
    );
};

export const formatSignedPct = (percentage: number | null): string =>
    percentage === null ? MISSING : `${setMinusSign(signedPercent.format(percentage))}%`;

export const formatPct = (percentage: number | null, decimals = 1): string =>
    percentage === null ? MISSING : `${setMinusSign(percentage.toFixed(decimals))}%`;

export const formatSigned = (value: number | null, decimals = 2): string => {
    if (value === null) {
        return MISSING;
    }

    const magnitude = Math.abs(value).toFixed(decimals);

    if (Number(magnitude) === 0) {
        return magnitude;
    }

    return value > 0 ? `+${magnitude}` : `−${magnitude}`;
};

/** Rank with its suffix, such as `42nd`. */
export const formatOrdinal = (rank: number): string =>
    `${rank}${ORDINAL_SUFFIXES[ordinalRules.select(rank)] ?? 'th'}`;

/** Formats a `YYYY-MM-DD` day or ISO instant as a UTC calendar date. */
export const formatDate = (date: string): string => calendarDate.format(new Date(date));
