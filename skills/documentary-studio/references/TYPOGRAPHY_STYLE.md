# TYPOGRAPHY STYLE

Fonts (all in `assets/fonts/`, Google Fonts — SIL OFL / Apache 2.0, free for commercial use):

| Role | Font | Reference |
|---|---|---|
| Hero dates, places, numbers, revelations | **Anton** or **Bebas Neue** (condensed, all caps) | REF02 "JULY 16TH, 1976", "THE VAULT", "50M FRANCS"; REF03 "FEARED" |
| Stat-card numbers on maps | **Anton** (red) | REF01 "$15,000", "30,000+", "100 KM" |
| Card captions, kickers, small caps lines | **Barlow Condensed** SemiBold, letter-spacing +4 % | REF01 "PER FAMILY TO SMUGGLE" |
| Classic documentary titles / chapters | **Playfair Display** (serif) | REF03 "Berlin 1938–1939", "Chapter I: Building the Bunker" |
| Map labels, UI callouts | **Inter** Medium | REF01 "Italy", "Canada" callouts |
| Typed documents, case IDs, sources | **Courier Prime** / Special Elite | archival labels |
| Handwriting / annotations / graffiti | **Permanent Marker**, Caveat Bold | REF02 "BRAQUAGE", wall note |

## Sizes (fraction of frame height; 16:9 values, vertical in brackets)
- Hero statement: 0.16-0.22 H (vertical 0.07-0.10 H), tracking 0 to +2 %, max 2 lines.
- Giant behind-subject word: 0.35-0.45 H, partially occluded by the subject cut-out.
- Map title top-left: 0.045 H + 3-px red bar left; subtitle 0.018 H Barlow.
- Stat number: 0.06-0.08 H; caption 0.022 H.
- Map label: 0.028 H text in white pill.
- Captions (if used): Inter SemiBold 0.035 H (vertical 0.03 H), off-white, max 2 lines — REF01-03 burn in no running
  subtitles except REF01's small source lines, so running captions are OFF by default for 16:9 and ON for vertical shorts.

## Colour
- Off-white **#EDE8DF** (primary), deep red **#C1121F** (danger, conflict, revelation), muted gold **#C9A227 → #F2D57E**
  gradient (money only), neutral grey **#8A8F94** (secondary info). Never neon, never more than 2 colours in one line.

## Texture & integration
- Distressed fill: multiply a scratched/paper grunge texture into hero type (REF02), keep edges slightly rough.
- Subtle glow only behind red hero words (σ ≈ 2 % of text height, 30 %).
- Grain over type (same grain as the shot) so text never looks pasted on.
- Depth: hero words may sit behind buildings or people (mask from the cut-out), or in perspective on a surface (desk, wall, map).

## Animation vocabulary
| Animation | Timing | Ref |
|---|---|---|
| type-on (letters) | 12-18 chars/s, 2-frame blur-in per letter | REF02 date |
| word slam | scale 1.15→1.0 in 4 frames + 1-frame flash, impact SFX | REF02 "THE VAULT" |
| mask reveal | wipe along baseline 0.3-0.5 s | REF01 title |
| counter | ease-out 0.8-1.2 s, final value holds ≥1 s | REF01 "$10,000,000,000" |
| handwriting | stroke-order draw 0.8-2.5 s, then circle/underline | REF02 |
| highlighter | 0.4 s left→right sweep per line | REF01 article |
| glitch | 3-6 frames RGB split + slice offset | REF01 hero card (max once) |
| exit | 0.2 s fade + 1 % scale down, or blur-out with the camera move | all |
