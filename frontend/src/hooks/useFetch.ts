import { useState, useEffect, useCallback } from 'react';

interface UseFetchOptions<T> {
  initialData?: T;
  immediate?: boolean;
}

export function useFetch<T>(
  fetcher: () => Promise<T>,
  deps: any[] = [],
  options: UseFetchOptions<T> = { immediate: true }
) {
  const [data, setData] = useState<T | undefined>(options.initialData);
  const [loading, setLoading] = useState<boolean>(options.immediate !== false);
  const [error, setError] = useState<Error | null>(null);

  const execute = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await fetcher();
      setData(result);
      return result;
    } catch (err: any) {
      setError(err instanceof Error ? err : new Error(err?.response?.data?.detail || 'An error occurred'));
      throw err;
    } finally {
      setLoading(false);
    }
  }, deps);

  useEffect(() => {
    if (options.immediate !== false) {
      execute().catch(() => {});
    }
  }, [execute]);

  return { data, loading, error, refetch: execute, setData };
}
