# If you kick your ball into a minefield

Vertical Short, about 110 s. Narration: `narration.tsv` (version 2; the first, lecture-like version was rejected). Told as one job that keeps going wrong: getting a football back. Cast: soldier in full combat gear (Rocketbox Military_Male_03), soldier in cap (Military_Male_05), one rat. No blood or injuries on screen; flags and name tapes removed from the uniforms.

## Claims and sources
| Line | Claim | Source |
|---|---|---|
| 3 | A pressure mine goes off when stepped on, not on release; the click is a film device | https://fsd.ch/en/landmine-goes-click/ |
| 6 | Up to about 100 false alarms per mine (one demining charity official's estimate, hence "can"); confirm the exact page before publishing | https://core.ac.uk/download/46299.pdf |
| 7 | Prodding from the side at a low angle, about 30 degrees | https://www.nolandmines.com/PDF_files/Understanding%20the%20use%20of%20prodders.pdf |
| 9 | Visor over face and neck, aramid apron over the torso and groin | https://www.wipo.int/web-publications/spark-technologies-for-mine-action/assets/83811/technologies-for-mine-action-en.pdf.pdf |
| 11 | White rocks: checked; red rocks: keep out (HALO, Afghanistan) | https://newsinfo.inquirer.net/1519387/clearing-afghanistans-landmines-one-careful-step-a-time/amp |
| 13-15 | Flails: "skipped zones remain a challenge"; wet and rocky ground cause trouble | https://gichd.org/fileadmin/uploads/gichd/Publications/MechDem-Handbook-2009.pdf |
| 18 | Best practice is to destroy each mine where it lies | https://www.gichd.org/fileadmin/uploads/gichd/Publications/Manual_Mine_Clearance_FullBook.pdf |
| 13, 15-17 | 200 square metres (a singles tennis court is 196) in half an hour against up to four days by hand; too light to set mines off; scratches; banana | https://www.nationalgeographic.com/animals/article/151006-giant-rats-landmines-cambodia-science-animals , https://www.npr.org/2020/09/25/916892377/hero-rat-wins-a-top-animal-award-for-sniffing-out-landmines |

## Film
`film/film.js` holds the whole timeline (scenes, camera, captions), driven by the word times in `film/w.json`.

- `body.js`, `hand.js`, `head.js`: the figure, modelled from scratch. Sleeves and trouser legs are rebuilt for every frame so that elbows and knees bend cleanly; the hands close on an object until each finger touches it.
- `soldier.js`: plays the recorded motion, keeps the soles on the ground and the hands out of the body. `mocap.js` carries CMU recordings over to the same joints.
- `apron.js`: the blast apron as cloth. `props.js`, `world.js`: things and set. `toon.js`: the inked look.
- Order of work: `rig.sh` (all joints, evened out), `bake.sh` (the apron), `touch.cjs` and `jerk.cjs` (tests: hands, soles, grips, jumps), `render.cjs from to`, `sound.py`.

Not stored here: the voice recording (made by the channel owner in ElevenLabs), the motion files (`rb/`, `bvh/`) and the video.

Credits: recorded motion from the Microsoft Rocketbox Avatar Library (MIT licence), https://github.com/microsoft/Microsoft-Rocketbox , and from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217. Fonts Poppins and Bagel Fat One (SIL OFL). Effects: CC0, listed in `fern-style-docs/audio/CREDITS.csv`.
