import { z } from 'zod';
import type { StoredInterval } from '~/schema/index.ts';
import { VenueClient } from './venue-client.ts';

const QUOTE_ASSET = 'USDT';
const TICKER_STALE_AFTER_MS = 60 * 60 * 1000;

const Klines = z.array(
    z
        .tuple([
            z.number(),
            z.coerce.number(),
            z.coerce.number(),
            z.coerce.number(),
            z.coerce.number(),
            z.coerce.number(),
            z.number(),
            z.coerce.number(),
        ])
        .rest(z.unknown()),
);

const Tickers = z.array(
    z.object({
        symbol: z.string(),
        openPrice: z.coerce.number(),
        lastPrice: z.coerce.number(),
        closeTime: z.number(),
    }),
);

/** Largest page the klines endpoint serves. */
export const KLINE_PAGE_SIZE = 1000;

export interface SpotKline {
    openTime: Date;
    open: number;
    high: number;
    low: number;
    close: number;
    volumeBase: number;
    volumeUsd: number;
}

export interface SpotTicker {
    symbol: string;
    priceUsd: number;
    change24hPct: number;
}

/** Binance's public market-data mirror, which is reachable from every region. */
export class BinanceSpot {
    readonly #client: VenueClient;

    constructor(signal: AbortSignal) {
        this.#client = new VenueClient({
            venue: 'binance-spot',
            baseUrl: 'https://data-api.binance.vision',
            signal,
        });
    }

    async listKlines(
        symbol: string,
        interval: StoredInterval,
        startTime: Date,
    ): Promise<SpotKline[]> {
        const klines = await this.#client.request({
            path: '/api/v3/klines',
            query: {
                symbol: `${symbol}${QUOTE_ASSET}`,
                interval,
                startTime: startTime.getTime(),
                limit: KLINE_PAGE_SIZE,
            },
            schema: Klines,
        });

        return klines.map(([openTime, open, high, low, close, volumeBase, , volumeUsd]) => ({
            openTime: new Date(openTime),
            open,
            high,
            low,
            close,
            volumeBase,
            volumeUsd,
        }));
    }

    /** Rolling 24-hour tickers of actively traded USDT pairs, keyed by base symbol. */
    async listTickers(symbols?: readonly string[]): Promise<SpotTicker[]> {
        const tickers = await this.#client.request({
            path: '/api/v3/ticker/24hr',
            query: {
                type: 'MINI',
                ...(symbols && {
                    symbols: JSON.stringify(symbols.map((symbol) => `${symbol}${QUOTE_ASSET}`)),
                }),
            },
            schema: Tickers,
        });
        const oldestCloseTime = Date.now() - TICKER_STALE_AFTER_MS;

        return tickers
            .filter(
                (ticker) =>
                    ticker.symbol.endsWith(QUOTE_ASSET) &&
                    ticker.closeTime > oldestCloseTime &&
                    ticker.openPrice > 0,
            )
            .map((ticker) => ({
                symbol: ticker.symbol.slice(0, -QUOTE_ASSET.length),
                priceUsd: ticker.lastPrice,
                change24hPct: (ticker.lastPrice / ticker.openPrice - 1) * 100,
            }));
    }
}
