import { useCallback, useEffect, useRef, useState } from 'react'
import type { Movie } from '@/features/movies'
import {
  exportTrailersZip,
  type ExportZipProgress,
} from '../lib/exportTrailersZip'

interface StartExportParams {
  movies: Movie[]
  locale: string
  seed: string
  page: number
}

export function useExportZip() {
  const [isExporting, setIsExporting] = useState(false)
  const [progress, setProgress] = useState<ExportZipProgress | null>(null)
  const [error, setError] = useState<string | null>(null)
  const controllerRef = useRef<AbortController | null>(null)

  const cancelExport = useCallback(() => {
    controllerRef.current?.abort()
    controllerRef.current = null
    setIsExporting(false)
    setProgress(null)
  }, [])

  const clearError = useCallback(() => {
    setError(null)
  }, [])

  const startExport = useCallback(async (params: StartExportParams) => {
    if (params.movies.length === 0) return

    controllerRef.current?.abort()
    const controller = new AbortController()
    controllerRef.current = controller

    setError(null)
    setIsExporting(true)
    setProgress({
      completed: 0,
      total: params.movies.length,
      currentTitle: params.movies[0].title,
      stage: 'downloading',
    })

    try {
      await exportTrailersZip({
        movies: params.movies,
        locale: params.locale,
        seed: params.seed,
        page: params.page,
        signal: controller.signal,
        onProgress: setProgress,
      })
    } catch (err) {
      if (err instanceof DOMException && err.name === 'AbortError') {
        return
      }
      setError(err instanceof Error ? err.message : 'Failed to export ZIP')
    } finally {
      if (controllerRef.current === controller) {
        controllerRef.current = null
        setIsExporting(false)
        setProgress(null)
      }
    }
  }, [])

  useEffect(() => {
    return () => {
      controllerRef.current?.abort()
    }
  }, [])

  return {
    isExporting,
    progress,
    error,
    startExport,
    cancelExport,
    clearError,
  }
}
