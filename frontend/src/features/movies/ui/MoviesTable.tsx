import { AlertCircle, ChevronRight, RotateCcw, Tv } from 'lucide-react'
import { Fragment, useState } from 'react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { cn } from '@/lib/utils'
import { getApiErrorMessage } from '@/shared/api'
import { useMoviesPage } from '../api/useMoviesPage'
import type { MoviesBatchParams } from '../model/types'
import { formatSeasonsCount, formatYearRange, isSeries } from '../lib/seriesFormat'
import { MovieExpandedPanel } from './MovieExpandedPanel'
import { TablePagination } from './TablePagination'

interface MoviesTableProps {
  params: MoviesBatchParams
  onPageChange: (page: number) => void
}

const SKELETON_ROWS = Array.from({ length: 10 }, (_, idx) => idx)
const EMPTY_SET: Set<number> = new Set()

export function MoviesTable({ params, onPageChange }: MoviesTableProps) {
  const { data, isLoading, isError, error, isFetching, isPlaceholderData, refetch } =
    useMoviesPage(params)

  const resetKey = `${params.locale}:${params.seed}:${params.page}`
  const [expandedState, setExpandedState] = useState<{
    key: string
    indices: Set<number>
  }>(() => ({ key: resetKey, indices: new Set() }))

  const expandedIndices =
    expandedState.key === resetKey ? expandedState.indices : EMPTY_SET

  const toggleRow = (index: number) => {
    setExpandedState((prev) => {
      const base = prev.key === resetKey ? prev.indices : EMPTY_SET
      const next = new Set(base)
      if (next.has(index)) {
        next.delete(index)
      } else {
        next.add(index)
      }
      return { key: resetKey, indices: next }
    })
  }

  if (isError) {
    return (
      <div className="mac-card flex flex-col items-center justify-center gap-4 rounded-2xl p-6 text-center sm:p-12">
        <AlertCircle className="size-10 text-destructive" />
        <div className="flex flex-col gap-1">
          <h2 className="text-lg font-semibold">Failed to load movies</h2>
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

  const items = data?.items ?? []

  return (
    <div className="mac-card overflow-hidden rounded-2xl">
      <div
        className={cn(
          'transition-opacity duration-200',
          isFetching && isPlaceholderData && 'opacity-60',
        )}
      >
        <div className="divide-y divide-border/70 md:hidden">
          {isLoading
            ? SKELETON_ROWS.slice(0, 6).map((rowKey) => (
                <div key={rowKey} className="flex flex-col gap-3 p-4">
                  <div className="flex items-center justify-between gap-2">
                    <Skeleton className="h-5 w-16" />
                    <Skeleton className="h-5 w-12" />
                  </div>
                  <Skeleton className="h-6 w-3/4" />
                  <Skeleton className="h-4 w-full" />
                  <div className="flex gap-1.5">
                    <Skeleton className="h-6 w-20 rounded-full" />
                    <Skeleton className="h-6 w-24 rounded-full" />
                  </div>
                </div>
              ))
            : items.map((movie) => {
                const isExpanded = expandedIndices.has(movie.index)
                return (
                  <div key={movie.index}>
                    <button
                      type="button"
                      onClick={() => toggleRow(movie.index)}
                      aria-expanded={isExpanded}
                      className={cn(
                        'flex w-full items-start gap-3 p-4 text-left transition-colors cursor-pointer active:bg-accent/50',
                        isExpanded && 'bg-accent/40',
                      )}
                    >
                      <ChevronRight
                        className={cn(
                          'mt-1 size-5 shrink-0 text-muted-foreground transition-transform duration-200',
                          isExpanded && 'rotate-90 text-primary',
                        )}
                      />
                      <div className="flex min-w-0 flex-1 flex-col gap-2">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-mono text-xs font-semibold tabular-nums text-muted-foreground">
                            #{movie.index}
                          </span>
                          <span className="text-muted-foreground/40">·</span>
                          <span className="text-xs font-semibold tabular-nums text-muted-foreground">
                            {formatYearRange(movie)}
                          </span>
                          {isSeries(movie) && (
                            <Badge
                              variant="outline"
                              className="h-6 gap-1 border-primary/30 bg-primary/10 px-2 text-xs text-primary"
                            >
                              <Tv className="size-3" />
                              {formatSeasonsCount(movie.seasons.length)}
                            </Badge>
                          )}
                        </div>

                        <h3 className="text-base font-semibold leading-snug text-foreground">
                          {movie.title}
                        </h3>

                        <p className="text-sm leading-relaxed text-muted-foreground line-clamp-2">
                          {movie.actors.join(', ')}
                        </p>

                        <div className="flex flex-wrap gap-1.5 pt-0.5">
                          {movie.genres.map((genre) => (
                            <Badge key={genre.id} variant="secondary">
                              {genre.name}
                            </Badge>
                          ))}
                        </div>
                      </div>
                    </button>

                    {isExpanded && (
                      <div className="border-t border-border/60">
                        <MovieExpandedPanel
                          movie={movie}
                          locale={params.locale}
                          seed={params.seed}
                        />
                      </div>
                    )}
                  </div>
                )
              })}
        </div>

        <div className="hidden md:block">
          <Table>
            <TableHeader className="bg-muted/45">
              <TableRow className="hover:bg-transparent">
                <TableHead className="w-12" />
                <TableHead className="w-16 lg:w-20">#</TableHead>
                <TableHead className="min-w-44 lg:min-w-64">Title</TableHead>
                <TableHead className="min-w-44 lg:min-w-56">Actors</TableHead>
                <TableHead className="w-24">Year</TableHead>
                <TableHead className="min-w-36 lg:min-w-44">Genre</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {isLoading
                ? SKELETON_ROWS.map((rowKey) => (
                    <TableRow key={rowKey} className="hover:bg-transparent">
                      <TableCell>
                        <Skeleton className="size-5 rounded-md" />
                      </TableCell>
                      <TableCell>
                        <Skeleton className="h-5 w-10" />
                      </TableCell>
                      <TableCell>
                        <Skeleton className="h-5 w-44 lg:w-52" />
                      </TableCell>
                      <TableCell>
                        <Skeleton className="h-5 w-36 lg:w-44" />
                      </TableCell>
                      <TableCell>
                        <Skeleton className="h-5 w-12" />
                      </TableCell>
                      <TableCell>
                        <Skeleton className="h-6 w-28 rounded-full" />
                      </TableCell>
                    </TableRow>
                  ))
                : items.map((movie) => {
                    const isExpanded = expandedIndices.has(movie.index)
                    return (
                      <Fragment key={movie.index}>
                        <TableRow
                          onClick={() => toggleRow(movie.index)}
                          onKeyDown={(event) => {
                            if (event.key === 'Enter' || event.key === ' ') {
                              event.preventDefault()
                              toggleRow(movie.index)
                            }
                          }}
                          tabIndex={0}
                          aria-expanded={isExpanded}
                          className={cn(
                            'cursor-pointer outline-none focus-visible:bg-accent/60',
                            isExpanded && 'bg-accent/40 hover:bg-accent/50',
                          )}
                        >
                          <TableCell className="text-muted-foreground">
                            <ChevronRight
                              className={cn(
                                'size-5 transition-transform duration-200',
                                isExpanded && 'rotate-90 text-primary',
                              )}
                            />
                          </TableCell>
                          <TableCell className="font-mono text-sm font-medium text-muted-foreground tabular-nums">
                            {movie.index}
                          </TableCell>
                          <TableCell className="whitespace-normal font-semibold text-foreground">
                            <div className="flex flex-wrap items-center gap-2">
                              <span>{movie.title}</span>
                              {isSeries(movie) && (
                                <Badge
                                  variant="outline"
                                  className="gap-1 border-primary/30 bg-primary/10 text-primary"
                                >
                                  <Tv className="size-3" />
                                  Series · {formatSeasonsCount(movie.seasons.length)}
                                </Badge>
                              )}
                            </div>
                          </TableCell>
                          <TableCell className="whitespace-normal text-muted-foreground">
                            {movie.actors.join(', ')}
                          </TableCell>
                          <TableCell className="font-medium tabular-nums text-muted-foreground">
                            {formatYearRange(movie)}
                          </TableCell>
                          <TableCell className="whitespace-normal">
                            <div className="flex flex-wrap gap-1.5">
                              {movie.genres.map((genre) => (
                                <Badge key={genre.id} variant="secondary">
                                  {genre.name}
                                </Badge>
                              ))}
                            </div>
                          </TableCell>
                        </TableRow>

                        {isExpanded && (
                          <TableRow className="hover:bg-transparent">
                            <TableCell colSpan={6} className="whitespace-normal p-0">
                              <MovieExpandedPanel
                                movie={movie}
                                locale={params.locale}
                                seed={params.seed}
                              />
                            </TableCell>
                          </TableRow>
                        )}
                      </Fragment>
                    )
                  })}
            </TableBody>
          </Table>
        </div>
      </div>

      <TablePagination
        page={params.page}
        onPageChange={onPageChange}
        disabled={isLoading || isFetching}
      />
    </div>
  )
}
