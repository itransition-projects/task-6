import axios from 'axios'

const baseURL = import.meta.env.VITE_API_BASE_URL || '/api'

export const apiClient = axios.create({
  baseURL,
  timeout: 30_000,
  headers: {
    Accept: 'application/json',
  },
})

function extractErrorMessage(data: unknown): string | undefined {
  if (typeof data !== 'object' || data === null) {
    return undefined
  }

  const record = data as {
    detail?: unknown
    errors?: Record<string, unknown>
    title?: unknown
  }

  if (typeof record.detail === 'string' && record.detail.trim().length > 0) {
    return record.detail
  }

  if (record.errors && typeof record.errors === 'object') {
    const messages = Object.values(record.errors).flatMap((entry) =>
      Array.isArray(entry)
        ? entry.filter((item): item is string => typeof item === 'string' && item.trim().length > 0)
        : [],
    )
    if (messages.length > 0) {
      return messages.join(' ')
    }
  }

  if (typeof record.title === 'string' && record.title.trim().length > 0) {
    return record.title
  }

  return undefined
}

apiClient.interceptors.response.use(
  (response) => response,
  (error: unknown) => {
    if (axios.isAxiosError(error)) {
      const status = error.response?.status
      const message = extractErrorMessage(error.response?.data)

      if (message) {
        error.message = message
      } else if (status) {
        error.message = `Request failed with status ${status}`
      }
    }
    return Promise.reject(error)
  },
)

export function getApiErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    return error.message || 'Network request failed'
  }
  if (error instanceof Error) {
    return error.message
  }
  return 'Unexpected error occurred'
}
