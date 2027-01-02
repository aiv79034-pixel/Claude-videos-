# Block stories: how the reference films are built

Measured on four full films supplied for study (2:47 to 2:52 each) and on public stills of 45 more. These are notes on method. Characters, worlds, stories and pictures here are our own.

## Story
| Time | What happens |
| --- | --- |
| 0 to 4 s | "In my world, ..." one impossible rule, the size (ten thousand of us), what happens if you fail |
| 4 to 10 s | "I'm ..." and the one thing the hero is bad at |
| 10 to 60 s | Life under the rule, told as jokes. Each joke is also a part that is needed later |
| 45 to 65 s | "Then, this morning ..." the rule breaks |
| 65 to 110 s | The truth turns out to be the opposite of what everybody believed; the clue was in the jokes |
| 110 to 145 s | An old person's quiet moment, then everybody helps, using the hero's weak point |
| last 20 s | The new life, every joke returns once, and a last line that starts the trouble again |

- 690 to 715 words at 245 to 250 words a minute. Sentences of 3 to 8 words. Dry, a child's logic, never explains a joke.
- Numbers are exact and silly. Sad moments get one plain line.
- Two teams, blue and red, who turn out to need each other.

## Picture
- 50 to 88 cuts a film, half of the shots shorter than 1.5 to 2.6 s.
- Three out of four shots push in, about one in six pulls out, nearly none stand still. Typical speed: 18 to 24 % a second.
- Whip pans join two subjects inside one shot. Slight roll, 2 to 3.5 degrees a second. Wide lens, faces close.
- A wide shot of the whole world, then the face, then the object the sentence names. The picture changes on the word.
- Faces change two or three times in a sentence.
- One or two words of caption at a time, white capitals with a black edge, at about 71 % of the height.
- Strong motion blur, soft sun, a clear blue or peach sky, clean saturated team colours, rough stone, wood and cobble against smooth figures.

## Our engine
`film/core.js` averages many renders for each frame. Every one has its own point on the lens, moment of the shutter, point on the sun and direction of the sky, which gives real soft shadows, contact shade, depth of field and motion blur without a path tracer.
Limbs are bent as whole blocks (`film/geo.js`, `bend`), so elbows and knees fold; wrists, ankles and fingers move on their own.
