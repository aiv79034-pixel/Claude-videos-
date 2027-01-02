# Block stories

Vertical story Shorts with block characters, made in three.js for the itswobbletv channel.

- `STYLE.md`: how the stories, cuts and camera work
- `scripts/`: scripts
- `film/`: picture engine, characters, world and the first ten seconds of "The Scale"

`film/avatar.js` builds any figure from a short description; `kai.js` is the recurring hero, `cast.js` the family and the crowds, `outfits.js` everyday clothes, `hair.js` hair, `face.js` faces and moods, `world.js` the towns and the scale, `vapor.js` the clouds. Free models and textures are listed in `CREDITS.md`; they are fetched into `film/env` and `film/hair` and are not in the repository.

Build: `npx esbuild hook.js --bundle --outfile=hook.b.js`, then open `hook.html` and call `init(scale, words)` and `at(seconds, samples)`.
