import type { ReactNode } from 'react'
import { Separator } from '@/components/ui/separator'
import { LocaleSelect } from '@/features/locale-selector'
import type { GenerationParams, ViewMode } from '../model/types'
import { RangeNumberControl } from './RangeNumberControl'
import { SeedControl } from './SeedControl'
import { ViewModeToggle } from './ViewModeToggle'

interface GenerationToolbarProps {
  params: GenerationParams
  onLocaleChange: (locale: string) => void
  onSeedChange: (seed: string) => void
  onLikesChange: (likes: number) => void
  onReviewsChange: (reviews: number) => void
  onViewChange: (view: ViewMode) => void
  exportSlot?: ReactNode
}

export function GenerationToolbar({
  params,
  onLocaleChange,
  onSeedChange,
  onLikesChange,
  onReviewsChange,
  onViewChange,
  exportSlot,
}: GenerationToolbarProps) {
  return (
    <div className="rounded-2xl border border-border bg-card p-4 shadow-sm sm:px-5 sm:py-4">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4 xl:flex xl:flex-nowrap xl:items-end xl:gap-5">
        <div className="flex min-w-0 flex-col gap-1.5 xl:shrink-0">
          <span className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
            Region
          </span>
          <LocaleSelect value={params.locale} onChange={onLocaleChange} />
        </div>

        <Separator
          orientation="vertical"
          className="hidden h-12 shrink-0 xl:block"
        />

        <div className="min-w-0 xl:shrink-0">
          <SeedControl value={params.seed} onChange={onSeedChange} />
        </div>

        <Separator
          orientation="vertical"
          className="hidden h-12 shrink-0 xl:block"
        />

        <div className="min-w-0 xl:shrink-0">
          <RangeNumberControl
            id="likes-input"
            label="Likes"
            value={params.likes}
            onChange={onLikesChange}
          />
        </div>

        <div className="min-w-0 xl:shrink-0">
          <RangeNumberControl
            id="reviews-input"
            label="Reviews"
            value={params.reviews}
            onChange={onReviewsChange}
          />
        </div>

        <Separator
          orientation="vertical"
          className="hidden h-12 shrink-0 xl:block"
        />

        <div className="flex flex-col gap-3 sm:col-span-2 sm:flex-row sm:items-end sm:justify-between lg:col-span-4 xl:ml-auto xl:w-auto xl:shrink-0 xl:justify-end">
          <ViewModeToggle value={params.view} onChange={onViewChange} />
          {exportSlot}
        </div>
      </div>
    </div>
  )
}
