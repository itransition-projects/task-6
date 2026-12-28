import { useState } from 'react'
import { Badge } from '@/components/ui/badge'
import { formatSeasonsCount, formatYearRange, isSeries } from '../lib/seriesFormat'
import type { Movie } from '../model/types'
import { LikesBadge } from './LikesBadge'
import { ReviewsList } from './ReviewsList'
import { SeasonsBrowser } from './SeasonsBrowser'
import { TrailerPlayer } from './TrailerPlayer'

interface MovieExpandedPanelProps {
  movie: Movie
  locale: string
  seed: string
}

export function MovieExpandedPanel({
  movie,
  locale,
  seed,
}: MovieExpandedPanelProps) {
  const [selectedSeason, setSelectedSeason] = useState<number | undefined>(
    undefined,
  )

  const activeSeason =
    selectedSeason !== undefined
      ? movie.seasons.find((s) => s.seasonNumber === selectedSeason)
      : undefined
  const activeTrailer = activeSeason?.trailer ?? movie.trailer
  const playerTitle = activeSeason
    ? `${movie.title} — ${activeSeason.title}`
    : movie.title

  return (
    <div className="grid grid-cols-1 gap-5 bg-muted/30 p-4 sm:gap-6 sm:p-5 lg:grid-cols-12 lg:gap-7 lg:p-6">
      <div className="flex flex-col gap-4 lg:col-span-5">
        <TrailerPlayer
          index={movie.index}
          locale={locale}
          seed={seed}
          title={playerTitle}
          season={selectedSeason}
        />

        <div className="flex flex-wrap items-center gap-2">
          <LikesBadge count={movie.likes} />
          {movie.badge && (
            <Badge
              variant="outline"
              className="border-amber-500/40 bg-amber-500/15 font-semibold text-amber-700 dark:border-amber-400/35 dark:bg-amber-400/15 dark:text-amber-300"
            >
              {movie.badge}
            </Badge>
          )}
          <Badge variant="secondary" className="tabular-nums">
            {formatYearRange(movie)}
          </Badge>
          {movie.runtimeMinutes > 0 && (
            <Badge variant="outline" className="tabular-nums">
              {movie.runtimeMinutes} min
            </Badge>
          )}
          {movie.ageRating && (
            <Badge variant="outline" className="font-mono font-semibold">
              {movie.ageRating}
            </Badge>
          )}
          {isSeries(movie) && (
            <Badge
              variant="outline"
              className="border-primary/30 bg-primary/10 text-primary"
            >
              Series · {formatSeasonsCount(movie.seasons.length)}
            </Badge>
          )}
          {activeTrailer.durationSeconds > 0 && (
            <Badge variant="outline" className="tabular-nums">
              {activeTrailer.durationSeconds.toFixed(1)}s trailer
            </Badge>
          )}
        </div>

        <div className="flex flex-col gap-1.5">
          <h3 className="text-lg font-semibold tracking-tight text-foreground sm:text-xl">
            {movie.title}
          </h3>
          {movie.directorCredit && (
            <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
              {movie.directorCredit}
            </p>
          )}
          {activeTrailer.tagline && (
            <p className="text-sm font-medium uppercase tracking-wider text-primary">
              {activeTrailer.tagline}
            </p>
          )}
          {movie.synopsis && (
            <p className="pt-1 text-sm leading-relaxed text-foreground/85">
              {movie.synopsis}
            </p>
          )}
          <p className="pt-1 text-[15px] leading-relaxed text-muted-foreground">
            <span className="font-medium text-foreground">Starring:</span>{' '}
            {movie.actors.join(', ')}
          </p>
          {movie.director && (
            <p className="text-[15px] leading-relaxed text-muted-foreground">
              <span className="font-medium text-foreground">Director:</span>{' '}
              {movie.director}
            </p>
          )}
        </div>

        <div className="flex flex-wrap gap-2">
          {movie.genres.map((genre) => (
            <Badge key={genre.id} variant="outline">
              {genre.name}
            </Badge>
          ))}
        </div>
      </div>

      <div className="flex flex-col gap-5 lg:col-span-7">
        {isSeries(movie) && (
          <SeasonsBrowser
            seasons={movie.seasons}
            selectedSeason={selectedSeason}
            onSelectSeason={setSelectedSeason}
            compact
          />
        )}

        <div className="flex flex-col gap-3">
          <div className="flex items-center justify-between gap-3">
            <h4 className="text-base font-semibold tracking-tight text-foreground">
              Reviews
            </h4>
            <Badge variant="secondary" className="tabular-nums">
              {movie.reviews.length}
            </Badge>
          </div>

          <div className="lg:max-h-[420px] lg:overflow-y-auto lg:pr-1">
            <ReviewsList reviews={movie.reviews} />
          </div>
        </div>
      </div>
    </div>
  )
}
