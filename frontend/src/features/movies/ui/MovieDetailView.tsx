import { Calendar, Clock, Film, Tv, Users } from 'lucide-react'
import { useState } from 'react'
import { Badge } from '@/components/ui/badge'
import { Separator } from '@/components/ui/separator'
import { formatSeasonsCount, formatYearRange, isSeries } from '../lib/seriesFormat'
import type { Movie } from '../model/types'
import { LikesBadge } from './LikesBadge'
import { ReviewsList } from './ReviewsList'
import { SeasonsBrowser } from './SeasonsBrowser'
import { TrailerPlayer } from './TrailerPlayer'

interface MovieDetailViewProps {
  movie: Movie
  locale: string
  seed: string
}

export function MovieDetailView({ movie, locale, seed }: MovieDetailViewProps) {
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
    <article className="flex flex-col gap-6 sm:gap-8">
      <div className="mac-card overflow-hidden rounded-2xl p-3.5 sm:rounded-3xl sm:p-6">
        <TrailerPlayer
          index={movie.index}
          locale={locale}
          seed={seed}
          title={playerTitle}
          season={selectedSeason}
          className="rounded-xl shadow-md sm:rounded-2xl"
        />

        <div className="mt-5 flex flex-col gap-4 px-0.5 sm:mt-7 sm:gap-5 sm:px-2">
          <div className="flex flex-wrap items-start justify-between gap-3 sm:gap-4">
            <div className="flex min-w-0 flex-col gap-2">
              <div className="flex flex-wrap items-center gap-x-2 gap-y-1.5 sm:gap-2.5">
                <span className="font-mono text-sm font-semibold tabular-nums text-muted-foreground">
                  #{movie.index}
                </span>
                <span className="text-muted-foreground/50">·</span>
                <span className="inline-flex items-center gap-1.5 text-sm font-medium tabular-nums text-muted-foreground">
                  <Calendar className="size-4" />
                  {formatYearRange(movie)}
                </span>
                {movie.runtimeMinutes > 0 && (
                  <>
                    <span className="text-muted-foreground/50">·</span>
                    <span className="text-sm font-medium tabular-nums text-muted-foreground">
                      {movie.runtimeMinutes} min
                    </span>
                  </>
                )}
                {movie.ageRating && (
                  <>
                    <span className="text-muted-foreground/50">·</span>
                    <Badge variant="outline" className="font-mono font-semibold">
                      {movie.ageRating}
                    </Badge>
                  </>
                )}
                {movie.badge && (
                  <Badge
                    variant="outline"
                    className="border-amber-500/40 bg-amber-500/15 font-semibold text-amber-700 dark:border-amber-400/35 dark:bg-amber-400/15 dark:text-amber-300"
                  >
                    {movie.badge}
                  </Badge>
                )}
                {isSeries(movie) && (
                  <>
                    <span className="text-muted-foreground/50">·</span>
                    <Badge
                      variant="outline"
                      className="gap-1 border-primary/30 bg-primary/10 text-primary"
                    >
                      <Tv className="size-3.5" />
                      Series · {formatSeasonsCount(movie.seasons.length)}
                    </Badge>
                  </>
                )}
                {activeTrailer.durationSeconds > 0 && (
                  <>
                    <span className="text-muted-foreground/50">·</span>
                    <span className="inline-flex items-center gap-1.5 text-sm font-medium tabular-nums text-muted-foreground">
                      <Clock className="size-4" />
                      {activeTrailer.durationSeconds.toFixed(1)}s trailer
                    </span>
                  </>
                )}
              </div>

              <h1 className="text-2xl font-bold tracking-tight text-foreground sm:text-3xl md:text-4xl">
                {movie.title}
              </h1>

              {movie.directorCredit && (
                <p className="text-xs font-semibold uppercase tracking-widest text-muted-foreground">
                  {movie.directorCredit}
                </p>
              )}

              {activeTrailer.tagline && (
                <p className="text-sm font-semibold uppercase tracking-widest text-primary sm:text-base">
                  {activeTrailer.tagline}
                </p>
              )}

              {movie.synopsis && (
                <p className="max-w-3xl pt-1 text-base leading-relaxed text-foreground/85">
                  {movie.synopsis}
                </p>
              )}
            </div>

            <LikesBadge
              count={movie.likes}
              className="h-9 px-3.5 text-sm sm:h-10 sm:px-4 sm:text-base"
            />
          </div>

          <div className="flex flex-wrap gap-2">
            {movie.genres.map((genre) => (
              <Badge key={genre.id} variant="secondary">
                {genre.name}
              </Badge>
            ))}
          </div>

          <Separator />

          <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
            <div className="flex items-start gap-3">
              <Users className="mt-0.5 size-5 shrink-0 text-muted-foreground" />
              <div className="flex flex-col gap-1">
                <span className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                  Cast
                </span>
                <p className="text-base leading-relaxed text-foreground">
                  {movie.actors.join(', ')}
                </p>
              </div>
            </div>

            <div className="flex items-start gap-3">
              <Film className="mt-0.5 size-5 shrink-0 text-muted-foreground" />
              <div className="flex flex-col gap-1">
                <span className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                  Director
                </span>
                <p className="text-base text-foreground">
                  {movie.director || '—'}
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>

      {isSeries(movie) && (
        <section className="mac-card rounded-2xl p-4 sm:rounded-3xl sm:p-6">
          <SeasonsBrowser
            seasons={movie.seasons}
            selectedSeason={selectedSeason}
            onSelectSeason={setSelectedSeason}
          />
        </section>
      )}

      <section className="flex flex-col gap-3 sm:gap-4">
        <div className="flex items-center justify-between gap-3">
          <h2 className="text-xl font-semibold tracking-tight text-foreground sm:text-2xl">
            Reviews
          </h2>
          <Badge variant="secondary" className="tabular-nums">
            {movie.reviews.length}
          </Badge>
        </div>

        <ReviewsList reviews={movie.reviews} />
      </section>
    </article>
  )
}
