import { useId } from 'react'
import { cn } from '@/lib/utils'

interface BrandLogoProps {
  className?: string
  showWordmark?: boolean
}

export function BrandLogo({ className, showWordmark = true }: BrandLogoProps) {
  const idPrefix = useId()
  const bgGradientId = `${idPrefix}-bg`
  const sheenGradientId = `${idPrefix}-sheen`
  const rimGradientId = `${idPrefix}-rim`
  const backPlayId = `${idPrefix}-back`

  return (
    <span className={cn('inline-flex items-center gap-2.5 sm:gap-3', className)}>
      <svg
        viewBox="0 0 40 40"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
        className="size-8 shrink-0 drop-shadow-sm sm:size-9"
      >
        <defs>
          <linearGradient
            id={bgGradientId}
            x1="4"
            y1="2"
            x2="36"
            y2="38"
            gradientUnits="userSpaceOnUse"
          >
            <stop offset="0%" stopColor="#38BDF8" />
            <stop offset="42%" stopColor="#2563EB" />
            <stop offset="100%" stopColor="#4F46E5" />
          </linearGradient>
          <radialGradient
            id={sheenGradientId}
            cx="0"
            cy="0"
            r="1"
            gradientUnits="userSpaceOnUse"
            gradientTransform="translate(13 8) rotate(52) scale(26)"
          >
            <stop offset="0%" stopColor="#FFFFFF" stopOpacity="0.42" />
            <stop offset="65%" stopColor="#FFFFFF" stopOpacity="0" />
          </radialGradient>
          <linearGradient
            id={rimGradientId}
            x1="0"
            y1="0"
            x2="0"
            y2="40"
            gradientUnits="userSpaceOnUse"
          >
            <stop offset="0%" stopColor="#FFFFFF" stopOpacity="0.55" />
            <stop offset="100%" stopColor="#FFFFFF" stopOpacity="0.12" />
          </linearGradient>
          <linearGradient
            id={backPlayId}
            x1="10"
            y1="11"
            x2="24"
            y2="29"
            gradientUnits="userSpaceOnUse"
          >
            <stop offset="0%" stopColor="#BAE6FD" stopOpacity="0.92" />
            <stop offset="100%" stopColor="#7DD3FC" stopOpacity="0.65" />
          </linearGradient>
        </defs>

        <rect width="40" height="40" rx="11" fill={`url(#${bgGradientId})`} />
        <rect width="40" height="40" rx="11" fill={`url(#${sheenGradientId})`} />
        <rect
          x="0.75"
          y="0.75"
          width="38.5"
          height="38.5"
          rx="10.25"
          stroke={`url(#${rimGradientId})`}
          strokeWidth="1.5"
        />

        <path
          d="M11.6 12.6C11.6 11.4 12.92 10.67 13.94 11.3L24.9 18.08C25.86 18.67 25.86 20.07 24.9 20.66L13.94 27.44C12.92 28.07 11.6 27.34 11.6 26.14V12.6Z"
          fill={`url(#${backPlayId})`}
        />
        <path
          d="M18.6 12.8C18.6 11.6 19.92 10.87 20.94 11.5L31.4 18.08C32.36 18.68 32.36 20.06 31.4 20.66L20.94 27.24C19.92 27.87 18.6 27.14 18.6 25.94V12.8Z"
          fill="#FFFFFF"
        />
      </svg>

      {showWordmark && (
        <span className="truncate text-base font-bold tracking-tight text-foreground sm:text-lg">
          TueTue
          <span className="font-semibold text-primary">Player</span>
        </span>
      )}
    </span>
  )
}
