export type ViewMode = 'table' | 'gallery'

export interface GenerationParams {
  locale: string
  seed: string
  likes: number
  reviews: number
  view: ViewMode
  page: number
}

export const DEFAULT_GENERATION_PARAMS: GenerationParams = {
  locale: 'en-US',
  seed: '42',
  likes: 3.5,
  reviews: 2,
  view: 'table',
  page: 1,
}
