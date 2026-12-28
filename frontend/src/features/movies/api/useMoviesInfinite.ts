import { useInfiniteQuery } from '@tanstack/react-query'
import type { MoviesBatchParams } from '../model/types'
import { DEFAULT_PAGE_SIZE, fetchMoviesBatch } from './moviesApi'
import { moviesQueryKeys } from './moviesQueryKeys'

export function useMoviesInfinite(
  params: Omit<MoviesBatchParams, 'page'>,
  enabled = true,
) {
  const pageSize = params.pageSize ?? DEFAULT_PAGE_SIZE

  return useInfiniteQuery({
    queryKey: moviesQueryKeys.infinite({ ...params, pageSize }),
    initialPageParam: 1,
    queryFn: ({ pageParam, signal }) =>
      fetchMoviesBatch({ ...params, page: pageParam, pageSize }, signal),
    getNextPageParam: (lastPage) =>
      lastPage.items.length > 0 ? lastPage.page + 1 : undefined,
    enabled,
  })
}
