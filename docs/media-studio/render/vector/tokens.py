"""Pure style constants for the vector lane (no manim import, so tests and the validator stay fast).

Frame: the plan's Basis gives 24 frames a second for every moving clip and 1920 x 1080 as the clip minimum
(stills up to 3840 x 2160); it does not state a separate master size. The vector lane therefore renders 16:9
at 1920 x 1080, 24 fps (kit scales to 3840 x 2160 by --scale 2 with the same layout; Manim's frame is always
14.222 x 8 units).
"""
FPS = 24
WIDTH_PX, HEIGHT_PX = 1920, 1080
FRAME_W, FRAME_H = 14.2222, 8.0          # Manim units
PX_PER_UNIT = HEIGHT_PX / FRAME_H        # 135 px at 1080p

# Safe box (title-safe style): about 6 per cent of the width and 6.5 per cent of the height on every side.
SAFE_X = 6.3                              # |x| limit
SAFE_Y = 3.5                              # |y| limit

# Palette: dark slate ground, soft off-white ink, amber and teal for the two charts (plan), sky for arrows and
# a warm Sun colour. Chosen from the Okabe-Ito family; amber / teal / sky differ in hue AND in lightness, so they
# stay apart under the common colour-vision deficiencies.
BG = "#0E1218"
PANEL = "#171E29"
INK = "#EEF1F5"           # primary text
INK2 = "#AEB8C6"          # secondary text and captions
LINE = "#6F7B8D"          # quiet structure: axes, ground bars, outlines
AMBER = "#F0A830"         # chart colour of shot 60 (plan: amber)
TEAL = "#2EB6AA"          # chart colour of shot 63 (plan: teal)
SKY = "#5BB8F0"           # motion and direction arrows
SUN = "#F4D35E"           # Sun marker
EARTH = "#2D6FA3"         # plain schematic Earth disc (no map, so no land/sea picture)
EARTH_EDGE = "#7DB4DA"

# Text roles: Manim font_size units. At 1080p one font_size unit gives a capital height of about 1.3 px, so
# 28 -> 36 px (3.4 per cent of the frame height), 22 -> 29 px (2.6 per cent). The contract names no numeric
# threshold; these are the lane's own floors, checked by tests and at render time.
FONT = "DejaVu Sans"
ROLE_SIZE = {
    "title": 44,     # shot titles and card text
    "heading": 36,   # key statements on screen
    "label": 32,     # labels on diagrams and bars
    "note": 28,      # notes, captions, bracket text (smallest carrying a fact)
    "tag": 26,       # persistent corner case tag
    "credit": 22,    # source / credit line only (never carries a quantity)
}
CAP_PX_PER_FS = 1.3
MIN_FACT_FS = 28          # any text that states a fact or number
MIN_ANY_FS = 22

STROKE = {"axis": 3, "line": 4, "arrow": 6, "outline": 3}

# Motion
EASE_IN_RUN = 0.5         # fade-in of an appearing element, seconds
SHIFT = 0.18              # small rise on appearing, Manim units

CASE_TAGS = ("Case 1: the ground stops", "Case 2: a slow fade", "Case 3: no spin left", "Today")
MAX_STILL_GAP_S = 5.6     # plan, table 2 header: longest gap between counted changes at 150 wpm
