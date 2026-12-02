import { z } from 'zod';
import { parseLinearContract, scaleFundingRate8hPct } from './perpetuals.ts';
import type { PerpetualReading, PerpetualVenue } from './perpetuals.ts';
import { VenueClient } from './venue-client.ts';

const DEFAULT_FUNDING_INTERVAL_HOURS = 8;

const Tickers = z.object({
    data: z.array(
        z.object({
            symbol: z.string(),
            markPrice: z.coerce.number(),
            holdingAmount: z.coerce.number(),
        }),
    ),
});

const FundingRates = z.object({
    data: z.array(
        z.object({
            symbol: z.string(),
            fundingRate: z.coerce.number(),
            fundingRateInterval: z.coerce.number(),
        }),
    ),
});

/** Bitget USDT perpetuals. */
export class Bitget implements PerpetualVenue {
    readonly venue = 'bitget';
    readonly #client: VenueClient;

    constructor(signal: AbortSignal) {
        this.#client = new VenueClient({
            venue: 'bitget',
            baseUrl: 'https://api.bitget.com',
            signal,
        });
    }

    async listPerpetuals(symbols: ReadonlySet<string>): Promise<PerpetualReading[]> {
        const query = { productType: 'USDT-FUTURES' };
        const [tickers, fundingRates] = await Promise.all([
            this.#client.request({
                path: '/api/v2/mix/market/tickers',
                query,
                schema: Tickers,
            }),
            this.#client.request({
                path: '/api/v2/mix/market/current-fund-rate',
                query,
                schema: FundingRates,
            }),
        ]);
        const fundingByContract = new Map(
            fundingRates.data.map((rate) => [
                rate.symbol,
                scaleFundingRate8hPct(
                    rate.fundingRate,
                    rate.fundingRateInterval || DEFAULT_FUNDING_INTERVAL_HOURS,
                ),
            ]),
        );

        return tickers.data.flatMap((ticker) => {
            const symbol = parseLinearContract(ticker.symbol);

            if (!symbol || !symbols.has(symbol)) {
                return [];
            }

            return [
                {
                    symbol,
                    openInterestUsd: ticker.holdingAmount * ticker.markPrice,
                    fundingRate8hPct: fundingByContract.get(ticker.symbol) ?? null,
                },
            ];
        });
    }
}
