import { useEffect, useRef, type RefObject } from 'react'

interface UseIntersectionObserverOptions {
  enabled?: boolean
  rootMargin?: string
  threshold?: number | number[]
  onIntersect: () => void
}

export function useIntersectionObserver<T extends Element = HTMLDivElement>({
  enabled = true,
  rootMargin = '320px 0px',
  threshold = 0,
  onIntersect,
}: UseIntersectionObserverOptions): RefObject<T | null> {
  const targetRef = useRef<T | null>(null)
  const onIntersectRef = useRef(onIntersect)

  useEffect(() => {
    onIntersectRef.current = onIntersect
  }, [onIntersect])

  useEffect(() => {
    const node = targetRef.current
    if (!enabled || !node) return

    const observer = new IntersectionObserver(
      (entries) => {
        if (entries.some((entry) => entry.isIntersecting)) {
          onIntersectRef.current()
        }
      },
      { rootMargin, threshold },
    )

    observer.observe(node)
    return () => observer.disconnect()
  }, [enabled, rootMargin, threshold])

  return targetRef
}
