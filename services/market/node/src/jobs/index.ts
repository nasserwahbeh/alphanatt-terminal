import { AlternativeMe } from '~/venues/alternative-me.ts';
import { BinanceFutures } from '~/venues/binance-futures.ts';
import { BinanceSpot } from '~/venues/binance-spot.ts';
import { Bitget } from '~/venues/bitget.ts';
import { Bybit } from '~/venues/bybit.ts';
import { CoinMetrics } from '~/venues/coin-metrics.ts';
import { CoinPaprika } from '~/venues/coin-paprika.ts';
import { Deribit } from '~/venues/deribit.ts';
import { Hyperliquid } from '~/venues/hyperliquid.ts';
import { Okx } from '~/venues/okx.ts';
import { createDailyCandlesJob, createHourlyCandlesJob } from './candles.ts';
import { createDerivativesJob } from './derivatives.ts';
import type { Job } from './job.ts';
import { createModelJobs } from './models.ts';
import { createOptionsJob } from './options.ts';
import { createQuotesJob } from './quotes.ts';
import {
    createReferencePriceJob,
    createSentimentJob,
    createVolatilityIndexJob,
} from './readings.ts';
import { createRetentionJob } from './retention.ts';
import { createUniverseJob } from './universe.ts';

/**
 * Every scheduled job wired to its venues, in the order they matter on an empty database. Aborting
 * `signal` cuts their venue requests short.
 */
export const createJobs = (signal: AbortSignal): Job[] => {
    const binanceSpot = new BinanceSpot(signal);
    const deribit = new Deribit(signal);
    const okx = new Okx(signal);

    return [
        createUniverseJob(new CoinPaprika(signal), binanceSpot),
        createQuotesJob(binanceSpot),
        createDailyCandlesJob(binanceSpot),
        createHourlyCandlesJob(binanceSpot),
        createDerivativesJob(
            [
                okx,
                new Hyperliquid(signal),
                new Bitget(signal),
                new Bybit(signal),
                new BinanceFutures(signal),
            ],
            okx,
        ),
        createOptionsJob(deribit),
        createVolatilityIndexJob(deribit),
        createSentimentJob(new AlternativeMe(signal)),
        createReferencePriceJob(new CoinMetrics(signal)),
        ...createModelJobs(),
        createRetentionJob(),
    ];
};
