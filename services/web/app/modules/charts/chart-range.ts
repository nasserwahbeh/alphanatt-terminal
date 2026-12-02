import { useSearchParams } from 'react-router';
import type { ShouldRevalidateFunctionArgs } from 'react-router';
import { getWindowStart } from './chart-time';
import type { TimeWindow } from './time-series/plot-spec';

const RANGE_DAYS = { '3m': 91, '6m': 182, '1y': 365, '2y': 730, '4y': 1461 } as const;

export type HistoryRange = keyof typeof RANGE_DAYS | 'all';

export const HISTORY_RANGES: readonly { value: HistoryRange; label: string }[] = [
    { value: '3m', label: '3M' },
    { value: '6m', label: '6M' },
    { value: '1y', label: '1Y' },
    { value: '2y', label: '2Y' },
    { value: '4y', label: '4Y' },
    { value: 'all', label: 'All' },
];

const isHistoryRange = (value: string | null): value is HistoryRange =>
    value === 'all' || (value !== null && Object.hasOwn(RANGE_DAYS, value));

/** Trailing window for a range, or `null` for all history. */
export const toTimeWindow = (range: HistoryRange, lastSeconds: number): TimeWindow | null =>
    range === 'all'
        ? null
        : { from: getWindowStart(lastSeconds, RANGE_DAYS[range]), to: lastSeconds };

/** History range kept in the URL, so a shared link opens on the same view. */
export const useHistoryRange = (fallback: HistoryRange) => {
    const [searchParams, setSearchParams] = useSearchParams();
    const requested = searchParams.get('range');
    const range = isHistoryRange(requested) ? requested : fallback;

    const setRange = (next: HistoryRange) => {
        setSearchParams(
            (current) => {
                current.set('range', next);

                return current;
            },
            { replace: true, preventScrollReset: true },
        );
    };

    return [range, setRange] as const;
};

/**
 * Skips the loader when navigation changed only search params it does not read.
 * `loaderParams` names the ones it does.
 */
export const revalidateOn =
    (...loaderParams: string[]) =>
    ({ currentUrl, nextUrl, defaultShouldRevalidate }: ShouldRevalidateFunctionArgs): boolean => {
        const isSamePage = currentUrl.pathname === nextUrl.pathname;
        const isSearchChange = currentUrl.search !== nextUrl.search;

        if (!isSamePage || !isSearchChange) {
            return defaultShouldRevalidate;
        }

        return loaderParams.some(
            (name) => currentUrl.searchParams.get(name) !== nextUrl.searchParams.get(name),
        );
    };
