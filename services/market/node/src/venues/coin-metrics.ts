import { z } from 'zod';
import type { Reading } from '~/queries/readings.ts';
import { VenueClient } from './venue-client.ts';

const MAX_PAGE_SIZE = 10_000;

const ReferencePrices = z.object({
    data: z.array(z.object({ time: z.string(), PriceUSD: z.coerce.number() })),
});

/** CoinMetrics community data, the only free source of bitcoin prices back to 2010. */
export class CoinMetrics {
    readonly #client: VenueClient;

    constructor(signal: AbortSignal) {
        this.#client = new VenueClient({
            venue: 'coinmetrics',
            baseUrl: 'https://community-api.coinmetrics.io',
            signal,
        });
    }

    async listBitcoinPrices(from: string): Promise<Reading[]> {
        const prices = await this.#client.request({
            path: '/v4/timeseries/asset-metrics',
            query: {
                assets: 'btc',
                metrics: 'PriceUSD',
                frequency: '1d',
                start_time: from,
                page_size: MAX_PAGE_SIZE,
            },
            schema: ReferencePrices,
        });

        return prices.data.map(({ time, PriceUSD }) => ({
            date: time.slice(0, 10),
            value: PriceUSD,
        }));
    }
}
