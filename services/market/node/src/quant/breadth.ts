import { getExponentialMeans, roundToSignificant, getAt } from './series.ts';

const SHORT_SPAN = 50;
const LONG_DAYS = 200;
const MINIMUM_ASSETS = 10;

export interface BreadthDay {
    date: string;
    aboveEma50Pct: number;
    aboveSma200Pct: number | null;
    aboveEma50Count: number;
    trackedCount: number;
}

interface BreadthTally {
    aboveShort: number;
    trackedShort: number;
    aboveLong: number;
    trackedLong: number;
}

/**
 * Counts assets above their 50-day exponential and 200-day simple averages, one asset at a time,
 * so the whole universe never has to be in memory.
 */
export class BreadthCounter {
    readonly #tallies = new Map<string, BreadthTally>();

    addAsset(dates: readonly string[], closes: readonly number[]): void {
        const shortAverages = getExponentialMeans(closes, SHORT_SPAN);
        let longSum = 0;

        for (const [index, date] of dates.entries()) {
            const close = getAt(closes, index);
            const tally = this.#getTally(date);

            longSum += close - (index >= LONG_DAYS ? getAt(closes, index - LONG_DAYS) : 0);

            if (index >= SHORT_SPAN - 1) {
                tally.trackedShort += 1;
                tally.aboveShort += Number(close > getAt(shortAverages, index));
            }

            if (index >= LONG_DAYS - 1) {
                tally.trackedLong += 1;
                tally.aboveLong += Number(close > longSum / LONG_DAYS);
            }
        }
    }

    /** Daily shares, oldest first, from the first day with enough assets to be meaningful. */
    listDays(): BreadthDay[] {
        return [...this.#tallies.entries()]
            .filter(([, tally]) => tally.trackedShort >= MINIMUM_ASSETS)
            .sort(([left], [right]) => left.localeCompare(right))
            .map(([date, tally]) => ({
                date,
                aboveEma50Pct: roundToSignificant((tally.aboveShort / tally.trackedShort) * 100),
                aboveSma200Pct:
                    tally.trackedLong >= MINIMUM_ASSETS
                        ? roundToSignificant((tally.aboveLong / tally.trackedLong) * 100)
                        : null,
                aboveEma50Count: tally.aboveShort,
                trackedCount: tally.trackedShort,
            }));
    }

    #getTally(date: string): BreadthTally {
        const existing = this.#tallies.get(date);

        if (existing) {
            return existing;
        }

        const tally = { aboveShort: 0, trackedShort: 0, aboveLong: 0, trackedLong: 0 };

        this.#tallies.set(date, tally);

        return tally;
    }
}
