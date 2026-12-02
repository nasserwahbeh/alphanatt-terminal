import { z } from 'zod';
import { market, readMarket } from '~/server/market';
import type { Route } from './+types/candles';

const CandleSearch = z.object({
    interval: z.enum(['1h', '4h', '1d', '1w']).catch('1d'),
    cursor: z.string().max(256).optional(),
});

export const loader = async ({ request, params }: Route.LoaderArgs) => {
    const { interval, cursor } = CandleSearch.parse(
        Object.fromEntries(new URL(request.url).searchParams),
    );

    const page = await readMarket(
        market.GET('/v1/assets/{symbol}/candles', {
            params: {
                path: { symbol: params.symbol },
                query: { interval, ...(cursor && { cursor }) },
            },
        }),
    );

    return Response.json(page, { headers: { 'Cache-Control': 'public, max-age=10' } });
};
