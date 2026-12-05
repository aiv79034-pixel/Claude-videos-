# "IMAGINE" series — reference analysis (6 videos, frame by frame)

Ye 6 reference shorts ka breakdown hai. Isi ko follow karke saari Imagine videos banengi.
(Note: repo ka STYLE.md "fact series" ke liye hai. Imagine series ka style YAHI file hai.)

## 1. Technical
| Cheez | Reference | Hum banayenge |
|---|---|---|
| Size | 480x854 (9:16), 30 fps | 1080x1920, 30 fps |
| Length | 40–62 s (avg ~49 s) | 45–55 s |
| Narration speed | ~2.6 words/sec, 105–135 words | same |
| Loudness | -14.6 LUFS (sab 6 videos) | -14.6 LUFS |
| Music | halki playful music bed, voice ke gaps me sunai deti hai (~10 dB voice ke neeche) | same |
| SFX | bahut kam: whoosh on whip-zoom, pop on flag appear | same |

## 2. Script formula (sab 6 videos me same)
1. **Hook (line 1, 4–6 s):** hamesha `"Imagine that every country on Earth ___."` — ek simple rule. (Island wali video: "Imagine that a new island rose…")
2. **Rule clarification (optional, 1 line):** "And if you only have one, you don't get a choice." / "and the last one left wins."
3. **5–7 beats, har beat 1–2 sentence:**
   - Location jump word se start: *Out west, Further north, Down on the Riviera, Next door, Meanwhile way up in…, Thousands of kilometers south…, Back across the ocean…*
   - Ek REAL fact use hota hai jo rule ke saath funny ban jata hai (Monaco–Indonesia 80 saal ka flag jhagda, Russia ke 14 neighbours, Chile = chili, Canada ka sirf 1 neighbour, Hungary = hungry).
   - Beat ke end me **flag character ki 1–4 word line**: "Yours." "No." "Dessert?" "Again?" "Am I next?" "Why is it always me?!"
4. **1–2 peg-doll scenes** (real jagah ki photo background): 2–4 chhoti dialogue lines (Canada/America shaadi at Niagara, DMZ wifi joke, pub me Scotland/England).
5. **Escalation:** "A month later…", "Now it's a race between the giants…", "In the end…", "Day 140…"
6. **Twist ending + callback:** last line pehle wale joke ko wapas laati hai (Nepal not a rectangle, whole Earth became North Korea, "I'm Hungary.", "I win!", "Absolutely not!").
- Sentences chhote, simple English, koi filler nahi, koi "subscribe" nahi, koi intro nahi.
- Numbers words me (ElevenLabs ke liye): "ten kilometers", "day one-forty".

## 3. Visual style
**A. Globe shot** — 3D Earth (satellite texture, realistic) background ke beech; background = vertical gradient dark green (#0E4A34) upar se navy/teal (#0B2E45) neeche, globe ke around cyan atmosphere glow. Globe screen width ka ~85–100%. Slow rotation + slow push-in.
**B. Flat satellite map close-up** — same satellite texture, natural colors, halki terrain shading.
**C. Political tint mode** — countries semi-transparent pastel colors (pink, orange, purple, green, yellow, teal, red), patli white border, satellite texture neeche dikhta rahe. Merge = dono ka ek colour ho jaata hai (crossfade).
**D. Flag-fill** — country shape ke andar uska flag (FlagRegion), kabhi waving.
**E. Doll scene** — real photo background (Niagara, DMZ blue huts, Arctic beach, tropical beach) ya illustrated (pub, Christmas dinner). 2–3 peg dolls neeche-center, ~35–40% screen height.

**Flag characters (sabse important):**
- Rectangle flag (Nepal apni shape me), patla dark outline + soft drop shadow, halka wave/mesh.
- Bade round white eyes, black pupils (look direction change hoti hai), chhota mouth.
- Patle black stick arms (kabhi kabhi).
- Expressions: happy, O-mouth surprised, angry eyebrows + red tint, half-lidded smug, sad, chomping teeth.
- Size: map pe ~20% screen width; jab joke ho tab bada (~40–60%).
- Animation: pop-in (scale 0→110→100%), idle bob, blink, merge = do flag slide karke ek ho jaate; flag curve path pe uDta hai ribbon/trail ke saath (Monaco→Indonesia).

**Text:**
- Caption: white bold sans (Roboto Bold/Medium type), soft shadow, center, ~80% height (y≈1610/1920), 1–4 words per caption, voice ke saath exact sync.
- Character dialogue: chhota white rounded bold font (Fredoka type) black outline ke saath, speaker ke upar, ek patli vertical tick line speaker ki taraf. Koi bubble box NAHI.
- Map labels: cream/white serif (Playfair type), letters spread hoke fade out (Ascension Island, North Atlantic, Cape Verde, Czechoslovakia).
- Counter HUD (jab story time-based ho): `DAY 1` yellow heavy font (#F2D23C) top-center, YA serif white `DAY 11 / 22:24 / 101 / countries left`.

**Camera:**
- Har 3–6 s me shot change.
- **Whip-zoom transition** (signature): 5–8 frames heavy zoom/motion blur; globe se seedha map close-up me dive, ya map se pull-out to globe.
- Globe pe slow rotation to next region (blur nahi, smooth).
- Doll scenes: slow push-in, speaker pe close-up cut (2x), zoom-blur se exit.
- Map shots: slow drift/push; jab character bolta hai tab halka zoom on it.

**Effects library (refs me dikhe):** island grow + water ripple rings, terrain colour change (green→red/brown, ice spread), fire particles over country, object overlay (chili pepper on Chile), flag ribbon trail, sparkle on small country, dotted distance line with km label, small 3D props (ship, military base).

## 4. Peg dolls
- Chibi peg doll: bada round head, bell body, koi legs nahi, patle black stick arms, haath me prop (Bible, phone, fork).
- Costume se country pata chale (Mountie = Canada, US army camo = USA, kilt = Scotland, England jersey + scarf).
- Face engine banata hai (eyes, brows, mouth, blink, lip-flap) — isliye ChatGPT prompt me BLANK face (PROMPTS.md ka master prompt).
