import { Globe } from 'lucide-react'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Skeleton } from '@/components/ui/skeleton'
import { cn } from '@/lib/utils'
import { useLocales } from '../api/useLocales'

interface LocaleSelectProps {
  value: string
  onChange: (code: string) => void
  className?: string
  disabled?: boolean
}

export function LocaleSelect({
  value,
  onChange,
  className,
  disabled = false,
}: LocaleSelectProps) {
  const { data: locales, isLoading, isError } = useLocales()

  if (isLoading) {
    return <Skeleton className={cn('h-10 w-full rounded-lg xl:w-52', className)} />
  }

  if (isError || !locales || locales.length === 0) {
    return (
      <div
        className={cn(
          'flex h-10 w-full items-center gap-2 rounded-lg border border-destructive/40 bg-destructive/10 px-3.5 text-sm text-destructive xl:w-52',
          className,
        )}
      >
        <Globe className="size-4 shrink-0" />
        <span className="truncate">Locales unavailable</span>
      </div>
    )
  }

  const selected = locales.find((locale) => locale.code === value)

  return (
    <Select
      value={value}
      disabled={disabled}
      onValueChange={(next) => {
        if (typeof next === 'string' && next.length > 0) {
          onChange(next)
        }
      }}
    >
      <SelectTrigger
        aria-label="Language and region"
        className={cn('w-full justify-between xl:w-52 xl:min-w-44', className)}
      >
        <span className="flex min-w-0 items-center gap-2">
          <Globe className="size-4 shrink-0 text-muted-foreground" />
          <SelectValue placeholder="Select region">
            {selected ? selected.displayName : value}
          </SelectValue>
        </span>
      </SelectTrigger>
      <SelectContent align="start">
        {locales.map((locale) => (
          <SelectItem key={locale.code} value={locale.code}>
            {locale.displayName}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  )
}
