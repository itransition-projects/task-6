import { Film, Play, Tv } from 'lucide-react'
import { memo, useState } from 'react'
import { Link } from 'react-router-dom'
import { Badge } from '@/components/ui/badge'
import { Skeleton } from '@/components/ui/skeleton'
import { cn } from '@/lib/utils'
import { getPosterUrl } from '../api/moviesApi'
import { formatSeasonsCount, formatYearRange, isSeries } from '../lib/seriesFormat'
import type { Movie } from '../model/types'

interface MovieCardProps {
  movie: Movie
  locale: string
  seed: string
  detailUrl: string
  onOpen?: () => void
}

export const MovieCard = memo(function MovieCard({
  movie,
  locale,
  seed,
  detailUrl,
  onOpen,
}: MovieCardProps) {
  const [imageLoaded, setImageLoaded] = useState(false)
  const [imageError, setImageError] = useState(false)
  const posterUrl = getPosterUrl(movie.index, locale, seed)

  return (
    <Link
      to={detailUrl}
      onClick={onOpen}
      className="group mac-card flex h-full flex-col overflow-hidden rounded-2xl transition-all duration-200 hover:-translate-y-1 hover:shadow-lg focus-visible:outline-none focus-visible:ring-3 focus-visible:ring-ring/50"
    >
      <div className="relative aspect-video w-full overflow-hidden bg-neutral-900">
        {!imageLoaded && !imageError && (
          <Skeleton className="absolute inset-0 rounded-none bg-neutral-800/80" />
        )}

        {imageError ? (
          <div className="flex h-full w-full flex-col items-center justify-center gap-2 text-neutral-400">
            <Film className="size-8 opacity-60" />
            <span className="px-4 text-center text-sm font-medium text-neutral-300 line-clamp-2">
              {movie.title}
            </span>
          </div>
        ) : (
          <img
            src={posterUrl}
            alt={movie.title}
            loading="lazy"
            decoding="async"
            onLoad={() => setImageLoaded(true)}
            onError={() => setImageError(true)}
            className={cn(
              'h-full w-full object-cover transition-all duration-300 group-hover:scale-105',
              imageLoaded ? 'opacity-100' : 'opacity-0',
            )}
          />
        )}

        <span className="absolute top-2.5 left-2.5 inline-flex h-6 items-center rounded-full border border-white/20 bg-black/55 px-2 font-mono text-xs font-semibold tabular-nums text-white backdrop-blur-md sm:top-3 sm:left-3 sm:h-7 sm:px-2.5">
          #{movie.index}
        </span>

        <div className="absolute top-2.5 right-2.5 flex items-center gap-1.5 sm:top-3 sm:right-3">
          {movie.ageRating && (
            <span className="inline-flex h-6 items-center rounded-full border border-white/20 bg-black/55 px-2 font-mono text-[11px] font-semibold text-white backdrop-blur-md sm:h-7">
              {movie.ageRating}
            </span>
          )}
          <span className="inline-flex h-6 items-center rounded-full border border-white/20 bg-black/55 px-2 text-xs font-semibold tabular-nums text-white backdrop-blur-md sm:h-7 sm:px-2.5">
            {formatYearRange(movie)}
          </span>
        </div>

        {(movie.badge || isSeries(movie)) && (
          <div className="absolute bottom-2.5 left-2.5 flex max-w-[calc(100%-1.25rem)] flex-nowrap items-center gap-1.5 sm:bottom-3 sm:left-3 sm:max-w-[calc(100%-1.5rem)]">
            {movie.badge && (
              <span className="inline-flex h-6 min-w-0 items-center truncate rounded-full border border-amber-300/40 bg-amber-500/85 px-2 text-xs font-semibold text-neutral-950 shadow-sm backdrop-blur-md sm:h-7 sm:px-2.5">
                {movie.badge}
              </span>
            )}
            {isSeries(movie) && (
              <span className="inline-flex h-6 shrink-0 items-center gap-1.5 rounded-full border border-white/25 bg-primary/85 px-2 text-xs font-semibold text-primary-foreground shadow-sm backdrop-blur-md sm:h-7 sm:px-2.5">
                <Tv className="size-3.5" />
                Series · {formatSeasonsCount(movie.seasons.length)}
              </span>
            )}
          </div>
        )}

        <div className="pointer-events-none absolute inset-0 flex items-center justify-center bg-black/30 opacity-0 transition-opacity duration-200 group-hover:opacity-100">
          <span className="inline-flex h-11 items-center gap-2 rounded-full border border-white/30 bg-black/60 px-4 text-sm font-semibold text-white shadow-lg backdrop-blur-md">
            <Play className="size-4 fill-current" />
            Watch trailer
          </span>
        </div>
      </div>

      <div className="flex flex-1 flex-col gap-2.5 p-4 sm:gap-3 sm:p-5">
        <h3 className="text-base font-semibold leading-snug tracking-tight text-foreground line-clamp-2 group-hover:text-primary transition-colors sm:text-lg">
          {movie.title}
        </h3>

        <p className="text-sm leading-relaxed text-muted-foreground line-clamp-2">
          {movie.actors.join(', ')}
        </p>

        <div className="mt-auto flex flex-wrap gap-1.5 pt-1">
          {movie.genres.map((genre) => (
            <Badge key={genre.id} variant="secondary">
              {genre.name}
            </Badge>
          ))}
        </div>
      </div>
    </Link>
  )
})
