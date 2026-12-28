import { useMemo } from 'react'
import { ExportZipButton } from '@/features/export-zip'
import {
  GenerationToolbar,
  useGenerationParams,
} from '@/features/generation-controls'
import { MoviesGallery, MoviesTable, useMoviesPage } from '@/features/movies'

export function CatalogPage() {
  const {
    params,
    queryString,
    setLocale,
    setSeed,
    setLikes,
    setReviews,
    setView,
    setPage,
  } = useGenerationParams()

  const tableParams = useMemo(
    () => ({
      locale: params.locale,
      seed: params.seed,
      likes: params.likes,
      reviews: params.reviews,
      page: params.page,
    }),
    [params.locale, params.seed, params.likes, params.reviews, params.page],
  )

  const galleryParams = useMemo(
    () => ({
      locale: params.locale,
      seed: params.seed,
      likes: params.likes,
      reviews: params.reviews,
    }),
    [params.locale, params.seed, params.likes, params.reviews],
  )

  const { data: tableData, isFetching: isTableFetching } = useMoviesPage(
    tableParams,
    params.view === 'table',
  )

  return (
    <div className="flex flex-col gap-4 sm:gap-6">
      <GenerationToolbar
        params={params}
        onLocaleChange={setLocale}
        onSeedChange={setSeed}
        onLikesChange={setLikes}
        onReviewsChange={setReviews}
        onViewChange={setView}
        exportSlot={
          params.view === 'table' ? (
            <ExportZipButton
              movies={tableData?.items ?? []}
              locale={params.locale}
              seed={params.seed}
              page={params.page}
              disabled={isTableFetching}
            />
          ) : null
        }
      />

      {params.view === 'table' ? (
        <MoviesTable params={tableParams} onPageChange={setPage} />
      ) : (
        <MoviesGallery params={galleryParams} searchQuery={queryString} />
      )}
    </div>
  )
}
