import { z } from 'zod';
import type { Reading } from '~/queries/readings.ts';
import { formatDate } from '~/time.ts';
import { VenueClient } from './venue-client.ts';

const FearAndGreed = z.object({
    data: z.array(z.object({ value: z.coerce.number().int(), timestamp: z.coerce.number() })),
});

/** The crypto fear and greed index. */
export class AlternativeMe {
    readonly #client: VenueClient;

    constructor(signal: AbortSignal) {
        this.#client = new VenueClient({
            venue: 'alternative-me',
            baseUrl: 'https://api.alternative.me',
            signal,
        });
    }

    async listSentiment(dayCount: number): Promise<Reading[]> {
        const index = await this.#client.request({
            path: '/fng/',
            query: { limit: dayCount },
            schema: FearAndGreed,
        });

        return index.data.map(({ value, timestamp }) => ({
            date: formatDate(timestamp * 1000),
            value,
        }));
    }
}
