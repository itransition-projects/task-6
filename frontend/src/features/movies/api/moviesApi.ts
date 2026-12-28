import { apiClient } from '@/shared/api'
import type { MovieBatchResult, MoviesBatchParams } from '../model/types'

export const DEFAULT_PAGE_SIZE = 20

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || '/api').replace(
  /\/$/,
  '',
)

export async function fetchMoviesBatch(
  params: MoviesBatchParams,
  signal?: AbortSignal,
): Promise<MovieBatchResult> {
  const response = await apiClient.get<MovieBatchResult>('/movies', {
    params: {
      locale: params.locale,
      seed: params.seed,
      likes: params.likes,
      reviews: params.reviews,
      page: params.page,
      pageSize: params.pageSize ?? DEFAULT_PAGE_SIZE,
    },
    signal,
  })
  return response.data
}

export function getPosterUrl(
  index: number,
  locale: string,
  seed: string,
  season?: number,
): string {
  const query = new URLSearchParams({ locale, seed })
  if (season !== undefined) {
    query.set('season', String(season))
  }
  return `${API_BASE_URL}/movies/${index}/poster?${query.toString()}`
}

export function getTrailerUrl(
  index: number,
  locale: string,
  seed: string,
  season?: number,
): string {
  const query = new URLSearchParams({ locale, seed })
  if (season !== undefined) {
    query.set('season', String(season))
  }
  return `${API_BASE_URL}/movies/${index}/trailer?${query.toString()}`
}
