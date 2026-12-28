import { Archive, Loader2, X } from 'lucide-react'
import { useEffect } from 'react'
import { Button } from '@/components/ui/button'
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '@/components/ui/popover'
import type { Movie } from '@/features/movies'
import { useExportZip } from '../model/useExportZip'

interface ExportZipButtonProps {
  movies: Movie[]
  locale: string
  seed: string
  page: number
  disabled?: boolean
}

export function ExportZipButton({
  movies,
  locale,
  seed,
  page,
  disabled = false,
}: ExportZipButtonProps) {
  const {
    isExporting,
    progress,
    error,
    startExport,
    cancelExport,
    clearError,
  } = useExportZip()

  useEffect(() => {
    return () => {
      cancelExport()
    }
  }, [locale, seed, page, cancelExport])

  const percent =
    progress && progress.total > 0
      ? Math.round((progress.completed / progress.total) * 100)
      : 0

  const popoverOpen = isExporting || error !== null

  const handleClick = () => {
    if (isExporting) return
    void startExport({ movies, locale, seed, page })
  }

  return (
    <div className="flex w-full flex-col gap-1.5 sm:w-auto">
      <span className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
        Export
      </span>

      <Popover open={popoverOpen}>
        <PopoverTrigger
          render={
            <Button
              type="button"
              variant="outline"
              disabled={disabled || movies.length === 0}
              onClick={handleClick}
              className="w-full cursor-pointer bg-card/80 sm:w-auto"
            />
          }
        >
          {isExporting ? (
            <Loader2 className="size-4 animate-spin text-primary" />
          ) : (
            <Archive className="size-4" />
          )}
          {isExporting && progress
            ? `${progress.completed}/${progress.total}`
            : 'Export ZIP'}
        </PopoverTrigger>

        <PopoverContent
          align="end"
          sideOffset={8}
          className="w-[min(20rem,calc(100vw-2rem))] rounded-2xl border border-border/80 mac-glass p-4 shadow-xl"
        >
          {error ? (
            <div className="flex flex-col gap-3">
              <div className="flex items-start justify-between gap-2">
                <p className="text-sm font-semibold text-destructive">
                  Export failed
                </p>
                <button
                  type="button"
                  onClick={clearError}
                  aria-label="Dismiss error"
                  className="text-muted-foreground hover:text-foreground cursor-pointer"
                >
                  <X className="size-4" />
                </button>
              </div>
              <p className="text-sm text-muted-foreground">{error}</p>
              <Button variant="outline" size="sm" onClick={clearError}>
                Close
              </Button>
            </div>
          ) : progress ? (
            <div className="flex flex-col gap-3">
              <div className="flex items-center justify-between gap-2">
                <span className="text-sm font-semibold text-foreground">
                  {progress.stage === 'archiving'
                    ? 'Creating ZIP archive...'
                    : 'Downloading trailers...'}
                </span>
                <span className="font-mono text-sm font-semibold tabular-nums text-primary">
                  {progress.completed}/{progress.total}
                </span>
              </div>

              <div className="h-2.5 w-full overflow-hidden rounded-full bg-muted">
                <div
                  className="h-full rounded-full bg-primary transition-all duration-200"
                  style={{ width: `${percent}%` }}
                />
              </div>

              {progress.currentTitle && progress.stage === 'downloading' && (
                <p className="truncate text-xs text-muted-foreground">
                  {progress.currentTitle}
                </p>
              )}

              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={cancelExport}
                className="w-full"
              >
                <X className="size-4" />
                Cancel
              </Button>
            </div>
          ) : null}
        </PopoverContent>
      </Popover>
    </div>
  )
}
