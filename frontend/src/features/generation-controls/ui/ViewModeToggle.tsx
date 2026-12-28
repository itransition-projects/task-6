import { LayoutGrid, Table2 } from 'lucide-react'
import { cn } from '@/lib/utils'
import type { ViewMode } from '../model/types'

interface ViewModeToggleProps {
  value: ViewMode
  onChange: (value: ViewMode) => void
}

const OPTIONS: ReadonlyArray<{
  value: ViewMode
  label: string
  Icon: typeof Table2
}> = [
  { value: 'table', label: 'Table', Icon: Table2 },
  { value: 'gallery', label: 'Gallery', Icon: LayoutGrid },
]

export function ViewModeToggle({ value, onChange }: ViewModeToggleProps) {
  return (
    <div className="flex w-full flex-col gap-1.5 sm:w-auto">
      <span className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
        View
      </span>
      <div
        role="tablist"
        aria-label="Display mode"
        className="inline-flex h-10 w-full items-center rounded-xl border border-border/80 bg-muted/80 p-1 sm:w-auto"
      >
        {OPTIONS.map(({ value: optionValue, label, Icon }) => {
          const active = value === optionValue
          return (
            <button
              key={optionValue}
              type="button"
              role="tab"
              aria-selected={active}
              onClick={() => onChange(optionValue)}
              className={cn(
                'inline-flex h-8 flex-1 items-center justify-center gap-2 rounded-lg px-3.5 text-sm font-medium transition-all select-none cursor-pointer sm:flex-initial',
                active
                  ? 'bg-card text-foreground shadow-sm ring-1 ring-black/5 dark:ring-white/10'
                  : 'text-muted-foreground hover:text-foreground',
              )}
            >
              <Icon className="size-4" />
              {label}
            </button>
          )
        })}
      </div>
    </div>
  )
}
