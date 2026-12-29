# Scene grammar — how each reference move is built (fx3.py / film3.py / mapcam.py)

Look at `assets/reference_frames/REF0x_sheet_*.jpg` (1 frame per second of each reference) before designing shots.
REF03 = documentary look (main). REF02 = editing/typography/object look. REF01 = maps. Talking-head videos are NOT references.

| Reference moment | What it looks like | Build it with |
|---|---|---|
| REF03 0-4 s title open | grey moving sky, big serif place name + small dates between rules, cracked dark-red 3D slab of the place, embers; subject rises from behind the slab | `X.clouds`, `slab()` (any GeoJSON outline), `text(SERIF)`, `X.Embers`; see `sA` |
| REF03 4-8 s portrait + red ink | B&W cut-out person over a B&W environment; red ink-brush blotch paints in behind them | `cutout()` (rembg), `X.brush_mask` + `X.paint`; see `sD` |
| REF03 name strap | widened serif (DM Serif x1.3) on a ragged dark-red brush stroke, wipes in | `X.put_banner` |
| REF03 small red tags | tiny red label with serif text on the word ("office", "last resort") | `X.put_tag` |
| REF03 kinetic line | serif words fade/rise in on their spoken times, soft shadow | `X.serif_line(words, times=PT(...))` |
| REF03 8-10 s isolation | whole image red-tinted, cracks over a face, second scene revealed in a brush window | `red_tint`, `X.crack_layer`, `window()`; see `sE` |
| REF03 10-18 s table | warm ORANGE-lit wood, large B&W prints with white borders dropped in perspective, overlapping | `warm_table`, `X.print_card`, `X.card3d`, `table_prints`; see `sI`, `sO` |
| REF03 19-27 s 3D model + leader labels | model/plan with white elbow leader lines + Poppins labels | isometric slabs (cairo) + `X.leader`; see `sG` |
| REF03 31-33 s torn frame | black torn-paper hole, red ink splatter, smoking "?" | `X.torn_frame`; see `sM` |
| REF03 35-41 s censor + evidence board | red brush bar over the eyes; cork board, polaroids, pins, red strings, "?" pops | `X.censor_bar`, `cork()`, `pin()`, `strings()`, `qmark()`; see `sJ` |
| REF03 55-58 s magnifier | magnifying glass slides over a document and stops on the detail (refraction) | `lens()`; see `sR` |
| REF03 58-64 s FEARED / ORDERED | giant condensed word behind the subject, texture/fire filled, red light leaks, embers; word swaps per beat | `giant_scene`, `X.textured_word`, `fire_tex`; see `sK`, `sQ`, `sT` |
| REF03 burn transition | holes burn through the frame with glowing rims | `X.burn` (transition "burn") |
| REF03 chapter card | red-tinted scene, red/white serif, RGB split + slice glitch + scanlines | `X.chapter_glitch`; see `sU` |
| REF02 0-4 s date | huge condensed League Gothic date types on, letters red then white, glow + grain; small red place line under it | `X.glow_type` |
| REF02 4-8 s word behind roofline / cross-section | text placed behind objects; tilt to reveal below ground | layer order + camera tilt |
| REF02 8-11 s THE VAULT | isometric layers rising, one red; giant texture-filled word; flash cut | `sG` pattern + `X.textured_word` + "flash" transition |
| REF02 11-14 s calendar | paper in perspective, window-blind shadows, red marker handwriting written + circled | `X.card3d`, `X.blinds`, `X.handwrite`, `X.circle_draw`; see `sF` |
| REF02 22-27 s wall note | brush handwriting on a plaster wall inside a red dashed frame | `wall()`, `X.handwrite`; see `sS` |
| REF02 27-30 s newspaper | B&W portrait, red censor bar, condensed red/white headline | `X.censor_bar` + Oswald/Fjalla text |
| REF02 transitions | hard cuts, blurred dissolves, flash dissolve | `blend()` kinds "cut", "blur", "flash" |
| REF01 maps | desaturated satellite + halftone, perspective camera flights with settle easing, pins, routes, 3D stat cards, **named places highlighted on the word** | `mapcam` (`Cam`, `render_base`, `highlight`, `route`, `label`, `stat_card`) |

Pacing: one visual idea per narration clause; a change every 1-3 s; continuous camera drift (zoom 1.00 -> 1.06-1.10 per shot);
never a static frame > 2 s; sound hit 0-0.15 s BEFORE each visual hit.
