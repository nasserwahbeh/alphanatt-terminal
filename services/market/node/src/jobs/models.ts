import type { z } from '@hono/zod-openapi';
import { DcaValuation, MarketBreadth, MarketRegime, PowerLaw } from '~/contract/models.ts';
import type { MarketDatabase } from '~/database.ts';
import { SeriesNotReadyError } from '~/errors.ts';
import { BreadthCounter } from '~/quant/breadth.ts';
import {
    computeDcaValuation,
    getContributionMultiplier,
    labelValuation,
} from '~/quant/dca-valuation.ts';
import { GENESIS_DATE, computePowerLaw } from '~/quant/power-law.ts';
import { computeMarketRegime } from '~/quant/regime.ts';
import { listActiveSymbols } from '~/queries/assets.ts';
import { readBitcoinHistory } from '~/queries/bitcoin-history.ts';
import { CANDLE_HISTORY_START, readDailySeries } from '~/queries/candles.ts';
import { writeModelSnapshot } from '~/queries/models.ts';
import { readCandlesSyncedAt } from '~/queries/sync.ts';
import type { ModelKey } from '~/schema/index.ts';
import type { Job } from './job.ts';

const BITCOIN = 'BTC';
const BREADTH_START = '2018-01-01';
const REGIME_START = '2021-01-01';
const MINIMUM_HISTORY_DAYS = 400;
const VALUATION_WARMUP_DAYS = 365;
const POWER_LAW_SAMPLE_DAYS = 4;

/** A model's contract without the time its candles were synced, which every job adds. */
type Computed<Schema extends z.ZodType> = Omit<z.input<Schema>, 'updatedAt'>;

const computeRegimeSnapshot = async (
    db: MarketDatabase,
): Promise<Computed<typeof MarketRegime>> => {
    const series = await readDailySeries(db, BITCOIN, REGIME_START);
    const { components, history } = computeMarketRegime(series);
    const latest = history.at(-1);

    if (!latest || history.length < MINIMUM_HISTORY_DAYS) {
        throw new SeriesNotReadyError('market_regime');
    }

    return {
        signal: latest.signal,
        label: latest.label,
        components,
        history,
    };
};

const computeBreadthSnapshot = async (
    db: MarketDatabase,
): Promise<Computed<typeof MarketBreadth>> => {
    const symbols = await listActiveSymbols(db);
    const counter = new BreadthCounter();

    for (const symbol of symbols) {
        const { dates, closes } = await readDailySeries(db, symbol, CANDLE_HISTORY_START);

        counter.addAsset(dates, closes);
    }

    const bitcoin = await readDailySeries(db, BITCOIN, CANDLE_HISTORY_START);
    const priceByDate = new Map(bitcoin.dates.map((date, index) => [date, bitcoin.closes[index]]));
    const days = counter.listDays().filter(({ date }) => date >= BREADTH_START);
    const latest = days.at(-1);

    if (!latest || days.length < MINIMUM_HISTORY_DAYS) {
        throw new SeriesNotReadyError('market_breadth');
    }

    return {
        aboveEma50Pct: latest.aboveEma50Pct,
        aboveSma200Pct: latest.aboveSma200Pct,
        aboveEma50Count: latest.aboveEma50Count,
        trackedCount: latest.trackedCount,
        history: days.flatMap(({ date, aboveEma50Pct, aboveSma200Pct }) => {
            const priceUsd = priceByDate.get(date);

            return priceUsd === undefined
                ? []
                : [{ date, priceUsd, aboveEma50Pct, aboveSma200Pct }];
        }),
    };
};

const computePowerLawSnapshot = async (db: MarketDatabase): Promise<Computed<typeof PowerLaw>> => {
    const prices = await readBitcoinHistory(db, GENESIS_DATE);
    const firstYear = prices[0]?.date.slice(0, 4);

    if (firstYear !== GENESIS_DATE.slice(0, 4)) {
        throw new SeriesNotReadyError('power_law');
    }

    const { history, ...regression } = computePowerLaw(prices);
    const latest = history.at(-1);

    if (!latest) {
        throw new SeriesNotReadyError('power_law');
    }

    return {
        ...regression,
        priceUsd: latest.priceUsd,
        percentile: latest.percentile,
        genesisDate: GENESIS_DATE,
        history: history.filter(
            (_, index) => (history.length - 1 - index) % POWER_LAW_SAMPLE_DAYS === 0,
        ),
    };
};

const computeDcaSnapshot = async (db: MarketDatabase): Promise<Computed<typeof DcaValuation>> => {
    const prices = await readBitcoinHistory(db, CANDLE_HISTORY_START);
    const { components, history } = computeDcaValuation({
        dates: prices.map(({ date }) => date),
        closes: prices.map(({ priceUsd }) => priceUsd),
    });
    const latest = history.at(-1);

    if (!latest || history.length < MINIMUM_HISTORY_DAYS) {
        throw new SeriesNotReadyError('dca_valuation');
    }

    return {
        priceUsd: latest.priceUsd,
        zScore: latest.zScore,
        label: labelValuation(latest.zScore),
        multiplier: getContributionMultiplier(latest.zScore),
        components,
        history: history.slice(VALUATION_WARMUP_DAYS),
    };
};

const MODELS: {
    key: ModelKey;
    schema: z.ZodType;
    compute: (db: MarketDatabase) => Promise<object>;
}[] = [
    { key: 'dca_valuation', schema: DcaValuation, compute: computeDcaSnapshot },
    { key: 'power_law', schema: PowerLaw, compute: computePowerLawSnapshot },
    { key: 'market_regime', schema: MarketRegime, compute: computeRegimeSnapshot },
    { key: 'market_breadth', schema: MarketBreadth, compute: computeBreadthSnapshot },
];

/** Recomputes the market-wide models, one job each so a short series only delays its own model. */
export const createModelJobs = (): Job[] =>
    MODELS.map(({ key, schema, compute }) => ({
        name: `model:${key}`,
        intervalMs: 30 * 60_000,
        isRefreshedOnBoot: true,
        execute: async ({ db }) => {
            const updatedAt = await readCandlesSyncedAt(db, '1d');
            const model = await compute(db);

            await writeModelSnapshot(db, key, schema.parse({ ...model, updatedAt }));
        },
    }));
