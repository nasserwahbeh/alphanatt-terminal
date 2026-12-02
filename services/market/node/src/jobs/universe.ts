import { replaceUniverse } from '~/queries/assets.ts';
import type { UniverseMember } from '~/queries/assets.ts';
import { writeModelSnapshot } from '~/queries/models.ts';
import type { BinanceSpot, SpotTicker } from '~/venues/binance-spot.ts';
import type { CoinPaprika, ListedCoin, MarketTotals } from '~/venues/coin-paprika.ts';
import type { Job } from './job.ts';

const CANDIDATE_COUNT = 300;
const UNIVERSE_SIZE = 100;
const MINIMUM_UNIVERSE_SIZE = 50;
const LARGEST_PRICE_GAP = 0.1;
const ASSET_SYMBOL = /^[A-Z0-9]{1,12}$/;

/** Stablecoins, wrapped and staked claims, and metal tokens, none of which trade on their own. */
const PEGGED_SYMBOLS = new Set([
    'BFUSD',
    'BNSOL',
    'DAI',
    'EURC',
    'EURI',
    'FDUSD',
    'FRAX',
    'PAXG',
    'PYUSD',
    'RLUSD',
    'TUSD',
    'USD1',
    'USDC',
    'USDD',
    'USDE',
    'USDP',
    'USDS',
    'USDT',
    'U',
    'WBETH',
    'WBTC',
    'WETH',
    'XAUT',
    'XUSD',
]);

/**
 * Largest independently priced coins with an active Binance USDT pair. Requiring both sources to
 * agree on price rejects unrelated coins that share a ticker.
 */
export const selectUniverse = (
    coins: readonly ListedCoin[],
    tickers: readonly SpotTicker[],
): UniverseMember[] => {
    const priceBySymbol = new Map(tickers.map(({ symbol, priceUsd }) => [symbol, priceUsd]));
    const eligible = coins
        .filter((coin) => {
            const spotPrice = priceBySymbol.get(coin.symbol);

            return (
                spotPrice !== undefined &&
                coin.marketCapUsd > 0 &&
                ASSET_SYMBOL.test(coin.symbol) &&
                !PEGGED_SYMBOLS.has(coin.symbol) &&
                Math.abs(coin.priceUsd / spotPrice - 1) < LARGEST_PRICE_GAP
            );
        })
        .toSorted((left, right) => right.marketCapUsd - left.marketCapUsd);
    const firstBySymbol = Map.groupBy(eligible, ({ symbol }) => symbol);

    return [...firstBySymbol.values()]
        .flatMap(([coin]) => coin ?? [])
        .slice(0, UNIVERSE_SIZE)
        .map((coin, index) => ({
            symbol: coin.symbol,
            name: coin.name,
            rank: index + 1,
            circulatingSupply: coin.marketCapUsd / coin.priceUsd,
            priceUsd: coin.priceUsd,
            change1hPct: coin.change1hPct,
            change7dPct: coin.change7dPct,
            volume24hUsd: coin.volume24hUsd,
        }));
};

/** Refreshes which assets are tracked, their supply and volume, and the market-wide totals. */
export const createUniverseJob = (coinPaprika: CoinPaprika, binanceSpot: BinanceSpot): Job => ({
    name: 'universe',
    intervalMs: 10 * 60_000,
    execute: async ({ db, logger }) => {
        const [coins, totals, tickers] = await Promise.all([
            coinPaprika.listCoins(CANDIDATE_COUNT),
            coinPaprika.getTotals(),
            binanceSpot.listTickers(),
        ]);
        const members = selectUniverse(coins, tickers);

        if (members.length < MINIMUM_UNIVERSE_SIZE) {
            throw new Error(`Only ${members.length} assets qualified for the universe`);
        }

        await replaceUniverse(db, members);
        await writeModelSnapshot(db, 'market_totals', totals satisfies MarketTotals);
        logger.info({ assetCount: members.length }, 'universe.replaced');
    },
});
