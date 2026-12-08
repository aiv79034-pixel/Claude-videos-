"""Global style constants. Every value here was measured on the 7 reference videos
(see REFERENCE_ANALYSIS.md); change them only with the director's approval."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
CACHE = os.path.join(DATA, "cache")
FONTS = os.path.join(DATA, "fonts")
ASSETS = os.path.join(ROOT, "assets")
os.makedirs(CACHE, exist_ok=True)

FPS = 30
PREVIEW = (1080, 1920)
FINAL = (1080, 1920)          # director: deliver 1080p (2026-12-08)

# Space background (globe shots): measured corner colours, top -> bottom
BG_TOP = (0, 79, 61)          # corners read (0,67,52) after the vignette
BG_MID = (9, 70, 85)
BG_BOTTOM = (0, 36, 70)       # corners read (0,30,58) after the vignette
ATMO_RIM = (110, 215, 225)          # thin cyan rim
GLOBE_DIAMETER_FRAC = 0.86          # globe width / frame width on the standard wide shot

# Camera
VFOV_DEG = 22.0                     # narrow lens: maps read almost flat, globe keeps a natural sphere
GLOBE_ALT = 8.6                     # altitude (earth radii) of the standard wide globe shot

# Reference map colour targets (median of 4 reference map frames, RGB)
WATER_Q = {10: (18, 85, 105), 50: (39, 123, 147), 90: (50, 127, 152)}
LAND_Q = {10: (57, 71, 30), 50: (95, 104, 57), 90: (131, 134, 91)}

# Captions: white bold sans, ~4.6 % of width, centre at 80.3 % of height, soft dark shadow
CAPTION_FONT = "Roboto.ttf"
CAPTION_WEIGHT = 700
CAPTION_SIZE_FRAC = 0.046
CAPTION_Y_FRAC = 0.803
# Character speech labels: rounded heavy font, black outline, thin pointer line
LABEL_FONT = "Fredoka.ttf"
LABEL_WEIGHT = 700
# Counters / day numbers: serif display
SERIF_FONT = "Playfair.ttf"

# Audio targets measured on the references
TARGET_LUFS = -14.6
TARGET_TP = -1.0
MUSIC_UNDER_VOICE_DB = -8.0         # residual (music+sfx) in speech gaps sits ~7-9 dB below voice
