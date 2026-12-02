import { z } from 'zod';
import { normaliseBaseSymbol, scaleFundingRate8hPct } from './perpetuals.ts';
import type { PerpetualReading, PerpetualVenue } from './perpetuals.ts';
import { VenueClient } from './venue-client.ts';

const SWAP_INSTRUMENT = /^([A-Z0-9]+)-(USDT|USD)-SWAP$/;
const SWAP_QUOTES = ['USDT', 'USD'];
const MS_PER_HOUR = 3_600_000;
const DEFAULT_FUNDING_INTERVAL_HOURS = 8;

const OpenInterest = z.object({
    data: z.array(z.object({ instId: z.string(), oiUsd: z.coerce.number() })),
});

const FundingRates = z.object({
    data: z.array(
        z.object({
            instId: z.string(),
            fundingRate: z.string(),
            fundingTime: z.coerce.number(),
            prevFundingTime: z.coerce.number(),
        }),
    ),
});

const OpenInterestHistory = z.object({
    data: z.array(z.tuple([z.coerce.number(), z.string(), z.string(), z.coerce.number()])),
});

export interface OpenInterestReading {
    observedAt: Date;
    openInterestUsd: number;
}

const parseInstrument = (instrument: string) => {
    const [, base, quote] = SWAP_INSTRUMENT.exec(instrument) ?? [];

    return base && quote ? { symbol: normaliseBaseSymbol(base), quote } : undefined;
};

/** OKX linear and inverse swaps. */
export class Okx implements PerpetualVenue {
    readonly venue = 'okx';
    readonly #client: VenueClient;

    constructor(signal: AbortSignal) {
        this.#client = new VenueClient({
            venue: 'okx',
            baseUrl: 'https://www.okx.com',
            signal,
        });
    }

    async listPerpetuals(symbols: ReadonlySet<string>): Promise<PerpetualReading[]> {
        const [openInterest, fundingRates] = await Promise.all([
            this.#client.request({
                path: '/api/v5/public/open-interest',
                query: { instType: 'SWAP' },
                schema: OpenInterest,
            }),
            this.#client.request({
                path: '/api/v5/public/funding-rate',
                query: { instId: 'ANY' },
                schema: FundingRates,
            }),
        ]);
        const fundingByInstrument = new Map(
            fundingRates.data.map((rate) => {
                const intervalHours =
                    rate.prevFundingTime > 0
                        ? (rate.fundingTime - rate.prevFundingTime) / MS_PER_HOUR
                        : DEFAULT_FUNDING_INTERVAL_HOURS;

                return [
                    rate.instId,
                    rate.fundingRate === ''
                        ? null
                        : scaleFundingRate8hPct(Number(rate.fundingRate), intervalHours),
                ];
            }),
        );

        return openInterest.data.flatMap(({ instId, oiUsd }) => {
            const instrument = parseInstrument(instId);

            if (!instrument || !symbols.has(instrument.symbol)) {
                return [];
            }

            return [
                {
                    symbol: instrument.symbol,
                    openInterestUsd: oiUsd,
                    fundingRate8hPct: fundingByInstrument.get(instId) ?? null,
                },
            ];
        });
    }

    /**
     * Roughly the last four days of hourly open interest, summed over the same linear and inverse
     * swaps {@link listPerpetuals} counts so the two can be compared.
     */
    async listOpenInterestHistory(symbol: string): Promise<OpenInterestReading[]> {
        const histories = await Promise.all(
            SWAP_QUOTES.map((quote) => this.#readSwapHistory(`${symbol}-${quote}-SWAP`)),
        );
        const listed = histories.filter((history) => history.size > 0);

        return [...(listed[0]?.keys() ?? [])]
            .filter((observedAt) => listed.every((history) => history.has(observedAt)))
            .map((observedAt) => ({
                observedAt: new Date(observedAt),
                openInterestUsd: listed.reduce(
                    (total, history) => total + (history.get(observedAt) ?? 0),
                    0,
                ),
            }));
    }

    /** Open interest by unix millisecond. Empty for a swap that is not listed. */
    async #readSwapHistory(instId: string): Promise<Map<number, number>> {
        const history = await this.#client.request({
            path: '/api/v5/rubik/stat/contracts/open-interest-history',
            query: { instId, period: '1H', limit: 100 },
            schema: OpenInterestHistory,
        });

        return new Map(
            history.data.map(([observedAt, , , openInterestUsd]) => [observedAt, openInterestUsd]),
        );
    }
}
