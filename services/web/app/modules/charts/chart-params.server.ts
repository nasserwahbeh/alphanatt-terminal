import { z } from 'zod';

const DEFAULT_SYMBOL = 'BTC';

const AssetSymbol = z
    .string()
    .toUpperCase()
    .regex(/^[A-Z0-9]{1,12}$/);
const OptionCurrency = z.enum(['BTC', 'ETH']).catch('BTC');
const CandleInterval = z.enum(['1h', '4h', '1d', '1w']).catch('1d');
const LiquidationRange = z.enum(['7d', '14d', '1m', '3m', '6m', '1y']).catch('14d');

const readParam = (request: Request, name: string) => new URL(request.url).searchParams.get(name);

/** Validates an asset symbol, defaulting to Bitcoin. Malformed symbols answer 404. */
export const parseSymbol = (value: string | null | undefined): string => {
    const symbol = AssetSymbol.safeParse(value ?? DEFAULT_SYMBOL);

    if (!symbol.success) {
        // React Router renders a thrown Response through the nearest ErrorBoundary.
        // eslint-disable-next-line @typescript-eslint/only-throw-error
        throw new Response(null, { status: 404 });
    }

    return symbol.data;
};

export const readSymbolParam = (request: Request) => parseSymbol(readParam(request, 'symbol'));

export const readCurrencyParam = (request: Request) =>
    OptionCurrency.parse(readParam(request, 'currency'));

export const readIntervalParam = (request: Request) =>
    CandleInterval.parse(readParam(request, 'interval'));

export const readLiquidationRangeParam = (request: Request) =>
    LiquidationRange.parse(readParam(request, 'range'));
