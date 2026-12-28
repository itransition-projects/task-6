import { getTrailerUrl, type Movie } from '@/features/movies'
import { createUniqueVideoFileName, sanitizeFileName } from './fileName'

export interface ExportZipProgress {
  completed: number
  total: number
  currentTitle: string
  stage: 'downloading' | 'archiving'
}

interface ExportTrailersZipOptions {
  movies: Movie[]
  locale: string
  seed: string
  page: number
  signal: AbortSignal
  onProgress: (progress: ExportZipProgress) => void
}

const CONCURRENCY = 2

function triggerDownload(blob: Blob, fileName: string) {
  const objectUrl = URL.createObjectURL(blob)
  const anchor = document.createElement('a')
  anchor.href = objectUrl
  anchor.download = fileName
  document.body.appendChild(anchor)
  anchor.click()
  anchor.remove()
  window.setTimeout(() => URL.revokeObjectURL(objectUrl), 10_000)
}

export async function exportTrailersZip({
  movies,
  locale,
  seed,
  page,
  signal,
  onProgress,
}: ExportTrailersZipOptions): Promise<void> {
  if (movies.length === 0) return

  const { default: JSZip } = await import('jszip')

  if (signal.aborted) {
    throw new DOMException('Export cancelled', 'AbortError')
  }

  const zip = new JSZip()
  const usedNames = new Set<string>()
  const total = movies.length
  let nextIndex = 0
  let completed = 0

  const workerController = new AbortController()
  const onParentAbort = () => workerController.abort()
  signal.addEventListener('abort', onParentAbort, { once: true })

  const worker = async () => {
    try {
      while (nextIndex < total) {
        if (workerController.signal.aborted) {
          throw new DOMException('Export cancelled', 'AbortError')
        }

        const current = movies[nextIndex]
        nextIndex += 1

        onProgress({
          completed,
          total,
          currentTitle: current.title,
          stage: 'downloading',
        })

        const url = getTrailerUrl(current.index, locale, seed)
        const response = await fetch(url, { signal: workerController.signal })

        if (!response.ok) {
          throw new Error(
            `Failed to download trailer for "${current.title}" (${response.status})`,
          )
        }

        const blob = await response.blob()
        if (workerController.signal.aborted) {
          throw new DOMException('Export cancelled', 'AbortError')
        }

        const fileName = createUniqueVideoFileName(
          current.title,
          current.index,
          usedNames,
        )
        zip.file(fileName, blob)

        completed += 1
        onProgress({
          completed,
          total,
          currentTitle: current.title,
          stage: 'downloading',
        })
      }
    } catch (err) {
      workerController.abort()
      throw err
    }
  }

  try {
    const workerCount = Math.min(CONCURRENCY, total)
    await Promise.all(Array.from({ length: workerCount }, () => worker()))
  } finally {
    signal.removeEventListener('abort', onParentAbort)
  }

  if (signal.aborted) {
    throw new DOMException('Export cancelled', 'AbortError')
  }

  onProgress({
    completed: total,
    total,
    currentTitle: '',
    stage: 'archiving',
  })

  const archiveBlob = await zip.generateAsync({
    type: 'blob',
    compression: 'STORE',
  })

  if (signal.aborted) {
    throw new DOMException('Export cancelled', 'AbortError')
  }

  const archiveName = sanitizeFileName(
    `trailers-${locale}-seed-${seed}-page-${page}`,
    `trailers-page-${page}`,
  )
  triggerDownload(archiveBlob, `${archiveName}.zip`)
}
