const LINEAR_CONTRACT = /^([A-Z0-9]+)USDT$/;
const MULTIPLIER_PREFIX = /^(?:1000000|10000|1000|1M|k)(?=[A-Z])/;
const FUNDING_PERIOD_HOURS = 8;

/** One perpetual market's open interest and funding at the time of the request. */
export interface PerpetualReading {
    symbol: string;
    openInterestUsd: number;
    fundingRate8hPct: number | null;
}

export interface PerpetualVenue {
    readonly venue: string;

    /** Reads every USD-margined perpetual whose base asset is in `symbols`. */
    listPerpetuals(symbols: ReadonlySet<string>): Promise<PerpetualReading[]>;
}

/** Strips the contract multiplier venues put in front of low-priced assets, as in `1000PEPE`. */
export const normaliseBaseSymbol = (base: string): string => base.replace(MULTIPLIER_PREFIX, '');

/** Base symbol of a USDT-margined contract such as `1000PEPEUSDT`, undefined for any other. */
export const parseLinearContract = (contract: string): string | undefined => {
    const base = LINEAR_CONTRACT.exec(contract)?.[1];

    return base && normaliseBaseSymbol(base);
};

/** Rescales a funding rate fraction paid every `intervalHours` to percent per eight hours. */
export const scaleFundingRate8hPct = (rate: number, intervalHours: number): number =>
    rate * 100 * (FUNDING_PERIOD_HOURS / intervalHours);
