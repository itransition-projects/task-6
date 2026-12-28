import { Clock, Film, Tv } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { cn } from '@/lib/utils'
import type { Season } from '../model/types'

interface SeasonsBrowserProps {
  seasons: Season[]
  selectedSeason: number | undefined
  onSelectSeason: (seasonNumber: number | undefined) => void
  compact?: boolean
}

export function SeasonsBrowser({
  seasons,
  selectedSeason,
  onSelectSeason,
  compact = false,
}: SeasonsBrowserProps) {
  if (seasons.length === 0) return null

  const activeSeason =
    selectedSeason !== undefined
      ? seasons.find((s) => s.seasonNumber === selectedSeason)
      : undefined

  return (
    <div className="flex flex-col gap-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Tv className="size-4 text-primary" />
          <span
            className={cn(
              'font-semibold tracking-tight text-foreground',
              compact ? 'text-sm' : 'text-lg',
            )}
          >
            Seasons
          </span>
          <Badge variant="secondary" className="tabular-nums">
            {seasons.length}
          </Badge>
        </div>
        <span className="text-xs text-muted-foreground">
          Select a season to watch its trailer &amp; episodes
        </span>
      </div>

      <div
        className="flex flex-nowrap gap-1.5 overflow-x-auto pb-1 sm:flex-wrap sm:overflow-visible sm:pb-0"
        role="tablist"
        aria-label="Seasons"
      >
        <button
          type="button"
          role="tab"
          aria-selected={selectedSeason === undefined}
          onClick={() => onSelectSeason(undefined)}
          className={cn(
            'inline-flex shrink-0 items-center gap-1.5 rounded-full border px-3 py-2 text-xs font-medium transition-colors cursor-pointer sm:py-1.5',
            selectedSeason === undefined
              ? 'border-primary bg-primary text-primary-foreground shadow-xs'
              : 'border-border bg-card/80 text-muted-foreground hover:bg-accent hover:text-foreground',
          )}
        >
          <Film className="size-3.5" />
          Main
        </button>

        {seasons.map((season) => {
          const isSelected = selectedSeason === season.seasonNumber
          return (
            <button
              key={season.seasonNumber}
              type="button"
              role="tab"
              aria-selected={isSelected}
              onClick={() => onSelectSeason(season.seasonNumber)}
              className={cn(
                'inline-flex shrink-0 items-center gap-1.5 rounded-full border px-3 py-2 text-xs font-medium transition-colors cursor-pointer sm:py-1.5',
                isSelected
                  ? 'border-primary bg-primary text-primary-foreground shadow-xs'
                  : 'border-border bg-card/80 text-muted-foreground hover:bg-accent hover:text-foreground',
              )}
            >
              <span>{season.title}</span>
              <span
                className={cn(
                  'font-mono text-[11px] tabular-nums',
                  isSelected ? 'text-primary-foreground/80' : 'text-muted-foreground/80',
                )}
              >
                {season.year}
              </span>
            </button>
          )
        })}
      </div>

      {activeSeason && (
        <div className="rounded-xl border border-border/80 bg-card/70 p-3.5">
          <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2 border-b border-border/60 pb-2">
            <div className="flex items-center gap-2">
              <span className="text-sm font-semibold text-foreground">
                {activeSeason.title}
              </span>
              <Badge variant="outline" className="tabular-nums">
                {activeSeason.year}
              </Badge>
            </div>
            <span className="text-xs font-medium text-muted-foreground tabular-nums">
              {activeSeason.episodeCount} episodes
            </span>
          </div>

          <ol
            className={cn(
              'divide-y divide-border/50 overflow-y-auto pr-1',
              compact ? 'max-h-44' : 'max-h-72',
            )}
          >
            {activeSeason.episodes.map((ep) => (
              <li
                key={ep.episodeNumber}
                className="flex items-center justify-between gap-3 py-2 text-sm"
              >
                <div className="flex min-w-0 items-center gap-2.5">
                  <span className="w-7 shrink-0 font-mono text-xs font-semibold tabular-nums text-muted-foreground">
                    E{String(ep.episodeNumber).padStart(2, '0')}
                  </span>
                  <span className="truncate font-medium text-foreground">
                    {ep.title}
                  </span>
                </div>
                <span className="inline-flex shrink-0 items-center gap-1 font-mono text-xs tabular-nums text-muted-foreground">
                  <Clock className="size-3" />
                  {ep.durationMinutes}m
                </span>
              </li>
            ))}
          </ol>
        </div>
      )}
    </div>
  )
}
