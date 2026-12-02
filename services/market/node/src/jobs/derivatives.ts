import { mapWithConcurrency } from '~/concurrency.ts';
import { SeriesNotReadyError } from '~/errors.ts';
import { listActiveSymbols } from '~/queries/assets.ts';
import { hasDerivativeSnapshots, insertDerivativeSnapshots } from '~/queries/derivatives.ts';
import type { DerivativeSnapshot } from '~/schema/index.ts';
import type { Okx } from '~/venues/okx.ts';
import type { PerpetualReading, PerpetualVenue } from '~/venues/perpetuals.ts';
import { VenueError } from '~/venues/venue-client.ts';
import type { Job, JobContext } from './job.ts';

const SAMPLE_INTERVAL_MS = 10 * 60_000;
const HISTORY_CONCURRENCY = 2;

/** Sums a venue's contracts on the same asset, weighting funding by open interest. */
export const mergeReadings = (
    readings: readonly PerpetualReading[],
): Omit<DerivativeSnapshot, 'venue' | 'observedAt'>[] =>
    [...Map.groupBy(readings, ({ symbol }) => symbol)].map(([symbol, contracts]) => {
        const funded = contracts.flatMap(({ openInterestUsd, fundingRate8hPct }) =>
            fundingRate8hPct === null ? [] : [{ openInterestUsd, fundingRate8hPct }],
        );
        const fundedOpenInterest = funded.reduce(
            (total, { openInterestUsd }) => total + openInterestUsd,
            0,
        );

        return {
            symbol,
            openInterestUsd: contracts.reduce(
                (total, { openInterestUsd }) => total + openInterestUsd,
                0,
            ),
            fundingRate8hPct:
                fundedOpenInterest === 0
                    ? null
                    : funded.reduce(
                          (total, { openInterestUsd, fundingRate8hPct }) =>
                              total + fundingRate8hPct * (openInterestUsd / fundedOpenInterest),
                          0,
                      ),
        };
    });

const seedHistory = async (
    okx: Okx,
    { db, logger }: JobContext,
    symbols: readonly string[],
): Promise<void> => {
    await mapWithConcurrency(symbols, HISTORY_CONCURRENCY, async (symbol) => {
        try {
            const history = await okx.listOpenInterestHistory(symbol);

            await insertDerivativeSnapshots(
                db,
                history.map((reading) => ({ venue: okx.venue, symbol, ...reading })),
            );
        } catch (error) {
            if (!(error instanceof VenueError)) {
                throw error;
            }

            logger.debug({ symbol, err: error }, 'derivatives.history_unavailable');
        }
    });
};

/**
 * Samples open interest and funding on every perpetual venue. A venue that fails is skipped, and
 * the job only fails when none answered.
 */
export const createDerivativesJob = (venues: readonly PerpetualVenue[], okx: Okx): Job => ({
    name: 'derivatives',
    intervalMs: SAMPLE_INTERVAL_MS,
    execute: async (context) => {
        const { db, logger } = context;
        const symbols = await listActiveSymbols(db);

        if (symbols.length === 0) {
            throw new SeriesNotReadyError('The asset universe');
        }

        if (!(await hasDerivativeSnapshots(db))) {
            await seedHistory(okx, context, symbols);
        }

        const trackedSymbols = new Set(symbols);
        const observedAt = new Date(
            Math.floor(Date.now() / SAMPLE_INTERVAL_MS) * SAMPLE_INTERVAL_MS,
        );
        const outcomes = await Promise.allSettled(
            venues.map(async (venue) => {
                const readings = await venue.listPerpetuals(trackedSymbols);

                return mergeReadings(readings).map((reading) => ({
                    ...reading,
                    venue: venue.venue,
                    observedAt,
                }));
            }),
        );
        const snapshots = outcomes.flatMap((outcome, index) => {
            if (outcome.status === 'fulfilled') {
                return outcome.value;
            }

            const reason: unknown = outcome.reason;

            if (!(reason instanceof VenueError)) {
                throw reason;
            }

            logger.warn({ venue: venues[index]?.venue, err: reason }, 'derivatives.venue_skipped');

            return [];
        });

        if (snapshots.length === 0) {
            throw new Error('No perpetual venue answered');
        }

        await insertDerivativeSnapshots(db, snapshots);
    },
});
