import { useQuery } from '@tanstack/react-query'
import { fetchLocales } from './localesApi'

export const localesQueryKey = ['locales'] as const

export function useLocales() {
  return useQuery({
    queryKey: localesQueryKey,
    queryFn: ({ signal }) => fetchLocales(signal),
    staleTime: 10 * 60_000,
    gcTime: 30 * 60_000,
  })
}
