// API configuration for connecting to the backend
// Override with NEXT_PUBLIC_API_URL environment variable if needed

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ||
  "https://alphanatt-terminal-production.up.railway.app";

export const API_ENDPOINTS = {
    emrs: `${API_BASE_URL}/api/emrs/data`,
    dca: `${API_BASE_URL}/api/dca/data`,
    fairValue: `${API_BASE_URL}/api/fair-value/data`,
    compositeFairValue: `${API_BASE_URL}/api/composite-fair-value/data`,
    liquidation: (symbol: string, timeframe: string) =>
        `${API_BASE_URL}/api/liquidation/data?symbol=${symbol}&timeframe=${timeframe}`,
    seasonality: `${API_BASE_URL}/api/seasonality/data`,
    metrics: `${API_BASE_URL}/api/metrics/data`,
    health: `${API_BASE_URL}/api/health`,
};
