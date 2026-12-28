import { Monitor, Moon, Sun } from 'lucide-react'
import { Link, Outlet } from 'react-router-dom'
import { useTheme, type Theme } from '@/app/providers'
import { cn } from '@/lib/utils'
import { BrandLogo } from '@/shared/ui/BrandLogo'

const THEME_OPTIONS: ReadonlyArray<{
  value: Theme
  label: string
  Icon: typeof Sun
}> = [
  { value: 'light', label: 'Light theme', Icon: Sun },
  { value: 'system', label: 'System theme', Icon: Monitor },
  { value: 'dark', label: 'Dark theme', Icon: Moon },
]

export function AppLayout() {
  const { theme, setTheme } = useTheme()

  return (
    <div className="min-h-svh bg-background text-foreground flex flex-col">
      <header className="sticky top-0 z-40 h-14 border-b border-border/80 mac-glass sm:h-16">
        <div className="mx-auto flex h-full max-w-[1440px] items-center justify-between gap-3 px-4 sm:px-6 lg:px-8">
          <Link
            to="/"
            aria-label="TueTuePlayer home"
            className="min-w-0 hover:opacity-85 transition-opacity"
          >
            <BrandLogo />
          </Link>

          <div
            role="radiogroup"
            aria-label="Theme"
            className="inline-flex h-9 shrink-0 items-center rounded-xl border border-border/80 bg-muted/80 p-1 sm:h-10"
          >
            {THEME_OPTIONS.map(({ value, label, Icon }) => {
              const active = theme === value
              return (
                <button
                  key={value}
                  type="button"
                  role="radio"
                  aria-checked={active}
                  aria-label={label}
                  title={label}
                  onClick={() => setTheme(value)}
                  className={cn(
                    'inline-flex size-7 items-center justify-center rounded-lg transition-all cursor-pointer sm:size-8',
                    active
                      ? 'bg-card text-foreground shadow-sm ring-1 ring-black/5 dark:ring-white/10'
                      : 'text-muted-foreground hover:text-foreground',
                  )}
                >
                  <Icon className="size-4" />
                </button>
              )
            })}
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-[1440px] flex-1 px-4 py-4 sm:px-6 sm:py-6 lg:px-8 lg:py-7">
        <Outlet />
      </main>
    </div>
  )
}
