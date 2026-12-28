import type { MoviesBatchParams } from '../model/types'

export const moviesQueryKeys = {
  all: ['movies'] as const,
  page: (params: MoviesBatchParams) =>
    [
      ...moviesQueryKeys.all,
      'page',
      params.locale,
      params.seed,
      params.likes,
      params.reviews,
      params.page,
      params.pageSize ?? 20,
    ] as const,
  infinite: (params: Omit<MoviesBatchParams, 'page'>) =>
    [
      ...moviesQueryKeys.all,
      'infinite',
      params.locale,
      params.seed,
      params.likes,
      params.reviews,
      params.pageSize ?? 20,
    ] as const,
}
