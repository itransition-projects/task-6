export type TitleAnimation =
  | 'FadeZoom'
  | 'SlideUp'
  | 'Glitch'
  | 'KineticSplit'
  | 'Typewriter'

export type TransitionType =
  | 'Fade'
  | 'Dissolve'
  | 'WipeLeft'
  | 'WipeRight'
  | 'CircleOpen'

export type TrailerLayoutStyle = 'CardsOnly' | 'VideoOverlays' | 'Hybrid'

export interface Genre {
  id: string
  name: string
}

export interface Review {
  author: string
  text: string
  rating: number
  company?: string | null
}

export interface ColorCorrection {
  brightness: number
  contrast: number
  saturation: number
}

export interface TrailerClipSpec {
  clipId: string
  startOffsetSeconds: number
  durationSeconds: number
  playbackSpeed: number
  zoom: number
  colorCorrection: ColorCorrection
}

export interface TrailerSpec {
  durationSeconds: number
  titleAnimation: TitleAnimation
  tagline: string
  featuredActor: string
  transitionType: TransitionType
  audioTrackId: string | null
  clips: TrailerClipSpec[]
  layoutStyle?: TrailerLayoutStyle
}

export type ContentKind = 'Movie' | 'Series'

export interface Episode {
  episodeNumber: number
  title: string
  durationMinutes: number
}

export interface Season {
  seasonNumber: number
  title: string
  year: number
  episodeCount: number
  episodes: Episode[]
  trailer: TrailerSpec
}

export interface Movie {
  index: number
  title: string
  actors: string[]
  year: number
  genres: Genre[]
  likes: number
  reviews: Review[]
  trailer: TrailerSpec
  kind: ContentKind
  seasons: Season[]
  runtimeMinutes: number
  ageRating: string
  badge: string | null
  director: string
  directorCredit: string
  synopsis: string
}

export interface MovieBatchResult {
  items: Movie[]
  page: number
  pageSize: number
  seed: string
  locale: string
}

export interface MoviesBatchParams {
  locale: string
  seed: string
  likes: number
  reviews: number
  page: number
  pageSize?: number
}
