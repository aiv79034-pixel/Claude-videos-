# SCRIPT_STYLE_GUIDE.md — how the reference creator writes (copy this exactly)

Measured from the 7 reference Shorts (word-level Whisper transcripts in `analysis/transcripts/R1..R7.txt`).
User rule: copy the **narration style and the topic style** of these videos 1:1; visuals stay as our engine does them.

## 1. Numbers
| | R1 | R2 | R3 | R4 | R5 | R6 | R7 | target |
|---|---|---|---|---|---|---|---|---|
| words | 123 | 120 | 123 | 99 | 132 | 109 | 137 | **100–135** |
| speech (s) | 44.9 | 49.8 | 44.2 | 40.2 | 50.4 | 43.4 | 48.6 | **40–50 s** |
| words/s | 2.74 | 2.41 | 2.79 | 2.46 | 2.62 | 2.51 | 2.82 | 2.4–2.8 |
| country beats | 5 | 5 | 5 | 5 | 5 | 4 | 5 | **4–5** |
| character quips | 5 | 5 | 6 | 5 | 6 | 5 | 1 | **4–6** |

## 2. The formula
1. **Hook (1 sentence):** `Imagine that every country on Earth <one absurd, literal rule>.` Optional twist clause:
   "…and the last one left wins." Never a second explanatory sentence; the first beat explains the rule.
2. **4–5 beats**, each = *connector + country + concrete action (+ the real fact that makes it work) + quip*.
   - Beat 1 starts with "**X goes first**" or directly "X …" (no "Let's start with").
   - The fact is the joke's engine, said in ≤ 1 clause: "Russia is named after the Rus, Vikings from Sweden."
   - Actions are physical and visual: *takes a bite out of every neighbor, freezes solid, rolls itself into sushi,
     floods the Persian Gulf, shrinks from every coast at once, merges right over Belgium*.
   - Concrete images beat abstractions: "one pub near Birmingham", "a little triangle of Siberian forest".
3. **Escalation:** small/funny → bigger → "**But the big winner is …**" (often a micro-state or underdog).
4. **Ending = punchline**, usually a callback or ironic fact + a 1–3-word quip:
   hamburger is named after Hamburg → "Danke." · Sudan has 200 pyramids → "Now it's 203." ·
   Vatican 40,000× bigger → "Then I'll need a bigger bucket." · Nepal's flag isn't even a rectangle.

## 3. Language rules
- **Present tense, always.** "Belgium goes first and takes Paris." Never "would/could" (this was our biggest miss).
- Short sentences, 6–16 words; no sub-clauses stacked; no "because of the fact that".
- Dates and big numbers only when they ARE the joke (80 years, 10 km a day, ten times bigger, 9,000 km).
- Travel connectors (pick a different one each beat): *Meanwhile, way up in … · Thousands of kilometers
  south, in … · Back across the ocean in Europe … · Across the Pacific … · Further east/north … · Down south …
  · Out west … · Next door … · Right above it … · Over in the Middle East … · On the other side of Asia …
  · All the way on the other side of the Pacific … · Down on the Riviera …*
- Wordplay is welcome (Hungary/hungry, Turkey, Chile, Greece/grease, Iceland/Greenland swap).

## 4. Character quips (flag characters talking)
- 1–5 words, the country reacting to what just happened to it, right after its beat:
  *Am I next? · Dessert?! · Can we swap back? · Why is it always me?! · That's my capital! · Give it back! ·
  Again? · Mamma mia. · Let me out! · Needs soy sauce.*
- Two-line exchanges between rivals land hardest: *"It's the East Sea!" "Not anymore."* ·
  *"Persian!" "Arabian!"* · *"Your flag is backwards." "Yours."* · *"Beat you!"*
- The victim answers, the winner deadpans (often in its own language: *Merci. Danke. Mamma mia.*).
- **Not voiced** (latest user rule): quips are written reactions above the flag character + expression,
  stored in `projects/<p>/reactions.json` (`after_line`, `country`, `text`, `mood`); script.txt = narrator only.
  Keep the quips in the written script you show the user, marked as on-screen reactions.

## 5. Topic style (what a reference topic looks like)
One literal, absurd rule that changes the MAP and that anyone gets in 3 seconds:
shrinking 10 km/day (R1) · countries become their names (R2) · seas belong to their namesake (R3) ·
steal the neighbour's most famous place (R4) · belong to whoever they're named after (R5) ·
turn into the national dish (R6) · merge with the same flag (R7).
Good topics: built on names, flags, food, famous places, wordplay or one simple physical process; produce
4–5 surprising, *verifiable* real facts; have a micro-state/underdog winner; end on an irony.

## 6. Checklist before showing a script
- [ ] Hook starts "Imagine that every country on Earth" and is one sentence
- [ ] 100–135 words, 4–5 beats, present tense only
- [ ] every beat has a connector, a physical action, one real fact, and a quip
- [ ] "But the big winner is …" beat, then a callback/irony ending with a quip
- [ ] every fact checked; no political insults (jokes about names/food/size only)

## 7. Topic bank in the reference style (not yet made)
- Every "New" country moves back to the original: New Zealand into Zeeland, New Caledonia onto Scotland, New
  Mexico into Mexico, Papua New Guinea onto Guinea. Winner: tiny Zeeland province owning a whole country.
- Every river belongs to the country where it starts: the Nile to its sources in East Africa, the Brahmaputra and
  Indus to China (Tibet), the Danube to Germany, the Amazon to Peru. Ending irony: Egypt left with only desert.
- Every country belongs to whoever gave it its language: Portugal gets Brazil (90× bigger), Spain gets
  Latin America, Britain gets the USA, Australia, Canada. Winner/irony: English came from Germany's Angles & Saxons.
- Every country merges with the country whose capital is closest to its own: Vatican + Italy (Rome), Congo +
  DR Congo (Brazzaville–Kinshasa face each other), Austria + Slovakia (Vienna–Bratislava 55 km).
- Every country turns into its national animal: Wales's dragon breathes fire on England, Scotland's unicorn,
  China's panda sits on Mongolia, America's eagle snatches Canada. Irony: Australia's kangaroo can't walk backwards.
- Every country swaps with its rhyme / name twin: Austria–Australia, Niger–Nigeria, Iran–Iraq, the 4 Guineas.
