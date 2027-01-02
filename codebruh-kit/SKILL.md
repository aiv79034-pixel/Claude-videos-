---
name: codebruh-video
description: Make a vertical 3D Short in the itswobbletv house style (slim ink-outlined people, cut-open house, one problem after another, cloned narrator, real sound effects) from a topic to a finished MP4.
---
# How to make the next video
Work in `codebruh-kit/`. The finished example is `films/secret-room`; read its `film.js`, `house.js`, `props.js` and `sound.py` before you write a new film.

The owner writes Hinglish in Roman letters: answer that way, short, without repeated progress messages. Run everything on this machine.

## Steps
1. `./setup.sh` once.
2. **Topic.** People must be able to relate to it at once. "You" are in trouble and build something slightly mad to get out of it. If no topic was given, offer five of your own ideas with an ending each. Do not look up other people's finished videos for ideas.
3. **Script** (`films/NAME/script.txt`, paragraphs separated by an empty line, 370 to 440 words). Show it to the owner in full and wait for a yes.
   - First line names the everyday trouble: "If your mom turns off your game every night, you need a room she can't find."
   - Then 8 to 10 links: **But** <it fails in a way you can see>. **So you** <add one part, in plain words>. **That's the <real name of the part>.**
   - Second person, present tense, plain and factual like a good explanation; few jokes. Facts must be true.
   - An ending that turns the story, prepared by a clue in the middle. No greeting, no "subscribe" in the narration.
4. **Voice.** `./make.sh ref RECORDING` with the owner's recording (ask for the file if none is attached; it stays out of git), then `./make.sh voice NAME`. Paragraphs marked `!!` get more takes: `./make.sh voice NAME 3,4 5`. The result `w.json` holds the time of every word; every action, camera move, title and sound hangs on it.
   Horror or other slow stories: make two or three takes, choose the lower and slower ones, and join them with `voice/slow.py`, which gives long pauses. `voice/clean.py` removes the short "th" sounds the model leaves in pauses; listen for them if the sample is ever cut in another way: it must end in silence.
5. **Film.** Copy `films/secret-room` to `films/NAME` and rewrite it. In `film.js`: `z` = named moments found by phrase, `K` = camera keys [time, position, look-at, lens, travel time], `scene(t)` = the state of everything at time t (no memory between frames), `TT` = big 3D words, `over(t)` = captions. Keep `window.at`, `init`, `jerk`, `view`, `G`.
6. **Look at everything** (below), then `./make.sh render NAME`, `./make.sh sound NAME`, `./make.sh video NAME`. A two-minute film takes about 45 minutes in four parts on four cores; run it in the background.
7. Watch the finished film as contact sheets from start to end. Repair a stretch by moving its frames out of `frames/` and rendering again; frames that exist are skipped.
8. Send the MP4 with title, description (first hashtags `#shorts #gaming #animation` or fitting ones) and tags.

## Style
- **Figures** (`engine/slim.js`, looks in `LOOK` in `engine/soldier.js`): slim, simple, all surfaces made in code. Boys look like boys, girls like girls; no special body types. Different hair and everyday clothes for everybody. `boy`, `mama`, `dad` are ready; the boy wears the itswobbletv shirt.
- **Movement** comes only from the recorded clips (`CL` in `soldier.js`). One clear action per phrase, held. Nobody picks things up for no reason; tools (saw, shovel) work by themselves. Hard moves (climbing, lying down) are not shown.
- **Place:** cut open like a doll's house, every background full. The blue channel logo with the SUBSCRIBE board hangs on a wall (`W.logo`).
- **Camera** never rests: a new framing every 1.5 to 2 seconds, landing on "But", "So you", "That's"; at most four hard cuts.
- **Text:** one or two words of caption at 67 percent height; the name of each part as a big 3D word for about a second.
- **Sound:** a quiet real effect for every visible action (`fx/`, all CC0; more may be added from freesound.org with the CC0 filter, listed in `fx/credits.json`). No background music. Voice about -15 LUFS.

## Checks before a full render: the owner is strict about these
- `./make.sh test NAME 0.5,2,4,...` for a contact sheet of the whole film, every one or two seconds.
- `./make.sh look NAME file` for **a close look at every single object in use, from two sides**; one line of JavaScript per picture, for example `view(z.cut+.5,[.3,.7,.1],[-.9,.05,-1.4],34)`. Ask of each: is it the right way round, does it work the way the real one does, is it held the way people hold it? Mistakes that happened: a saw cutting backwards; a game controller held upside down; bag straps through the shirt; somebody standing in the air over a pit; somebody walking through a wall; a pump hidden in the ground.
- People at a game sit on a gaming chair, not on a stool.
- `./make.sh jerk NAME 0 60`: nobody may jump from place to place in view. Change places during a cut or outside the picture.
- Heads look at what they talk about; hands touch what they hold; feet stand on something.
- The camera is not inside a wall and nothing covers the subject.

## Traps in the code
- Save `wp(...)` in a variable before moving `g.position`: it reads the newest position.
- Water, glows and sound rings carry `userData.noink=1`, or they get outlines.
- Objects with the same `userData.id` have no ink line between them.
- `sit(S,[x,y,z,floor],yaw,mix,o)` places the hips; seat height of the chair is about .44, hips .545.
