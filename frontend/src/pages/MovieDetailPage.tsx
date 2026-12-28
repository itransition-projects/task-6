import { AlertCircle, ArrowLeft, RotateCcw } from 'lucide-react'
import { useEffect } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { useGenerationParams } from '@/features/generation-controls'
import {
  DEFAULT_PAGE_SIZE,
  MovieDetailView,
  useMoviesPage,
} from '@/features/movies'
import { getApiErrorMessage } from '@/shared/api'

export function MovieDetailPage() {
  const { index: indexParam } = useParams()
  const { params, queryString } = useGenerationParams()

  const movieIndex = Number.parseInt(indexParam ?? '', 10)
  const isValidIndex = Number.isFinite(movieIndex) && movieIndex >= 1
  const targetPage = isValidIndex
    ? Math.floor((movieIndex - 1) / DEFAULT_PAGE_SIZE) + 1
    : 1

  const { data, isLoading, isError, error, refetch } = useMoviesPage(
    {
      locale: params.locale,
      seed: params.seed,
      likes: params.likes,
      reviews: params.reviews,
      page: targetPage,
      pageSize: DEFAULT_PAGE_SIZE,
    },
    isValidIndex,
  )

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: 'auto' })
  }, [movieIndex])

  const backTo = queryString ? `/?${queryString}` : '/?view=gallery'
  const movie = data?.items.find((item) => item.index === movieIndex)

  return (
    <div className="mx-auto flex max-w-5xl flex-col gap-4 sm:gap-6">
      <div>
        <Button
          variant="outline"
          size="default"
          nativeButton={false}
          render={<Link to={backTo} />}
          className="bg-card/80"
        >
          <ArrowLeft className="size-4" />
          Back to catalog
        </Button>
      </div>

      {!isValidIndex ? (
        <div className="mac-card flex flex-col items-center gap-3 rounded-2xl p-6 text-center sm:p-12">
          <AlertCircle className="size-10 text-destructive" />
          <h1 className="text-xl font-semibold">Invalid movie index</h1>
        </div>
      ) : isLoading ? (
        <div className="mac-card flex flex-col gap-5 rounded-2xl p-4 sm:gap-6 sm:rounded-3xl sm:p-6">
          <Skeleton className="aspect-video w-full rounded-xl sm:rounded-2xl" />
          <Skeleton className="h-8 w-2/3 sm:h-10" />
          <Skeleton className="h-5 w-1/3" />
          <div className="flex gap-2">
            <Skeleton className="h-7 w-24 rounded-full" />
            <Skeleton className="h-7 w-28 rounded-full" />
          </div>
        </div>
      ) : isError ? (
        <div className="mac-card flex flex-col items-center gap-4 rounded-2xl p-6 text-center sm:p-12">
          <AlertCircle className="size-10 text-destructive" />
          <div className="flex flex-col gap-1">
            <h1 className="text-lg font-semibold">Failed to load movie</h1>
            <p className="text-[15px] text-muted-foreground">
              {getApiErrorMessage(error)}
            </p>
          </div>
          <Button variant="outline" onClick={() => refetch()}>
            <RotateCcw className="size-4" />
            Retry
          </Button>
        </div>
      ) : movie ? (
        <MovieDetailView
          key={`${movie.index}:${params.locale}:${params.seed}`}
          movie={movie}
          locale={params.locale}
          seed={params.seed}
        />
      ) : (
        <div className="mac-card flex flex-col items-center gap-3 rounded-2xl p-6 text-center sm:p-12">
          <AlertCircle className="size-10 text-muted-foreground" />
          <h1 className="text-xl font-semibold">Movie not found</h1>
        </div>
      )}
    </div>
  )
}
