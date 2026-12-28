import type { Movie } from '../model/types'

export function isSeries(movie: Movie): boolean {
  return movie.kind === 'Series' && movie.seasons.length > 0
}

export function formatYearRange(movie: Movie): string {
  if (!isSeries(movie)) return String(movie.year)
  const lastYear = movie.seasons[movie.seasons.length - 1]?.year ?? movie.year
  return lastYear > movie.year ? `${movie.year}–${lastYear}` : String(movie.year)
}

export function formatSeasonsCount(count: number): string {
  return `${count} ${count === 1 ? 'season' : 'seasons'}`
}
