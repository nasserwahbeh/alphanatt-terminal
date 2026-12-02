import { PiggyBank } from 'lucide-react';
import type { LucideIcon } from 'lucide-react';
import { Link } from 'react-router';
import { cn } from '~/cn';
import { BoardMiniature } from '~/modules/charts/board/board-miniature';
import {
    previewBreadth,
    previewGamma,
    previewLiquidation,
    previewMomentum,
    previewPowerLaw,
    previewPrice,
    previewRegime,
    previewSeasonality,
    previewValuation,
    previewVolatility,
    previewVwap,
} from '~/modules/charts/board/board-previews';
import type { BoardPreview } from '~/modules/charts/board/board-previews';
import { CHARTS } from '~/modules/charts/catalog';
import { describePage } from '~/page-meta';
import { logger } from '~/server/logger';
import { market, readMarket } from '~/server/market';
import type { Route } from './+types/index';

export { RouteError as ErrorBoundary } from '~/components/route-error';

const SYMBOL = 'BTC';
const PRICE_CANDLES = 180;

export const meta: Route.MetaFunction = () =>
    describePage({
        title: 'Charts',
        description: 'Every chart in the terminal with its current reading.',
    });

/** Keeps one failing series from taking the whole board down. */
const loadPreview = async (
    path: string,
    preview: Promise<BoardPreview>,
): Promise<[string, BoardPreview | null]> => {
    try {
        return [path, await preview];
    } catch (error) {
        const reason = error instanceof Response ? { status: error.status } : { err: error };

        logger.warn({ path, ...reason }, 'board.preview_failed');

        return [path, null];
    }
};

const symbolQuery = { params: { query: { symbol: SYMBOL } } };

export const loader = async () => {
    const previews = await Promise.all([
        loadPreview(
            '/charts/price',
            Promise.all([
                readMarket(
                    market.GET('/v1/assets/{symbol}/candles', {
                        params: { path: { symbol: SYMBOL }, query: { limit: PRICE_CANDLES } },
                    }),
                ),
                readMarket(market.GET('/v1/assets')),
            ]).then(([candlePage, assetList]) => previewPrice(candlePage, assetList)),
        ),
        loadPreview(
            '/charts/liquidation',
            readMarket(market.GET('/v1/liquidation-map', symbolQuery)).then(previewLiquidation),
        ),
        loadPreview(
            '/charts/iv-heatmap',
            readMarket(market.GET('/v1/volatility-surface')).then(previewVolatility),
        ),
        loadPreview(
            '/charts/gex-heatmap',
            readMarket(market.GET('/v1/gamma-exposure')).then(previewGamma),
        ),
        loadPreview(
            '/charts/market-regime',
            readMarket(market.GET('/v1/market-regime')).then(previewRegime),
        ),
        loadPreview(
            '/charts/crypto-breadth',
            readMarket(market.GET('/v1/market-breadth')).then(previewBreadth),
        ),
        loadPreview(
            '/charts/vams',
            readMarket(market.GET('/v1/volatility-adjusted-momentum', symbolQuery)).then(
                previewMomentum,
            ),
        ),
        loadPreview(
            '/charts/vwap-momentum',
            readMarket(market.GET('/v1/vwap-momentum', symbolQuery)).then(previewVwap),
        ),
        loadPreview(
            '/charts/seasonality',
            readMarket(market.GET('/v1/seasonality', symbolQuery)).then(previewSeasonality),
        ),
        loadPreview(
            '/charts/power-law',
            readMarket(market.GET('/v1/power-law')).then(previewPowerLaw),
        ),
        loadPreview(
            '/indicators/dca',
            readMarket(market.GET('/v1/dca-valuation')).then(previewValuation),
        ),
    ]);

    return { previews: Object.fromEntries(previews) };
};

interface BoardTileProps {
    path: string;
    title: string;
    Icon: LucideIcon;
    preview: BoardPreview | null | undefined;
    className?: string;
}

const BoardTile = ({ path, title, Icon, preview, className }: BoardTileProps) => (
    <li className={cn('grid min-w-0', className)}>
        <Link
            to={path}
            prefetch="intent"
            className="grid min-h-44 grid-rows-[auto_auto_1fr] gap-3 bg-aln-canvas p-4 -outline-offset-2 transition-colors duration-100 hover:bg-aln-surface active:bg-aln-raised"
        >
            <h2 className="flex items-center gap-2 text-aln-body font-medium text-aln-text-secondary">
                <Icon className="size-4 text-aln-text-muted" aria-hidden />
                {title}
            </h2>
            <p className="grid">
                <span data-numeric className="text-aln-headline font-semibold">
                    {preview?.reading ?? 'Syncing'}
                </span>
                <span data-numeric className="truncate text-aln-footnote text-aln-text-muted">
                    {preview?.detail ?? 'This series is not ready yet'}
                </span>
            </p>
            <span className="grid min-h-12 content-end">
                <span className="h-16">
                    {preview && <BoardMiniature miniature={preview.miniature} />}
                </span>
            </span>
        </Link>
    </li>
);

export default function ChartBoardRoute({ loaderData }: Route.ComponentProps) {
    return (
        <main className="grid min-w-0 border-b border-aln-line lg:min-h-[calc(100dvh---spacing(12))]">
            <h1 className="sr-only">Charts</h1>
            <ul className="grid gap-px bg-aln-line sm:grid-cols-2 xl:grid-cols-3">
                {CHARTS.map((chart) => (
                    <BoardTile
                        key={chart.path}
                        path={chart.path}
                        title={chart.title}
                        Icon={chart.Icon}
                        preview={loaderData.previews[chart.path]}
                        {...(chart.path === '/charts/price' && { className: 'sm:col-span-2' })}
                    />
                ))}
                <BoardTile
                    path="/indicators/dca"
                    title="DCA valuation"
                    Icon={PiggyBank}
                    preview={loaderData.previews['/indicators/dca']}
                />
            </ul>
        </main>
    );
}
