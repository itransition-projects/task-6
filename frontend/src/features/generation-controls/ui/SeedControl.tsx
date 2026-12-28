import { Dices } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { useDebounce } from '@/shared/hooks'
import { generateRandomSeed, isValidSeed, normalizeSeed } from '../model/seed'

interface SeedControlProps {
  value: string
  onChange: (seed: string) => void
}

export function SeedControl({ value, onChange }: SeedControlProps) {
  const [prevValue, setPrevValue] = useState(value)
  const [draft, setDraft] = useState(value)
  const debouncedDraft = useDebounce(draft, 300)

  if (prevValue !== value) {
    setPrevValue(value)
    setDraft(value)
  }

  useEffect(() => {
    if (debouncedDraft !== draft || debouncedDraft === value) return
    if (isValidSeed(debouncedDraft)) {
      onChange(normalizeSeed(debouncedDraft, value))
    }
  }, [debouncedDraft, draft, onChange, value])

  const handleRandom = () => {
    const next = generateRandomSeed()
    setDraft(next)
    onChange(next)
  }

  const handleBlur = () => {
    if (!isValidSeed(draft)) {
      setDraft(value)
      return
    }
    const normalized = normalizeSeed(draft, value)
    setDraft(normalized)
    if (normalized !== value) {
      onChange(normalized)
    }
  }

  return (
    <div className="flex w-full flex-col gap-1.5 xl:min-w-56">
      <label
        htmlFor="seed-input"
        className="text-xs font-semibold uppercase tracking-wide text-muted-foreground"
      >
        Seed (uint64)
      </label>
      <div className="flex items-center gap-2">
        <Input
          id="seed-input"
          type="text"
          inputMode="numeric"
          value={draft}
          onChange={(event) => {
            const digitsOnly = event.target.value.replace(/\D/g, '')
            setDraft(digitsOnly)
          }}
          onBlur={handleBlur}
          aria-invalid={draft.length > 0 && !isValidSeed(draft)}
          placeholder="42"
          className="font-mono tabular-nums"
        />
        <Button
          type="button"
          variant="outline"
          size="icon"
          onClick={handleRandom}
          title="Generate random 64-bit seed"
          aria-label="Generate random seed"
          className="shrink-0 bg-card/80"
        >
          <Dices className="size-5" />
        </Button>
      </div>
    </div>
  )
}
