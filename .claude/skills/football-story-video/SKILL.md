---
name: football-story-video
description: Make vertical blocky 3D football story Shorts (jointed block players, night stadium, real grass blades, thousands in the crowd) in one fixed quality on any machine. Use for any football story video, new player, new scene, voice timing, render or fix.
---
# Football story videos

Everything needed for the picture is in `kit/` next to this file. It needs no other download except Blender, which the setup installs.

## Start (every new machine)
1. Copy the kit to a working folder and prepare it: `bash <this skill>/kit/setup.sh football-studio`. It installs Blender 5.2.6 (`bpy`), draws kits, faces and pitch. Do not change that version: another Blender can draw another picture.
2. `cd football-studio/football`, then `../.venv/bin/python compare_cloud.py`. It draws 5 test frames next to the reference frames.
3. LOOK at `out/compare.jpg` (left reference, right this machine). A good machine has a mean difference under 1/255 (tested: 0.3 to 0.4). If it is higher, find the cause first. Do not render a final before they match.

## Never lower the quality
Final: 1080x1920, 24 fps, 16 samples. Never lower resolution, samples, grass, crowd, shadows or motion blur to save time. Use more processes, more machines or more time.

## Make a video
1. Write the script in English, show it to the user and wait for a yes. A voice script for a TTS is one paragraph without breaks.
2. Get the voice, then the time of every word. Time the picture to the voice.
3. Read `kit/STYLE.md`: look, movement, camera, captions, music.
4. Add the shots (see Code). A video needs a cut every 1.2 to 2.5 seconds.
5. Draw stills of every shot, then the whole video small. Look for: camera inside a body, empty frames, hidden people, faces out of step.
6. Final: `../.venv/bin/python render_shot.py all 1080x1920 16`. It draws only missing frames, so it can be stopped and started again. Never delete finished frames. In a cloud session save finished frames outside the machine often: the machine can be taken away.
7. Grade and join: `../.venv/bin/python post_test.py out/video.mp4 1080 run,kick,siu,sad`.
8. Add captions, voice, music and sounds with ffmpeg. The kit has no caption, voice or music program; write that part for the video.

## Rules
- Joints that bend: neck, shoulders, elbows, waist, hips, knees. No ankles or wrists.
- Real hair and facial hair of that year for every player, also in the background. Look at photos of that year first.
- A shot is never empty: teammates, opponents, goalkeeper, referee, photographers, ball boys, crowd.
- The camera always moves: low, wide, whip pans, push-ins on faces.
- Generic crests, invented boards, first names only. Never copy a real person's voice.
- Music: original soft piano and quiet strings, no drums. Sound effects: real, free to use, quiet.

## Speed
Without a graphics card expect about 1 minute for one 1080x1920 frame on 4 processors, so a long video takes many hours or several machines. A computer with a graphics card (or an Apple Mac) is many times faster. Each program needs 5 to 6 GB of memory; set how many run together with `JOBS=2`. Start long renders in the background.

## Code (`football/`)
- `art.py` kits (KITS), looks (LOOKS), expressions (E), pitch. `kits.py` and `faces.py` draw them to `tex/`.
- `body.py` jointed body, hair styles, `make()`, `key()`. `cast.py` who wears what in which year.
- `motion.py` run, walk, recorded kicks (`assets/mocap`), tracks.
- `stadium.py` pitch, grass blades, crowd, lamps, boards, goal, ball, confetti, lights.
- `shots.py` shot list, face timing, people in the background. `test.py` stages and draws a shot: `python test.py -- siu 1080x1920 16 [frames]`.
- `render_shot.py` draws all missing frames side by side. `post_test.py` grades and joins. `look.py` draws the whole cast in one picture.

New shot: a row in SHOTS, FACES and BG (`shots.py`), an `if SH == "name":` block in `test.py`, then run `faces.py`.
New player: a kit in KITS, a look in LOOKS, a row in CAST, a hair style in `hair()` if none fits, then run `kits.py` and `faces.py`.
New place (street, tunnel, dressing room): build it like `stadium.py`. Only the stadium is ready.
