export const UINT64_MAX = 18446744073709551615n
export const AVERAGE_MIN = 0
export const AVERAGE_MAX = 10
export const AVERAGE_STEP = 0.1

export function isValidSeed(raw: string): boolean {
  if (!/^\d+$/.test(raw)) return false
  const parsed = BigInt(raw)
  return parsed >= 0n && parsed <= UINT64_MAX
}

export function normalizeSeed(raw: string, fallback: string): string {
  const digits = raw.replace(/\D/g, '')
  if (!digits) return fallback
  const trimmed = digits.replace(/^0+/, '') || '0'
  const parsed = BigInt(trimmed)
  if (parsed > UINT64_MAX) return UINT64_MAX.toString()
  return parsed.toString()
}

export function generateRandomSeed(): string {
  const buffer = new BigUint64Array(1)
  crypto.getRandomValues(buffer)
  return buffer[0].toString()
}

export function clampAverage(value: number): number {
  if (!Number.isFinite(value)) return AVERAGE_MIN
  const clamped = Math.min(AVERAGE_MAX, Math.max(AVERAGE_MIN, value))
  return Math.round(clamped * 10) / 10
}
