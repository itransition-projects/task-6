import { ChevronLeft, ChevronRight } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'

interface TablePaginationProps {
  page: number
  onPageChange: (page: number) => void
  disabled?: boolean
}

function getVisiblePages(current: number): number[] {
  const start = Math.max(1, current - 2)
  const end = start + 4
  const pages: number[] = []
  for (let p = start; p <= end; p += 1) {
    pages.push(p)
  }
  return pages
}

export function TablePagination({
  page,
  onPageChange,
  disabled = false,
}: TablePaginationProps) {
  const visiblePages = getVisiblePages(page)
  const showFirst = visiblePages[0] > 1
  const showLeadingEllipsis = visiblePages[0] > 2

  return (
    <nav
      aria-label="Table pagination"
      className="flex flex-col items-center gap-3 border-t border-border/80 bg-muted/30 px-4 py-3.5 sm:flex-row sm:justify-between sm:gap-4 sm:px-5 sm:py-4"
    >
      <p className="hidden text-sm font-medium text-muted-foreground tabular-nums sm:block">
        Page <span className="font-semibold text-foreground">{page}</span>
      </p>

      <div className="flex w-full items-center justify-between gap-2 sm:hidden">
        <Button
          variant="outline"
          size="sm"
          disabled={disabled || page <= 1}
          onClick={() => onPageChange(page - 1)}
          className="bg-card/80"
        >
          <ChevronLeft className="size-4" />
          Prev
        </Button>

        <span className="text-sm font-medium text-muted-foreground tabular-nums">
          Page <span className="font-semibold text-foreground">{page}</span>
        </span>

        <Button
          variant="outline"
          size="sm"
          disabled={disabled}
          onClick={() => onPageChange(page + 1)}
          className="bg-card/80"
        >
          Next
          <ChevronRight className="size-4" />
        </Button>
      </div>

      <div className="hidden items-center gap-1.5 sm:flex">
        <Button
          variant="outline"
          size="sm"
          disabled={disabled || page <= 1}
          onClick={() => onPageChange(page - 1)}
          className="bg-card/80"
        >
          <ChevronLeft className="size-4" />
          Prev
        </Button>

        {showFirst && (
          <Button
            variant="ghost"
            size="sm"
            disabled={disabled}
            onClick={() => onPageChange(1)}
            className="min-w-9 tabular-nums"
          >
            1
          </Button>
        )}

        {showLeadingEllipsis && (
          <span className="px-1.5 text-sm text-muted-foreground select-none">
            …
          </span>
        )}

        {visiblePages.map((pageNumber) => {
          const isActive = pageNumber === page
          return (
            <Button
              key={pageNumber}
              variant={isActive ? 'default' : 'ghost'}
              size="sm"
              disabled={disabled}
              aria-current={isActive ? 'page' : undefined}
              onClick={() => onPageChange(pageNumber)}
              className={cn(
                'min-w-9 tabular-nums',
                isActive && 'pointer-events-none shadow-xs',
              )}
            >
              {pageNumber}
            </Button>
          )
        })}

        <span className="px-1.5 text-sm text-muted-foreground select-none">
          …
        </span>

        <Button
          variant="outline"
          size="sm"
          disabled={disabled}
          onClick={() => onPageChange(page + 1)}
          className="bg-card/80"
        >
          Next
          <ChevronRight className="size-4" />
        </Button>
      </div>
    </nav>
  )
}
