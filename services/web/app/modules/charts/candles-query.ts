import type { CandlePage } from '@alphanatt/market-sdk';
import { infiniteQueryOptions, queryOptions } from '@tanstack/react-query';

const REFRESH_INTERVAL_MS = 60_000;

type CandleInterval = CandlePage['interval'];

const fetchCandles = async (
    symbol: string,
    interval: CandleInterval,
    cursor: string | null,
    signal: AbortSignal,
): Promise<CandlePage> => {
    const search = new URLSearchParams({ interval, ...(cursor && { cursor }) });
    const response = await fetch(`/api/assets/${symbol}/candles?${search.toString()}`, { signal });

    if (!response.ok) {
        throw new Error(`Candles request failed with status ${response.status}`);
    }

    return (await response.json()) as CandlePage;
};

/** Newest page of candles, refreshed while the tab is visible. */
export const latestCandlesQuery = (symbol: string, interval: CandleInterval) =>
    queryOptions({
        queryKey: ['candles', symbol, interval, 'latest'],
        queryFn: ({ signal }) => fetchCandles(symbol, interval, null, signal),
        staleTime: REFRESH_INTERVAL_MS,
        refetchInterval: REFRESH_INTERVAL_MS,
    });

/** Pages before `cursor`, fetched as somebody pans back. Closed candles never change. */
export const olderCandlesQuery = (
    symbol: string,
    interval: CandleInterval,
    cursor: string | null,
) =>
    infiniteQueryOptions({
        queryKey: ['candles', symbol, interval, 'before', cursor],
        queryFn: ({ pageParam, signal }) => fetchCandles(symbol, interval, pageParam, signal),
        initialPageParam: cursor,
        getNextPageParam: (lastPage) => lastPage.nextCursor,
        staleTime: Infinity,
        enabled: false,
    });
