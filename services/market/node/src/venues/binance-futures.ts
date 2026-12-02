import { z } from 'zod';
import { mapWithConcurrency } from '~/concurrency.ts';
import { parseLinearContract, scaleFundingRate8hPct } from './perpetuals.ts';
import type { PerpetualReading, PerpetualVenue } from './perpetuals.ts';
import { VenueClient, VenueError } from './venue-client.ts';

const DEFAULT_FUNDING_INTERVAL_HOURS = 8;
const REQUEST_CONCURRENCY = 8;
const SETTLING_STATUS = 400;

const PremiumIndex = z.array(
    z.object({
        symbol: z.string(),
        markPrice: z.coerce.number(),
        lastFundingRate: z.coerce.number(),
    }),
);

const FundingIntervals = z.array(
    z.object({ symbol: z.string(), fundingIntervalHours: z.number() }),
);

const OpenInterest = z.object({ openInterest: z.coerce.number() });

/** Binance USDT perpetuals. Blocks some hosting regions. */
export class BinanceFutures implements PerpetualVenue {
    readonly venue = 'binance';
    readonly #client: VenueClient;

    constructor(signal: AbortSignal) {
        this.#client = new VenueClient({
            venue: 'binance-futures',
            baseUrl: 'https://fapi.binance.com',
            signal,
        });
    }

    async listPerpetuals(symbols: ReadonlySet<string>): Promise<PerpetualReading[]> {
        const [premiumIndex, fundingIntervals] = await Promise.all([
            this.#client.request({ path: '/fapi/v1/premiumIndex', schema: PremiumIndex }),
            this.#client.request({ path: '/fapi/v1/fundingInfo', schema: FundingIntervals }),
        ]);
        const intervalByContract = new Map(
            fundingIntervals.map((entry) => [entry.symbol, entry.fundingIntervalHours]),
        );
        const contracts = premiumIndex.flatMap((entry) => {
            const symbol = parseLinearContract(entry.symbol);

            return symbol && symbols.has(symbol)
                ? [{ ...entry, contract: entry.symbol, symbol }]
                : [];
        });

        const readings = await mapWithConcurrency(contracts, REQUEST_CONCURRENCY, async (entry) => {
            const openInterest = await this.#findOpenInterest(entry.contract);

            return openInterest === undefined
                ? []
                : [
                      {
                          symbol: entry.symbol,
                          openInterestUsd: openInterest * entry.markPrice,
                          fundingRate8hPct: scaleFundingRate8hPct(
                              entry.lastFundingRate,
                              intervalByContract.get(entry.contract) ??
                                  DEFAULT_FUNDING_INTERVAL_HOURS,
                          ),
                      },
                  ];
        });

        return readings.flat();
    }

    /** Undefined for contracts that are settling, which keep a mark price but reject this call. */
    async #findOpenInterest(contract: string): Promise<number | undefined> {
        try {
            const { openInterest } = await this.#client.request({
                path: '/fapi/v1/openInterest',
                query: { symbol: contract },
                schema: OpenInterest,
            });

            return openInterest;
        } catch (error) {
            if (error instanceof VenueError && error.status === SETTLING_STATUS) {
                return undefined;
            }

            throw error;
        }
    }
}
