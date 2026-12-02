import type { UTCTimestamp } from 'lightweight-charts';

/** Brands unix seconds as the library's nominal timestamp type, which has no constructor. */
export const toChartTime = (seconds: number): UTCTimestamp => seconds as UTCTimestamp;
