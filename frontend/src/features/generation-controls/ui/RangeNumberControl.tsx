import { useEffect, useState } from 'react'
import { Input } from '@/components/ui/input'
import { Slider } from '@/components/ui/slider'
import { useDebounce } from '@/shared/hooks'
import {
  AVERAGE_MAX,
  AVERAGE_MIN,
  AVERAGE_STEP,
  clampAverage,
} from '../model/seed'

interface RangeNumberControlProps {
  id: string
  label: string
  value: number
  onChange: (value: number) => void
}

export function RangeNumberControl({
  id,
  label,
  value,
  onChange,
}: RangeNumberControlProps) {
  const [prevValue, setPrevValue] = useState(value)
  const [numericValue, setNumericValue] = useState(value)
  const [inputText, setInputText] = useState(value.toFixed(1))
  const debouncedValue = useDebounce(numericValue, 200)

  if (prevValue !== value) {
    setPrevValue(value)
    setNumericValue(value)
    setInputText(value.toFixed(1))
  }

  useEffect(() => {
    if (debouncedValue !== numericValue || debouncedValue === value) return
    onChange(debouncedValue)
  }, [debouncedValue, numericValue, onChange, value])

  const handleSliderChange = (next: number | readonly number[]) => {
    const raw = Array.isArray(next) ? next[0] : next
    const clamped = clampAverage(raw)
    setNumericValue(clamped)
    setInputText(clamped.toFixed(1))
  }

  const handleInputChange = (rawText: string) => {
    setInputText(rawText)
    if (rawText.trim() === '') return
    const parsed = Number(rawText)
    if (!Number.isFinite(parsed)) return
    setNumericValue(clampAverage(parsed))
  }

  const handleBlur = () => {
    const parsed = Number(inputText)
    const clamped = Number.isFinite(parsed) ? clampAverage(parsed) : value
    setNumericValue(clamped)
    setInputText(clamped.toFixed(1))
    if (clamped !== value) {
      onChange(clamped)
    }
  }

  return (
    <div className="flex w-full flex-col gap-2 xl:min-w-44">
      <div className="flex items-center justify-between gap-3">
        <label
          htmlFor={id}
          className="text-xs font-semibold uppercase tracking-wide text-muted-foreground"
        >
          {label}
        </label>
        <Input
          id={id}
          type="number"
          min={AVERAGE_MIN}
          max={AVERAGE_MAX}
          step={AVERAGE_STEP}
          value={inputText}
          onChange={(event) => handleInputChange(event.target.value)}
          onBlur={handleBlur}
          className="h-8 w-20 px-2.5 text-right font-mono text-sm tabular-nums"
        />
      </div>
      <Slider
        value={[numericValue]}
        min={AVERAGE_MIN}
        max={AVERAGE_MAX}
        step={AVERAGE_STEP}
        onValueChange={handleSliderChange}
        aria-label={label}
      />
    </div>
  )
}
