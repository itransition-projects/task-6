from enum import StrEnum


class TitleAnimation(StrEnum):
    FADE_ZOOM = "fade_zoom"
    SLIDE_UP = "slide_up"
    GLITCH = "glitch"
    KINETIC_SPLIT = "kinetic_split"
    TYPEWRITER = "typewriter"


class TransitionType(StrEnum):
    FADE = "fade"
    DISSOLVE = "dissolve"
    WIPE_LEFT = "wipe_left"
    WIPE_RIGHT = "wipe_right"
    CIRCLE_OPEN = "circle_open"


class TrailerLayoutStyle(StrEnum):
    CARDS_ONLY = "cards_only"
    VIDEO_OVERLAYS = "video_overlays"
    HYBRID = "hybrid"
