import { AlertCircle, Loader2, RotateCcw } from 'lucide-react'
import { useCallback, useEffect, useMemo, useRef } from 'react'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { getApiErrorMessage } from '@/shared/api'
import { useIntersectionObserver } from '@/shared/hooks'
import { useMoviesInfinite } from '../api/useMoviesInfinite'
import type { MoviesBatchParams } from '../model/types'
import { MovieCard } from './MovieCard'

interface MoviesGalleryProps {
  params: Omit<MoviesBatchParams, 'page'>
  searchQuery: string
}

const INITIAL_SKELETONS = Array.from({ length: 9 }, (_, idx) => idx)
const NEXT_PAGE_SKELETONS = Array.from({ length: 3 }, (_, idx) => idx)
const SCROLL_STORAGE_PREFIX = 'task6-gallery-scroll:'

function getScrollKey(params: Omit<MoviesBatchParams, 'page'>): string {
  return `${SCROLL_STORAGE_PREFIX}${params.locale}:${params.seed}:${params.likes}:${params.reviews}`
}

export function MoviesGallery({ params, searchQuery }: MoviesGalleryProps) {
  const {
    data,
    isLoading,
    isError,
    isFetchNextPageError,
    error,
    isFetchingNextPage,
    hasNextPage,
    fetchNextPage,
    refetch,
  } = useMoviesInfinite(params)

  const scrollKey = useMemo(() => getScrollKey(params), [params])
  const restoredKeyRef = useRef<string | null>(null)

  const items = useMemo(
    () => data?.pages.flatMap((page) => page.items) ?? [],
    [data],
  )

  useEffect(() => {
    if (isLoading || items.length === 0) return
    if (restoredKeyRef.current === scrollKey) return
    restoredKeyRef.current = scrollKey

    let saved: string | null = null
    try {
      saved = window.sessionStorage.getItem(scrollKey)
      if (saved) {
        window.sessionStorage.removeItem(scrollKey)
      }
    } catch {
      return
    }
    if (!saved) return
    const y = Number.parseInt(saved, 10)
    if (Number.isFinite(y) && y > 0) {
      window.requestAnimationFrame(() => {
        window.scrollTo({ top: y, behavior: 'auto' })
      })
    }
  }, [isLoading, items.length, scrollKey])

  const handleLoadMore = useCallback(() => {
    if (hasNextPage && !isFetchingNextPage && !isLoading && !isFetchNextPageError) {
      void fetchNextPage()
    }
  }, [fetchNextPage, hasNextPage, isFetchNextPageError, isFetchingNextPage, isLoading])

  const sentinelRef = useIntersectionObserver<HTMLDivElement>({
    enabled: Boolean(hasNextPage) && !isFetchingNextPage && !isLoading && !isFetchNextPageError,
    rootMargin: '400px 0px',
    onIntersect: handleLoadMore,
  })

  const saveScrollPosition = useCallback(() => {
    try {
      window.sessionStorage.setItem(scrollKey, String(window.scrollY))
    } catch {
      return
    }
  }, [scrollKey])

  if (isError && items.length === 0) {
    return (
      <div className="mac-card flex flex-col items-center justify-center gap-4 rounded-2xl p-6 text-center sm:p-12">
        <AlertCircle className="size-10 text-destructive" />
        <div className="flex flex-col gap-1">
          <h2 className="text-lg font-semibold">Failed to load gallery</h2>
          <p className="text-[15px] text-muted-foreground">
            {getApiErrorMessage(error)}
          </p>
        </div>
        <Button variant="outline" onClick={() => refetch()}>
          <RotateCcw className="size-4" />
          Retry
        </Button>
      </div>
    )
  }

  const querySuffix = searchQuery ? `?${searchQuery}` : ''

  return (
    <div className="flex flex-col gap-5 sm:gap-6">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 sm:gap-5 lg:grid-cols-3 lg:gap-6">
        {isLoading
          ? INITIAL_SKELETONS.map((key) => (
              <div
                key={key}
                className="mac-card overflow-hidden rounded-2xl"
              >
                <Skeleton className="aspect-video w-full rounded-none" />
                <div className="flex flex-col gap-3 p-5">
                  <Skeleton className="h-6 w-3/4" />
                  <Skeleton className="h-4 w-full" />
                  <div className="flex gap-2 pt-1">
                    <Skeleton className="h-7 w-20 rounded-full" />
                    <Skeleton className="h-7 w-24 rounded-full" />
                  </div>
                </div>
              </div>
            ))
          : items.map((movie) => (
              <MovieCard
                key={`${params.locale}:${params.seed}:${movie.index}`}
                movie={movie}
                locale={params.locale}
                seed={params.seed}
                detailUrl={`/movies/${movie.index}${querySuffix}`}
                onOpen={saveScrollPosition}
              />
            ))}

        {isFetchingNextPage &&
          NEXT_PAGE_SKELETONS.map((key) => (
            <div
              key={`next-${key}`}
              className="mac-card overflow-hidden rounded-2xl"
            >
              <Skeleton className="aspect-video w-full rounded-none" />
              <div className="flex flex-col gap-3 p-5">
                <Skeleton className="h-6 w-2/3" />
                <Skeleton className="h-4 w-5/6" />
                <div className="flex gap-2 pt-1">
                  <Skeleton className="h-7 w-20 rounded-full" />
                </div>
              </div>
            </div>
          ))}
      </div>

      <div
        ref={sentinelRef}
        className="flex min-h-14 items-center justify-center"
      >
        {isFetchingNextPage && (
          <div className="inline-flex items-center gap-2.5 rounded-full border border-border/80 bg-card/80 px-5 py-2.5 text-sm font-medium text-muted-foreground shadow-xs">
            <Loader2 className="size-4 animate-spin text-primary" />
            Loading more movies...
          </div>
        )}
        {isFetchNextPageError && (
          <div className="inline-flex flex-col items-center gap-3 rounded-2xl border border-destructive/30 bg-card/80 px-6 py-4 text-center shadow-xs">
            <div className="inline-flex items-center gap-2 text-sm font-medium text-destructive">
              <AlertCircle className="size-4" />
              {getApiErrorMessage(error)}
            </div>
            <Button variant="outline" size="sm" onClick={() => void fetchNextPage()}>
              <RotateCcw className="size-4" />
              Retry
            </Button>
          </div>
        )}
      </div>
    </div>
  )
}
