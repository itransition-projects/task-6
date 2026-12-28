const INVALID_FILENAME_CHARS = /[\\/:*?"<>|]/g

function stripControlChars(value: string): string {
  let result = ''
  for (let i = 0; i < value.length; i += 1) {
    result += value.charCodeAt(i) < 32 ? ' ' : value[i]
  }
  return result
}

export function sanitizeFileName(raw: string, fallback: string): string {
  const cleaned = stripControlChars(raw)
    .replace(INVALID_FILENAME_CHARS, ' ')
    .replace(/\s+/g, ' ')
    .trim()
    .replace(/[. ]+$/, '')

  if (!cleaned) return fallback
  return cleaned.slice(0, 120)
}

export function createUniqueVideoFileName(
  title: string,
  index: number,
  usedNames: Set<string>,
): string {
  const base = sanitizeFileName(title, `movie-${index}`)
  const candidate = `${base}.mp4`
  const key = candidate.toLowerCase()

  if (!usedNames.has(key)) {
    usedNames.add(key)
    return candidate
  }

  const deduped = `${base} (${index}).mp4`
  usedNames.add(deduped.toLowerCase())
  return deduped
}
