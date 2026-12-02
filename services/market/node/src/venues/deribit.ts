import { z } from 'zod';
import type { OptionCurrency, OptionQuoteInsert } from '~/schema/index.ts';
import type { Reading } from '~/queries/readings.ts';
import { formatDate } from '~/time.ts';
import { VenueClient } from './venue-client.ts';

const INSTRUMENT = /^[A-Z]+-(\d{1,2})([A-Z]{3})(\d{2})-(\d+(?:d\d+)?)-([CP])$/;
const MONTHS = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'];
const EXPIRY_HOUR_UTC = 8;

const BookSummary = z.object({
    result: z.array(
        z.object({
            instrument_name: z.string(),
            open_interest: z.number(),
            mark_iv: z.number().nullish(),
            underlying_price: z.number(),
            estimated_delivery_price: z.number(),
        }),
    ),
});

const VolatilityIndex = z.object({
    result: z.object({
        data: z.array(z.tuple([z.number(), z.number(), z.number(), z.number(), z.number()])),
    }),
});

/** Parses a Deribit option name such as `BTC-29JAN27-60000-C`. */
export const parseOptionInstrument = (instrument: string) => {
    const [, day, month, year, strike, type] = INSTRUMENT.exec(instrument) ?? [];

    if (!day || !month || !year || !strike || !type) {
        return undefined;
    }

    return {
        expiresAt: new Date(
            Date.UTC(2000 + Number(year), MONTHS.indexOf(month), Number(day), EXPIRY_HOUR_UTC),
        ),
        strikeUsd: Number(strike.replace('d', '.')),
        type: type === 'C' ? ('call' as const) : ('put' as const),
    };
};

/** Deribit's listed options and DVOL index. */
export class Deribit {
    readonly #client: VenueClient;

    constructor(signal: AbortSignal) {
        this.#client = new VenueClient({
            venue: 'deribit',
            baseUrl: 'https://www.deribit.com',
            signal,
        });
    }

    async listOptionQuotes(currency: OptionCurrency): Promise<OptionQuoteInsert[]> {
        const observedAt = new Date();
        const summary = await this.#client.request({
            path: '/api/v2/public/get_book_summary_by_currency',
            query: { currency, kind: 'option' },
            schema: BookSummary,
        });

        return summary.result.flatMap((entry) => {
            const option = parseOptionInstrument(entry.instrument_name);

            if (!option || !entry.mark_iv) {
                return [];
            }

            return [
                {
                    ...option,
                    instrument: entry.instrument_name,
                    currency,
                    markIvPct: entry.mark_iv,
                    openInterest: entry.open_interest,
                    forwardUsd: entry.underlying_price,
                    spotUsd: entry.estimated_delivery_price,
                    observedAt,
                },
            ];
        });
    }

    /** Daily closes of the 30-day implied volatility index since `from`, at most 1,000. */
    async listVolatilityIndex(currency: OptionCurrency, from: Date): Promise<Reading[]> {
        const index = await this.#client.request({
            path: '/api/v2/public/get_volatility_index_data',
            query: {
                currency,
                start_timestamp: from.getTime(),
                end_timestamp: Date.now(),
                resolution: '1D',
            },
            schema: VolatilityIndex,
        });

        return index.result.data.map(([openTime, , , , close]) => ({
            date: formatDate(openTime),
            value: close,
        }));
    }
}
