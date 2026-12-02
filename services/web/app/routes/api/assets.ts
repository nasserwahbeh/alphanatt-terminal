import { market, readMarket } from '~/server/market';

export const loader = async () => {
    const assetList = await readMarket(market.GET('/v1/assets'));

    return Response.json(assetList, { headers: { 'Cache-Control': 'public, max-age=5' } });
};
