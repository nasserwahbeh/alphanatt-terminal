import { z } from 'zod';
import { parseLinearContract, scaleFundingRate8hPct } from './perpetuals.ts';
import type { PerpetualReading, PerpetualVenue } from './perpetuals.ts';
import { VenueClient } from './venue-client.ts';

const DEFAULT_FUNDING_INTERVAL_HOURS = 8;

const Tickers = z.object({
    result: z.object({
        list: z.array(
            z.object({
                symbol: z.string(),
                openInterestValue: z.coerce.number(),
                fundingRate: z.string(),
                fundingIntervalHour: z.coerce.number(),
            }),
        ),
    }),
});

/** Bybit USDT perpetuals. Blocks some hosting regions. */
export class Bybit implements PerpetualVenue {
    readonly venue = 'bybit';
    readonly #client: VenueClient;

    constructor(signal: AbortSignal) {
        this.#client = new VenueClient({
            venue: 'bybit',
            baseUrl: 'https://api.bybit.com',
            signal,
        });
    }

    async listPerpetuals(symbols: ReadonlySet<string>): Promise<PerpetualReading[]> {
        const tickers = await this.#client.request({
            path: '/v5/market/tickers',
            query: { category: 'linear' },
            schema: Tickers,
        });

        return tickers.result.list.flatMap((ticker) => {
            const symbol = parseLinearContract(ticker.symbol);

            if (!symbol || !symbols.has(symbol)) {
                return [];
            }

            return [
                {
                    symbol,
                    openInterestUsd: ticker.openInterestValue,
                    fundingRate8hPct:
                        ticker.fundingRate === ''
                            ? null
                            : scaleFundingRate8hPct(
                                  Number(ticker.fundingRate),
                                  ticker.fundingIntervalHour || DEFAULT_FUNDING_INTERVAL_HOURS,
                              ),
                },
            ];
        });
    }
}
