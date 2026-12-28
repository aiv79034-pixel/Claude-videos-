# Block stories

Vertical story Shorts with block characters, made in three.js for the itswobbletv channel.

- `STYLE.md`: how the stories, cuts and camera work
- `scripts/`: scripts
- `film/`: picture engine, characters, world and the first ten seconds of "The Scale"

`film/avatar.js` builds any figure from a short description; `hero.js` is the recurring hero, `cast.js` the family and the crowds, `world.js` the towns, the scale and the clouds.

Build: `npx esbuild hook.js --bundle --outfile=hook.b.js`, then open `hook.html` and call `init(scale, words)` and `at(seconds, samples)`.
