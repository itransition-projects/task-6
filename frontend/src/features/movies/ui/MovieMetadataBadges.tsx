import { Badge } from '@/components/ui/badge'

interface MovieMetadataBadgesProps {
  runtimeMinutes: number
  ageRating: string
  badge: string | null
  showSeparators?: boolean
}

export function MovieMetadataBadges({
  runtimeMinutes,
  ageRating,
  badge,
  showSeparators = false,
}: MovieMetadataBadgesProps) {
  return (
    <>
      {runtimeMinutes > 0 && (
        <>
          {showSeparators && <span className="text-muted-foreground/50">·</span>}
          {showSeparators ? (
            <span className="text-sm font-medium tabular-nums text-muted-foreground">
              {runtimeMinutes} min
            </span>
          ) : (
            <Badge variant="outline" className="tabular-nums">
              {runtimeMinutes} min
            </Badge>
          )}
        </>
      )}
      {ageRating && (
        <>
          {showSeparators && <span className="text-muted-foreground/50">·</span>}
          <Badge variant="outline" className="font-mono font-semibold">
            {ageRating}
          </Badge>
        </>
      )}
      {badge && (
        <Badge
          variant="outline"
          className="border-amber-500/40 bg-amber-500/15 font-semibold text-amber-700 dark:border-amber-400/35 dark:bg-amber-400/15 dark:text-amber-300"
        >
          {badge}
        </Badge>
      )}
    </>
  )
}
