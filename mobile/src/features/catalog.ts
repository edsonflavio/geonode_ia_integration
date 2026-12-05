import { useInfiniteQuery, useQuery } from '@tanstack/react-query';

import { useSession } from '../api/session';
import type { CatalogPage, Dataset } from '../api/types';

export function useCatalog(search: string) {
  const { request } = useSession();
  return useInfiniteQuery({
    queryKey: ['catalog', search],
    initialPageParam: 1,
    queryFn: ({ pageParam, signal }) => request<CatalogPage>(
      `/datasets/?page=${pageParam}&q=${encodeURIComponent(search)}`, { signal },
    ),
    getNextPageParam: (page) => page.next_page ?? undefined,
  });
}

export function useDataset(id: string) {
  const { request } = useSession();
  const enabled = /^\d+$/.test(id);
  return useQuery({
    queryKey: ['dataset', id],
    queryFn: ({ signal }) => request<Dataset>(`/datasets/${id}/`, { signal }),
    enabled,
  });
}
