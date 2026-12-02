import type { OpenAPIHono } from '@hono/zod-openapi';
import { z } from 'zod';
import { MarketBreadth, MarketRegime } from '~/contract/models.ts';
import * as contract from '~/contract/routes.ts';
import type { MarketDatabase } from '~/database.ts';
import { getOpenInterestChangePct, readDerivativesSummaries } from '~/queries/derivatives.ts';
import type { DerivativesSummary } from '~/queries/derivatives.ts';
import { findModelSnapshot, readModelSnapshot } from '~/queries/models.ts';
import { listReadings } from '~/queries/readings.ts';
import type { Reading } from '~/queries/readings.ts';
import { getDateDaysAgo } from '~/time.ts';

const HISTORY_DAYS = 30;

const SENTIMENT_BANDS = [
    { highest: 24, classification: 'Extreme fear' },
    { highest: 46, classification: 'Fear' },
    { highest: 54, classification: 'Neutral' },
    { highest: 75, classification: 'Greed' },
    { highest: 100, classification: 'Extreme greed' },
];

const MarketTotals = z.object({
    marketCapUsd: z.number(),
    marketCapChange24hPct: z.number(),
    volume24hUsd: z.number(),
    btcDominancePct: z.number(),
});

const classifySentiment = (value: number): string =>
    SENTIMENT_BANDS.find(({ highest }) => value <= highest)?.classification ?? 'Extreme greed';

const summariseSentiment = (history: Reading[]) => {
    const latest = history.at(-1);

    return latest
        ? { value: latest.value, classification: classifySentiment(latest.value), history }
        : null;
};

const summariseVolatilityIndex = (history: Reading[]) => {
    const latest = history.at(-1);
    const previous = history.at(-2);

    return latest
        ? {
              value: latest.value,
              change24h: previous ? latest.value - previous.value : null,
              history,
          }
        : null;
};

const summariseOpenInterest = (summaries: readonly DerivativesSummary[]) => {
    const matched = summaries.reduce(
        (total, summary) => ({
            nowUsd: total.nowUsd + (summary.matched?.nowUsd ?? 0),
            beforeUsd: total.beforeUsd + (summary.matched?.beforeUsd ?? 0),
        }),
        { nowUsd: 0, beforeUsd: 0 },
    );

    return {
        openInterestUsd:
            summaries.length === 0
                ? null
                : summaries.reduce((total, summary) => total + summary.openInterestUsd, 0),
        openInterestChange24hPct: getOpenInterestChangePct(matched),
    };
};

export const registerOverviewRoute = (app: OpenAPIHono, db: MarketDatabase): void => {
    app.openapi(contract.getOverview, async (ctx) => {
        const from = getDateDaysAgo(HISTORY_DAYS);
        const [totals, derivatives, sentiment, volatilityIndex, breadth, regime] =
            await Promise.all([
                readModelSnapshot(db, 'market_totals', MarketTotals),
                readDerivativesSummaries(db),
                listReadings(db, 'sentiment', from),
                listReadings(db, 'btc_volatility_index', from),
                findModelSnapshot(db, 'market_breadth', MarketBreadth),
                findModelSnapshot(db, 'market_regime', MarketRegime),
            ]);

        return ctx.json(
            {
                ...totals.payload,
                ...summariseOpenInterest([...derivatives.values()]),
                sentiment: summariseSentiment(sentiment),
                btcVolatilityIndex: summariseVolatilityIndex(volatilityIndex),
                breadth: breadth
                    ? {
                          aboveEma50Pct: breadth.payload.aboveEma50Pct,
                          trackedCount: breadth.payload.trackedCount,
                          history: breadth.payload.history
                              .slice(-HISTORY_DAYS)
                              .map(({ date, aboveEma50Pct }) => ({ date, value: aboveEma50Pct })),
                      }
                    : null,
                regime: regime
                    ? {
                          signal: regime.payload.signal,
                          label: regime.payload.label,
                          history: regime.payload.history
                              .slice(-HISTORY_DAYS)
                              .map(({ date, signal }) => ({ date, value: signal })),
                      }
                    : null,
                updatedAt: totals.computedAt.toISOString(),
            },
            200,
        );
    });
};
