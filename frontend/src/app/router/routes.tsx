import { Loader2 } from 'lucide-react'
import { lazy, Suspense } from 'react'
import { createBrowserRouter, Navigate } from 'react-router-dom'
import { AppLayout } from '@/app/layouts/AppLayout'

const CatalogPage = lazy(() =>
  import('@/pages/CatalogPage').then((module) => ({
    default: module.CatalogPage,
  })),
)

const MovieDetailPage = lazy(() =>
  import('@/pages/MovieDetailPage').then((module) => ({
    default: module.MovieDetailPage,
  })),
)

function RouteFallback() {
  return (
    <div className="flex min-h-60 items-center justify-center">
      <Loader2 className="size-7 animate-spin text-primary" />
    </div>
  )
}

export const router = createBrowserRouter([
  {
    element: <AppLayout />,
    children: [
      {
        path: '/',
        element: (
          <Suspense fallback={<RouteFallback />}>
            <CatalogPage />
          </Suspense>
        ),
      },
      {
        path: '/movies/:index',
        element: (
          <Suspense fallback={<RouteFallback />}>
            <MovieDetailPage />
          </Suspense>
        ),
      },
      {
        path: '*',
        element: <Navigate to="/" replace />,
      },
    ],
  },
])
