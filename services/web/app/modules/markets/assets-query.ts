import type { AssetList } from '@alphanatt/market-sdk';
import { queryOptions } from '@tanstack/react-query';

const REFRESH_INTERVAL_MS = 15_000;

/** Tracked assets with live prices, refreshed while the tab is visible. */
export const assetsQuery = queryOptions({
    queryKey: ['assets'],
    queryFn: async ({ signal }): Promise<AssetList> => {
        const response = await fetch('/api/assets', { signal });

        if (!response.ok) {
            throw new Error(`Assets request failed with status ${response.status}`);
        }

        return (await response.json()) as AssetList;
    },
    staleTime: REFRESH_INTERVAL_MS,
    refetchInterval: REFRESH_INTERVAL_MS,
});
