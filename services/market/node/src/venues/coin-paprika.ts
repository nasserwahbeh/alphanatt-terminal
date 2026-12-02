import { z } from 'zod';
import { VenueClient } from './venue-client.ts';

const Tickers = z.array(
    z.object({
        id: z.string(),
        name: z.string(),
        symbol: z.string(),
        rank: z.int(),
        quotes: z.object({
            USD: z.object({
                price: z.number(),
                volume_24h: z.number(),
                market_cap: z.number(),
                percent_change_1h: z.number(),
                percent_change_7d: z.number(),
            }),
        }),
    }),
);

const GlobalTotals = z.object({
    market_cap_usd: z.number(),
    market_cap_change_24h: z.number(),
    volume_24h_usd: z.number(),
    bitcoin_dominance_percentage: z.number(),
});

export interface ListedCoin {
    id: string;
    name: string;
    symbol: string;
    rank: number;
    priceUsd: number;
    volume24hUsd: number;
    marketCapUsd: number;
    change1hPct: number;
    change7dPct: number;
}

export interface MarketTotals {
    marketCapUsd: number;
    marketCapChange24hPct: number;
    volume24hUsd: number;
    btcDominancePct: number;
}

/** CoinPaprika's free tier: 20,000 calls a month, so callers must stay above five-minute cadence. */
export class CoinPaprika {
    readonly #client: VenueClient;

    constructor(signal: AbortSignal) {
        this.#client = new VenueClient({
            venue: 'coinpaprika',
            baseUrl: 'https://api.coinpaprika.com',
            signal,
        });
    }

    async listCoins(limit: number): Promise<ListedCoin[]> {
        const tickers = await this.#client.request({
            path: '/v1/tickers',
            query: { limit },
            schema: Tickers,
        });

        return tickers.map(({ id, name, symbol, rank, quotes }) => ({
            id,
            name,
            symbol: symbol.toUpperCase(),
            rank,
            priceUsd: quotes.USD.price,
            volume24hUsd: quotes.USD.volume_24h,
            marketCapUsd: quotes.USD.market_cap,
            change1hPct: quotes.USD.percent_change_1h,
            change7dPct: quotes.USD.percent_change_7d,
        }));
    }

    async getTotals(): Promise<MarketTotals> {
        const totals = await this.#client.request({ path: '/v1/global', schema: GlobalTotals });

        return {
            marketCapUsd: totals.market_cap_usd,
            marketCapChange24hPct: totals.market_cap_change_24h,
            volume24hUsd: totals.volume_24h_usd,
            btcDominancePct: totals.bitcoin_dominance_percentage,
        };
    }
}
