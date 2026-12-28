import { Heart } from 'lucide-react'
import { cn } from '@/lib/utils'

interface LikesBadgeProps {
  count: number
  className?: string
}

export function LikesBadge({ count, className }: LikesBadgeProps) {
  return (
    <span
      className={cn(
        'inline-flex h-8 items-center gap-2 rounded-full border border-rose-500/25 bg-rose-500/10 px-3.5 text-sm font-semibold tabular-nums text-rose-600 dark:border-rose-400/30 dark:bg-rose-400/15 dark:text-rose-300',
        className,
      )}
    >
      <Heart className="size-4 fill-current" />
      <span>{count}</span>
      <span className="font-normal text-rose-600/80 dark:text-rose-300/80">
        {count === 1 ? 'like' : 'likes'}
      </span>
    </span>
  )
}
