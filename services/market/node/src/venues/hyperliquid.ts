import { z } from 'zod';
import { normaliseBaseSymbol, scaleFundingRate8hPct } from './perpetuals.ts';
import type { PerpetualReading, PerpetualVenue } from './perpetuals.ts';
import { VenueClient } from './venue-client.ts';

const FUNDING_INTERVAL_HOURS = 1;

const MetaAndContexts = z.tuple([
    z.object({ universe: z.array(z.object({ name: z.string() })) }),
    z.array(
        z.object({
            funding: z.coerce.number(),
            openInterest: z.coerce.number(),
            markPx: z.coerce.number(),
        }),
    ),
]);

/** Hyperliquid perpetuals. */
export class Hyperliquid implements PerpetualVenue {
    readonly venue = 'hyperliquid';
    readonly #client: VenueClient;

    constructor(signal: AbortSignal) {
        this.#client = new VenueClient({
            venue: 'hyperliquid',
            baseUrl: 'https://api.hyperliquid.xyz',
            signal,
        });
    }

    async listPerpetuals(symbols: ReadonlySet<string>): Promise<PerpetualReading[]> {
        const [meta, contexts] = await this.#client.request({
            path: '/info',
            body: { type: 'metaAndAssetCtxs' },
            schema: MetaAndContexts,
        });

        return meta.universe.flatMap(({ name }, index) => {
            const context = contexts[index];
            const symbol = normaliseBaseSymbol(name);

            if (!context || !symbols.has(symbol)) {
                return [];
            }

            return [
                {
                    symbol,
                    openInterestUsd: context.openInterest * context.markPx,
                    fundingRate8hPct: scaleFundingRate8hPct(
                        context.funding,
                        FUNDING_INTERVAL_HOURS,
                    ),
                },
            ];
        });
    }
}
