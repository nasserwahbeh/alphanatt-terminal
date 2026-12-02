import type { PowerLaw } from '@alphanatt/market-sdk';

const MILLISECONDS_PER_DAY = 86_400_000;

/** The fit explodes toward its origin, so plots begin once the market was half a year old. */
const FIRST_PLOTTED_AGE_DAYS = 180;

export interface TrendDay {
    date: string;
    age: number;
    trendUsd: number;
}

/** Days between the model's origin and a calendar date. */
export const getModelAge = (genesisDate: string, date: string): number =>
    (Date.parse(date) - Date.parse(genesisDate)) / MILLISECONDS_PER_DAY;

/** Calendar date at a model age, `YYYY-MM-DD`. */
export const getModelDate = (genesisDate: string, ageDays: number): string =>
    new Date(Date.parse(genesisDate) + ageDays * MILLISECONDS_PER_DAY).toISOString().slice(0, 10);

/** Fitted price at a model age, `10^intercept * age^exponent`. */
export const getTrendPrice = (
    model: Pick<PowerLaw, 'intercept' | 'exponent'>,
    ageDays: number,
): number => 10 ** (model.intercept + model.exponent * Math.log10(ageDays));

/** Observed days worth plotting. */
export const getPlottedHistory = (model: PowerLaw): PowerLaw['history'] =>
    model.history.filter(
        (day) => getModelAge(model.genesisDate, day.date) >= FIRST_PLOTTED_AGE_DAYS,
    );

/**
 * Trend on every plotted day and on through the projection.
 * The projection keeps the spacing of the history, because time axes space points evenly.
 */
export const buildTrend = (model: PowerLaw): TrendDay[] => {
    const history = getPlottedHistory(model);
    const observedAges = history.map((day) => getModelAge(model.genesisDate, day.date));
    const firstAge = observedAges.at(0) ?? FIRST_PLOTTED_AGE_DAYS;
    const lastAge = observedAges.at(-1) ?? firstAge;
    const stepDays = Math.max(1, Math.round((lastAge - firstAge) / (observedAges.length - 1 || 1)));
    const horizonAge = getModelAge(
        model.genesisDate,
        model.projection.at(-1)?.date ?? model.genesisDate,
    );
    const projectedAges = Array.from(
        { length: Math.max(0, Math.floor((horizonAge - lastAge) / stepDays)) },
        (_day, position) => lastAge + (position + 1) * stepDays,
    );

    return [...observedAges, ...projectedAges].map((age) => ({
        date: getModelDate(model.genesisDate, age),
        age,
        trendUsd: getTrendPrice(model, age),
    }));
};
