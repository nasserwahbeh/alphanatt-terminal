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
    seasonalityMonth: (month: number) => `${API_BASE_URL}/api/seasonality/month/${month}`,
    seasonalityCumulative: `${API_BASE_URL}/api/seasonality/cumulative`,
    metrics: `${API_BASE_URL}/api/metrics/data`,
    metric: (metricId: string, days?: number) =>
        `${API_BASE_URL}/api/metrics/${metricId}${days ? `?days=${days}` : ""}`,
    ivHeatmap: (maturity?: string) =>
        `${API_BASE_URL}/api/iv-heatmap/data${maturity ? `?maturity=${maturity}` : ""}`,
    vwapMomentum: (nCoins?: number, vwapPeriod?: number, days?: number) => {
        const params = new URLSearchParams();
        if (nCoins) params.append("n_coins", nCoins.toString());
        if (vwapPeriod) params.append("vwap_period", vwapPeriod.toString());
        if (days) params.append("days", days.toString());
        return `${API_BASE_URL}/api/vwap-momentum/data${params.toString() ? `?${params}` : ""}`;
    },
    health: `${API_BASE_URL}/api/health`,
};
