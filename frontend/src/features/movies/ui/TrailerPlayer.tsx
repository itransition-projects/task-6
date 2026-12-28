import { AlertCircle, Loader2, Play, RotateCcw } from 'lucide-react'
import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { cn } from '@/lib/utils'
import { getPosterUrl, getTrailerUrl } from '../api/moviesApi'

interface TrailerPlayerProps {
  index: number
  locale: string
  seed: string
  title: string
  season?: number
  className?: string
}

export function TrailerPlayer(props: TrailerPlayerProps) {
  return (
    <TrailerPlayerContent
      key={`${props.index}:${props.locale}:${props.seed}:${props.season ?? 'main'}`}
      {...props}
    />
  )
}

function TrailerPlayerContent({
  index,
  locale,
  seed,
  title,
  season,
  className,
}: TrailerPlayerProps) {
  const posterUrl = getPosterUrl(index, locale, seed, season)
  const trailerUrl = getTrailerUrl(index, locale, seed, season)

  const [isPlaying, setIsPlaying] = useState(false)
  const [posterLoaded, setPosterLoaded] = useState(false)
  const [posterError, setPosterError] = useState(false)
  const [videoLoading, setVideoLoading] = useState(false)
  const [videoError, setVideoError] = useState(false)
  const [retryCount, setRetryCount] = useState(0)

  const handlePlay = () => {
    setVideoError(false)
    setVideoLoading(true)
    setIsPlaying(true)
  }

  const handleRetry = () => {
    setVideoError(false)
    setVideoLoading(true)
    setIsPlaying(true)
    setRetryCount((prev) => prev + 1)
  }

  return (
    <div
      className={cn(
        'relative aspect-video w-full overflow-hidden rounded-2xl border border-border/80 bg-neutral-950 shadow-sm',
        className,
      )}
    >
      {isPlaying ? (
        <>
          <video
            key={`${trailerUrl}:${retryCount}`}
            src={trailerUrl}
            poster={posterUrl}
            controls
            autoPlay
            playsInline
            preload="auto"
            onLoadStart={() => setVideoLoading(true)}
            onCanPlay={() => setVideoLoading(false)}
            onPlaying={() => setVideoLoading(false)}
            onError={() => {
              setVideoLoading(false)
              setVideoError(true)
            }}
            className="h-full w-full object-contain"
          />

          {videoLoading && !videoError && (
            <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center gap-3 bg-black/45 text-white backdrop-blur-xs">
              <Loader2 className="size-9 animate-spin" />
              <span className="text-sm font-medium">Generating trailer...</span>
            </div>
          )}

          {videoError && (
            <div className="absolute inset-0 flex flex-col items-center justify-center gap-3 bg-neutral-950/90 px-4 text-center text-white">
              <AlertCircle className="size-8 text-rose-400" />
              <p className="text-[15px] font-medium">
                Could not load trailer video.
              </p>
              <Button variant="secondary" size="sm" onClick={handleRetry}>
                <RotateCcw className="size-4" />
                Retry
              </Button>
            </div>
          )}
        </>
      ) : (
        <>
          {!posterLoaded && !posterError && (
            <Skeleton className="absolute inset-0 rounded-none bg-neutral-800/80" />
          )}

          {posterError ? (
            <div className="flex h-full w-full flex-col items-center justify-center gap-2 px-6 text-center text-neutral-300">
              <AlertCircle className="size-7 opacity-70" />
              <span className="text-base font-medium">{title}</span>
              <span className="text-sm text-neutral-400">
                Poster unavailable
              </span>
            </div>
          ) : (
            <img
              src={posterUrl}
              alt={`${title} trailer freeze frame`}
              onLoad={() => setPosterLoaded(true)}
              onError={() => setPosterError(true)}
              className={cn(
                'h-full w-full object-cover transition-opacity duration-300',
                posterLoaded ? 'opacity-100' : 'opacity-0',
              )}
            />
          )}

          <div className="absolute inset-0 flex items-center justify-center bg-black/25 transition-colors hover:bg-black/35">
            <button
              type="button"
              onClick={handlePlay}
              aria-label={`Play trailer for ${title}`}
              className="group inline-flex h-12 items-center gap-2.5 rounded-full border border-white/30 bg-black/55 px-4 text-sm font-semibold text-white shadow-xl backdrop-blur-md transition-all hover:scale-105 hover:bg-black/70 active:scale-95 cursor-pointer sm:h-16 sm:gap-3 sm:px-6 sm:text-base"
            >
              <span className="flex size-8 items-center justify-center rounded-full bg-white text-neutral-950 shadow-sm transition-transform group-hover:scale-105 sm:size-10">
                <Play className="size-4 translate-x-0.5 fill-current sm:size-5" />
              </span>
              Play trailer
            </button>
          </div>
        </>
      )}
    </div>
  )
}
