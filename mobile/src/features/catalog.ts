import { useInfiniteQuery, useQuery } from '@tanstack/react-query';

import { useSession } from '../api/session';
import type { CatalogPage, Dataset } from '../api/types';

export function resourceTypeLabel(resourceType: Dataset['resource_type']) {
  if (resourceType === 'document') return 'Documento';
  if (resourceType === 'raster') return 'Raster';
  return 'Conjunto de dados';
}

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

export function useDataset(id: string, resourceType: Dataset['resource_type'] = 'dataset') {
  const { request } = useSession();
  const enabled = /^\d+$/.test(id);
  return useQuery({
    queryKey: ['resource', resourceType, id],
    queryFn: ({ signal }) => request<Dataset>(`/resources/${resourceType}/${id}/`, { signal }),
    enabled,
  });
}
