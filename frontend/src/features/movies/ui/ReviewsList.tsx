import { ChevronDown, ChevronUp, MessageSquare, Star } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { cn } from '@/lib/utils'
import type { Review } from '../model/types'

interface ReviewsListProps {
  reviews: Review[]
  className?: string
}

const RATING_STARS = [1, 2, 3, 4, 5] as const

function ReviewCard({ review }: { review: Review }) {
  const [expanded, setExpanded] = useState(false)
  const [canExpand, setCanExpand] = useState(false)
  const textRef = useRef<HTMLParagraphElement | null>(null)

  useEffect(() => {
    const element = textRef.current
    if (!element || expanded) return

    const checkOverflow = () => {
      setCanExpand(element.scrollHeight > element.clientHeight + 1)
    }

    checkOverflow()

    const observer = new ResizeObserver(checkOverflow)
    observer.observe(element)
    return () => observer.disconnect()
  }, [review.text, expanded])

  return (
    <li className="rounded-xl border border-border/80 bg-card/80 p-4 shadow-xs">
      <div className="mb-2 flex items-center justify-between gap-3">
        <div className="flex min-w-0 flex-wrap items-baseline gap-x-2">
          <span className="text-[15px] font-semibold text-foreground">
            {review.author}
          </span>
          {review.company && (
            <span className="truncate text-xs italic text-muted-foreground">
              {review.company}
            </span>
          )}
        </div>
        <span
          aria-label={`${review.rating} out of 5 stars`}
          className="inline-flex items-center gap-0.5"
        >
          {RATING_STARS.map((star) => (
            <Star
              key={star}
              className={cn(
                'size-4',
                star <= review.rating
                  ? 'fill-amber-400 text-amber-500 dark:fill-amber-400 dark:text-amber-400'
                  : 'text-muted-foreground/30',
              )}
            />
          ))}
        </span>
      </div>
      <p
        ref={textRef}
        className={cn(
          'text-[15px] leading-relaxed text-muted-foreground',
          !expanded && 'line-clamp-4',
        )}
      >
        {review.text}
      </p>
      {canExpand && (
        <button
          type="button"
          onClick={() => setExpanded((prev) => !prev)}
          className="mt-3 inline-flex items-center gap-1.5 rounded-full border border-border/80 bg-muted/60 px-3 py-1 text-xs font-semibold text-foreground transition-colors hover:bg-accent hover:text-accent-foreground cursor-pointer"
        >
          {expanded ? (
            <>
              <ChevronUp className="size-3.5" />
              Show less
            </>
          ) : (
            <>
              <ChevronDown className="size-3.5" />
              Show more
            </>
          )}
        </button>
      )}
    </li>
  )
}

export function ReviewsList({ reviews, className }: ReviewsListProps) {
  if (reviews.length === 0) {
    return (
      <div
        className={cn(
          'flex items-center gap-3 rounded-xl border border-dashed border-border bg-muted/40 px-4 py-5 text-[15px] text-muted-foreground',
          className,
        )}
      >
        <MessageSquare className="size-5 shrink-0 opacity-70" />
        <span>No reviews for this movie.</span>
      </div>
    )
  }

  return (
    <ul className={cn('flex flex-col gap-3', className)}>
      {reviews.map((review, idx) => (
        <ReviewCard key={`${review.author}-${idx}`} review={review} />
      ))}
    </ul>
  )
}
