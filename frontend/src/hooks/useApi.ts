/**
 * Shared API fetching hook with loading, error, and refresh capabilities.
 */
import { useState, useEffect, useCallback } from "react";
import { API_BASE_URL } from "@/config/api";

interface UseApiOptions<T> {
  /** Initial data value */
  initialData?: T | null;
  /** Whether to fetch immediately on mount */
  fetchOnMount?: boolean;
  /** Transform the response data */
  transform?: (data: unknown) => T;
  /** Dependencies that trigger a refetch */
  deps?: unknown[];
}

interface UseApiResult<T> {
  /** The fetched data */
  data: T | null;
  /** Loading state */
  loading: boolean;
  /** Error message if any */
  error: string | null;
  /** Manually trigger a refetch */
  refetch: () => Promise<void>;
  /** Clear error state */
  clearError: () => void;
}

/**
 * Custom hook for fetching data from the API.
 *
 * @param endpoint - API endpoint (e.g., "/api/metrics/data")
 * @param options - Configuration options
 * @returns Object with data, loading, error, and refetch function
 *
 * @example
 * ```tsx
 * const { data, loading, error, refetch } = useApi<MetricsData>("/api/metrics/data");
 *
 * if (loading) return <Spinner />;
 * if (error) return <Error message={error} />;
 * return <Chart data={data} />;
 * ```
 */
export function useApi<T>(
  endpoint: string,
  options: UseApiOptions<T> = {}
): UseApiResult<T> {
  const {
    initialData = null,
    fetchOnMount = true,
    transform,
    deps = [],
  } = options;

  const [data, setData] = useState<T | null>(initialData);
  const [loading, setLoading] = useState(fetchOnMount);
  const [error, setError] = useState<string | null>(null);

  const fetchData = useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      const url = endpoint.startsWith("http")
        ? endpoint
        : `${API_BASE_URL}${endpoint}`;

      const response = await fetch(url);

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const json = await response.json();
      const result = transform ? transform(json) : (json as T);
      setData(result);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Unknown error";
      setError(message);
      console.error(`[useApi] Error fetching ${endpoint}:`, message);
    } finally {
      setLoading(false);
    }
  }, [endpoint, transform]);

  const clearError = useCallback(() => {
    setError(null);
  }, []);

  useEffect(() => {
    if (fetchOnMount) {
      fetchData();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fetchOnMount, ...deps]);

  return {
    data,
    loading,
    error,
    refetch: fetchData,
    clearError,
  };
}

/**
 * Hook for fetching data with query parameters.
 *
 * @example
 * ```tsx
 * const { data, loading } = useApiWithParams<ChartData>(
 *   "/api/vwap-momentum/data",
 *   { days: 365, n_coins: 50 }
 * );
 * ```
 */
export function useApiWithParams<T>(
  endpoint: string,
  params: Record<string, string | number | boolean>,
  options: UseApiOptions<T> = {}
): UseApiResult<T> {
  const queryString = new URLSearchParams(
    Object.entries(params).map(([k, v]) => [k, String(v)])
  ).toString();

  const fullEndpoint = queryString ? `${endpoint}?${queryString}` : endpoint;

  return useApi<T>(fullEndpoint, {
    ...options,
    deps: [...(options.deps || []), JSON.stringify(params)],
  });
}

export default useApi;
