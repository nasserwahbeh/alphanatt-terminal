import { useQuery } from '@tanstack/react-query';
import type { ShouldRevalidateFunctionArgs } from 'react-router';
import { AssetTable } from '~/modules/markets/asset-table';
import { assetsQuery } from '~/modules/markets/assets-query';
import { OverviewReadings } from '~/modules/markets/overview-readings';
import { describePage } from '~/page-meta';
import { market, readMarket } from '~/server/market';
import type { Route } from './+types/markets';

export { RouteError as ErrorBoundary } from '~/components/route-error';

export const meta: Route.MetaFunction = () =>
    describePage({
        title: 'Crypto markets',
        description:
            'Live prices, open interest, funding and market structure for the largest crypto assets.',
    });

export const loader = async () => {
    const [overview, assetList] = await Promise.all([
        readMarket(market.GET('/v1/overview')),
        readMarket(market.GET('/v1/assets')),
    ]);

    return { overview, assetList };
};

/** Sorting only changes search params, which the loader does not read. */
export const shouldRevalidate = ({
    currentUrl,
    nextUrl,
    defaultShouldRevalidate,
}: ShouldRevalidateFunctionArgs) => currentUrl.search === nextUrl.search && defaultShouldRevalidate;

export default function MarketsRoute({ loaderData }: Route.ComponentProps) {
    const { data: assetList, isRefetchError } = useQuery({
        ...assetsQuery,
        initialData: loaderData.assetList,
        initialDataUpdatedAt: Date.parse(loaderData.assetList.updatedAt),
    });

    return (
        <main className="mx-auto grid w-full max-w-aln-market gap-4 p-4">
            <h1 className="sr-only">Crypto markets</h1>
            <OverviewReadings overview={loaderData.overview} />
            <AssetTable assets={assetList.assets} isStale={isRefetchError} />
        </main>
    );
}
