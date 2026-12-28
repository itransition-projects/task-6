import { apiClient } from '@/shared/api'
import type { LocaleInfo } from '../model/types'

export async function fetchLocales(signal?: AbortSignal): Promise<LocaleInfo[]> {
  const response = await apiClient.get<LocaleInfo[]>('/locales', { signal })
  return response.data
}
