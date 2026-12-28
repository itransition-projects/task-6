import { useCallback, useMemo } from 'react'
import { useSearchParams } from 'react-router-dom'
import { clampAverage, isValidSeed } from './seed'
import {
  DEFAULT_GENERATION_PARAMS,
  type GenerationParams,
  type ViewMode,
} from './types'

function parseAverageParam(raw: string | null, fallback: number): number {
  if (raw === null || raw.trim() === '') return fallback
  const parsed = Number(raw)
  if (!Number.isFinite(parsed)) return fallback
  return clampAverage(parsed)
}

function parsePageParam(raw: string | null, fallback: number): number {
  if (raw === null) return fallback
  const parsed = Number.parseInt(raw, 10)
  if (!Number.isFinite(parsed) || parsed < 1) return fallback
  return parsed
}

function parseViewParam(raw: string | null, fallback: ViewMode): ViewMode {
  return raw === 'table' || raw === 'gallery' ? raw : fallback
}

function buildSearchParams(params: GenerationParams): URLSearchParams {
  return new URLSearchParams({
    locale: params.locale,
    seed: params.seed,
    likes: params.likes.toFixed(1),
    reviews: params.reviews.toFixed(1),
    view: params.view,
    page: String(params.page),
  })
}

export function useGenerationParams() {
  const [searchParams, setSearchParams] = useSearchParams()

  const params = useMemo<GenerationParams>(() => {
    const rawLocale = searchParams.get('locale')
    const rawSeed = searchParams.get('seed')

    return {
      locale:
        rawLocale && rawLocale.trim().length > 0
          ? rawLocale.trim()
          : DEFAULT_GENERATION_PARAMS.locale,
      seed:
        rawSeed && isValidSeed(rawSeed)
          ? BigInt(rawSeed).toString()
          : DEFAULT_GENERATION_PARAMS.seed,
      likes: parseAverageParam(
        searchParams.get('likes'),
        DEFAULT_GENERATION_PARAMS.likes,
      ),
      reviews: parseAverageParam(
        searchParams.get('reviews'),
        DEFAULT_GENERATION_PARAMS.reviews,
      ),
      view: parseViewParam(
        searchParams.get('view'),
        DEFAULT_GENERATION_PARAMS.view,
      ),
      page: parsePageParam(
        searchParams.get('page'),
        DEFAULT_GENERATION_PARAMS.page,
      ),
    }
  }, [searchParams])

  const commit = useCallback(
    (next: GenerationParams, resetScroll: boolean) => {
      setSearchParams(buildSearchParams(next), { replace: true })
      if (resetScroll && typeof window !== 'undefined') {
        window.scrollTo({ top: 0, behavior: 'auto' })
      }
    },
    [setSearchParams],
  )

  const setLocale = useCallback(
    (locale: string) => {
      if (locale === params.locale) return
      commit({ ...params, locale, page: 1 }, params.view === 'gallery')
    },
    [commit, params],
  )

  const setSeed = useCallback(
    (seed: string) => {
      if (!isValidSeed(seed)) return
      const normalized = BigInt(seed).toString()
      if (normalized === params.seed) return
      commit({ ...params, seed: normalized, page: 1 }, params.view === 'gallery')
    },
    [commit, params],
  )

  const setLikes = useCallback(
    (likes: number) => {
      const normalized = clampAverage(likes)
      if (normalized === params.likes) return
      commit({ ...params, likes: normalized, page: 1 }, params.view === 'gallery')
    },
    [commit, params],
  )

  const setReviews = useCallback(
    (reviews: number) => {
      const normalized = clampAverage(reviews)
      if (normalized === params.reviews) return
      commit(
        { ...params, reviews: normalized, page: 1 },
        params.view === 'gallery',
      )
    },
    [commit, params],
  )

  const setView = useCallback(
    (view: ViewMode) => {
      if (view === params.view) return
      commit({ ...params, view }, view === 'gallery')
    },
    [commit, params],
  )

  const setPage = useCallback(
    (page: number) => {
      const normalized = Math.max(1, Math.floor(page))
      if (normalized === params.page) return
      commit({ ...params, page: normalized }, true)
    },
    [commit, params],
  )

  const queryString = useMemo(() => buildSearchParams(params).toString(), [params])

  return {
    params,
    queryString,
    setLocale,
    setSeed,
    setLikes,
    setReviews,
    setView,
    setPage,
  }
}
