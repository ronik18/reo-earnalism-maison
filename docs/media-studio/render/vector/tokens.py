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
    "hero": 64,      # the one focal figure of a shot (e.g. a ratio or an energy)
    "title": 46,     # shot titles and card text, always on the title line
    "heading": 40,   # key statements on screen
    "label": 36,     # labels on diagrams and bars
    "note": 34,      # notes, captions, bracket text (smallest text carrying a fact) (K9)
    "tag": 32,       # persistent corner case tag (K9: raised for the phone frame)
    "credit": 30,    # source / credit line only (never carries a quantity) (K9)
}
# Measured on this machine (manim 0.22, DejaVu Sans, 1080p): capital height = 1.367 px per font_size unit.
CAP_PX_PER_FS = 1.367
CAP_BODY_MIN = 0.032      # director's floor: body labels at least 3.2 per cent of the frame height (cap height)
CAP_CREDIT_MIN = 0.022    # small credits at least 2.2 per cent
MIN_FACT_FS = 32          # lane floor for text that states a fact or number (cap 4.0 per cent)
MIN_ANY_FS = 26

# Line weights (manim stroke units; they must hold at phone size, so they are heavier than a desktop diagram)
STROKE = {"axis": 5, "line": 7, "arrow": 10, "outline": 5, "thin": 3}

# ---- layout grid inside the safe box (Manim units; frame is 14.22 x 8, origin at the centre)
TAG_ZONE_Y = (2.95, 3.5)   # corner tag, top-left
TITLE_Y = 2.4              # centre line of the shot's title / key line, same place in every shot
MAIN_TOP, MAIN_BOT = 1.75, -2.95     # main block between the title line and the foot of the safe box
FOOT_Y = -3.2              # credit / source line centre
COL_L, COL_R = (-6.3, -0.4), (0.4, 6.3)   # two-column layout, when a spec declares it

# Fill rule (checked in tests and at render time): at the final cue the union bounding box of all content
# (corner tag, credit line and ambient background excluded) spans at least this share of the safe box width and
# height, and its centre lies within CENTRE_TOL of the frame centre horizontally unless the spec declares
# params.layout = "two_column".
FILL_MIN_W, FILL_MIN_H, CENTRE_TOL = 0.70, 0.60, 0.08

# Motion
EASE_IN_RUN = 0.5         # fade-in of an appearing element, seconds (0.4 to 0.6 by rule)
ENTER_MIN, ENTER_MAX = 0.4, 0.6
SHIFT = 0.25              # short travel on appearing, Manim units

CASE_TAGS = ("Case 1: the ground stops", "Case 2: a slow fade", "Case 3: no spin left", "Today")
MAX_STILL_GAP_S = 5.6     # plan, table 2 header: longest gap between counted changes at 150 wpm

# K3: every string the plan requires is fully visible (after its entrance) for at least this long, at the measured timing
MIN_DWELL_S = 1.5
# K4: clearance between a text line and a stroke, a stroke and the case tag, and two arcs (12 px at 1080p)
CLEAR_PX = 12
