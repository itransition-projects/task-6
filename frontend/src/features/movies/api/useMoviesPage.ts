import { keepPreviousData, useQuery } from '@tanstack/react-query'
import type { MoviesBatchParams } from '../model/types'
import { DEFAULT_PAGE_SIZE, fetchMoviesBatch } from './moviesApi'
import { moviesQueryKeys } from './moviesQueryKeys'

export function useMoviesPage(params: MoviesBatchParams, enabled = true) {
  const normalized: MoviesBatchParams = {
    ...params,
    pageSize: params.pageSize ?? DEFAULT_PAGE_SIZE,
  }

  return useQuery({
    queryKey: moviesQueryKeys.page(normalized),
    queryFn: ({ signal }) => fetchMoviesBatch(normalized, signal),
    placeholderData: keepPreviousData,
    enabled,
  })
}
