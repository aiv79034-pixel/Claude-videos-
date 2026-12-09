# Required images: generate in ChatGPT and drop the files into the paths given

Rules for every doll (these keep them matching the reference punchline scenes, and let the engine animate them):
- **No mouth** (leave plain skin where the mouth would be) and **no arms/hands**: the engine draws and animates
  mouth, arms and hands. Eyes ARE included (open, looking forward).
- Isolated on a **transparent background** (PNG). If transparency is not possible: pure flat chroma green
  `#00FF00`, no shadows on the background, no green in the character.
- Portrait canvas **1024 x 1536**, the doll fills ~85 % of the height, feet/bottom at ~95 % height, centred.
- Save as PNG, exact filename below. After saving, tell Claude; it will add the anchor JSON (mouth, eyes, shoulders).

Shared style block (paste into every doll prompt):
> Cute chibi "pawn doll" character, 2D hand-painted cartoon illustration. Proportions: very big round head
> (about 45 % of total height) sitting directly on a short, wide bell-shaped body like a chess pawn, no visible
> legs, no neck. Thick clean dark-brown outline (about 6 px at 1024 px width) around every shape, soft cel shading
> with one gentle shadow tone and a soft highlight, warm light from the upper left, subtle rosy cheeks,
> small simple black oval eyes with a tiny white highlight, small nose dot. Friendly, professional, polished
> sticker-like finish, like a premium explainer-animation character. Front view, very slightly turned 3/4.
> Do NOT draw a mouth (keep the lower face as plain skin). Do NOT draw arms or hands.
> Negative: no mouth, no arms, no hands, no text, no logo, no watermark, no 3D render, no photorealism, no anime
> big-eyes style, no countryball, no stick figure, no extra characters, no background scenery, no drop shadow on
> the background.

---

## Video: "Languages" (projects/languages) - final punchline, line 14
"And instead of creating bigger countries, we'd probably just create the world's biggest border dispute."
Scene: two dolls argue at a border line painted across a road (used 3-4 s, zoom-blur in from the globe).

### 1. `assets/scenes/border_checkpoint.png` (background)
> Vertical 9:16 photograph-style image (1080 x 1920 or larger, ideally 1440 x 2560) of a small European
> mountain-road border checkpoint on a sunny afternoon: a red-and-white striped boom barrier on the left, a
> small white customs booth with a red roof in the mid-background, alpine meadows and soft blue mountains far
> behind, clear sky with a few clouds. A thick white painted border line crosses the asphalt road horizontally
> at about 75 % of the image height. Camera at standing eye height, straight-on, gentle perspective, sharp focus,
> natural warm daylight from the upper left, realistic but slightly soft and clean (premium explainer-video
> backdrop). The lower 45 % of the image must be empty road/asphalt with space for two cartoon characters
> standing on either side of the line. Negative: no people, no cars, no text, no signs with readable words,
> no logos, no watermark, no cartoon style.

### 2. `assets/dolls/german_doll.png`
> [shared style block] Character: a cheerful German man doll wearing a green Tyrolean felt hat with a small
> feather, a white shirt and dark-brown leather lederhosen with green suspenders painted on the bell body, a small
> black-red-gold flag badge on the chest, short light-brown hair, slightly stern eyebrows. Colours: forest green,
> leather brown, white, small black-red-gold accents.

### 3. `assets/dolls/french_doll.png`
> [shared style block] Character: a French man doll with a black beret, thin black curled moustache, a
> navy-and-white horizontal striped shirt on the bell body, a red neckerchief, a small blue-white-red flag badge on
> the chest, dark hair, slightly raised confident eyebrows. Colours: navy, white, red, black.

---

## Demo: "Coffee" (projects/demo) - line 7 "Back in Helsinki, nobody is complaining."

### 4. `assets/scenes/helsinki_cafe.png` (background)
> Vertical 9:16 photograph-style image (1440 x 2560) of a cosy Nordic cafe interior in Helsinki: light birch
> wood tables, white walls, a big window with a snowy street and soft winter light, a shelf with white coffee cups,
> warm pendant lamps. Straight-on view at seated eye height, the lower 45 % is a clean wooden table top running
> across the frame where two cartoon characters will stand. Realistic but soft and clean. Negative: no people,
> no text, no logos, no watermark, no cartoon style.

### 5. `assets/dolls/finnish_doll_1.png`
> [shared style block] Character: a happy Finnish woman doll with blond hair in a low bun, a white knitted
> sweater with a blue Nordic snowflake pattern on the bell body, a tiny Finland flag badge, relaxed happy
> eyebrows. Colours: white, Finland blue (#002F6C), warm skin, blond.

### 6. `assets/dolls/finnish_doll_2.png`
> [shared style block] Character: a Finnish man doll with short blond hair and a short blond beard, a dark-blue
> knitted beanie, a grey wool sweater with a white collar on the bell body, a tiny Finland flag badge, sleepy
> content eyebrows. Colours: navy, grey, white, blond.

### 7. `assets/props/coffee_cup.png`
> Single white ceramic coffee cup on a saucer, filled with black coffee with a little steam, same cartoon style as
> the dolls (thick dark-brown outline, soft cel shading, light from upper left), transparent background,
> 512 x 512, front 3/4 view. Negative: no text, no logo, no hands, no background.

---

## Video: "Food" (projects/food) - every country made of its most famous food (ending A: soup globe)
Save all files in `assets/food/` with the exact filename. Textures are cut into country shapes by the engine,
so they must fill the whole square edge to edge.

Shared texture rules (add to every texture prompt):
> Square image 2048 x 2048. Perfectly top-down (overhead, 90 degrees), the food surface fills the ENTIRE frame
> edge to edge, seamless and tileable, no plate, no table, no background, no border, no vignette. Premium
> appetising food photography, slightly stylised and vivid, soft even daylight from the upper left, sharp detail.
> Negative: no text, no logo, no watermark, no hands, no utensils, no perspective, no empty areas.

| file | subject (paste before the shared rules) | used for |
|---|---|---|
| pizza.png | Surface of a giant Italian pizza: bubbling melted mozzarella, bright tomato sauce, round pepperoni slices and fresh basil leaves, evenly spread. | Italy + Sicily slice |
| croissant.png | Surface of a giant golden croissant: flaky laminated buttery layers, glossy egg-wash shine, crisp brown edges of the layers. | France |
| sausage.png | Skin of a giant grilled German bratwurst: glossy browned casing with dark diagonal grill marks and small fat sparkles. | Germany |
| sushi.png | Tightly packed rows of salmon nigiri seen from above: orange salmon slices with white fat stripes, white rice grains between them, a few sesame seeds. | Japan |
| dumpling.png | Surface of a giant steamed Chinese dumpling: soft slightly translucent white dough with many curved pleats and a soft glossy sheen. | China |
| curry.png | Surface of a thick orange-red Indian chicken curry: creamy gravy with chunks of chicken, oil sheen, a few green coriander leaves. | India |
| burger_bun.png | Top of a giant toasted burger bun: golden-brown glossy crust covered in white sesame seeds. | USA top |
| pancake.png | Surface of a giant fluffy golden-brown pancake: even golden colour with small bubbles and a soft buttery shine. | Canada |
| maple_syrup.png | Glossy amber maple syrup surface with flowing streaks and bright reflections, like syrup poured over a pancake. | Canada syrup flow |
| vegemite.png | Thick glossy very dark brown (almost black) yeast spread with knife swirl marks and shiny highlights. | Australia |
| chocolate.png | A milk chocolate bar seen from above: regular grid of square segments with grooves, smooth glossy chocolate. | Switzerland |
| soup.png | Surface of a murky brownish-orange vegetable soup: oily droplets, small floating bits of vegetables and herbs, slightly unappetising. | oceans at the end |

Two special images (different rules, use these prompts as they are):

**burger_edge.png** (side wall of the USA burger)
> Horizontal strip image 2048 x 512, side view of the stacked layers of a giant cheeseburger, from top to bottom:
> bottom edge of a sesame bun, ruffled bright green lettuce, a melted yellow cheddar slice dripping over,
> a thick grilled beef patty, and the bottom bun. The layers run straight across the whole width and are seamless
> left to right. Soft daylight from the upper left, appetising, sharp. Negative: no plate, no background, no text, no perspective.

**food_pieces.png** (pieces floating in the soup)
> Square image 2048 x 2048 on a transparent background (or flat pure green #00FF00), a 3 x 3 grid of NINE separate
> small food items seen from directly above, each well separated with empty space around it: a pizza slice,
> a salmon nigiri, a slice of grilled sausage, a piece of croissant, a steamed dumpling, a chocolate square,
> a small pancake with syrup, a chunk of curry chicken, a burger bite. Same appetising slightly stylised
> photographic style, soft light from the upper left. Negative: no plate, no shadow on the background, no text.

---

## Video: "Road" (projects/road) - one giant road connecting every country
### `assets/props/car.png`
> A single cute cartoon car seen from DIRECTLY ABOVE (top-down view, 90 degrees), pointing UP (front of the car at the
> top of the image). Small rounded compact hatchback, bright red body, light-blue windshield and rear window, white roof
> highlight, four small black tyres just visible at the sides, tiny yellow headlights at the front. 2D hand-painted
> cartoon style with a clean dark-brown outline and soft cel shading, light from the upper left, polished sticker look.
> Transparent background PNG (or flat pure green #00FF00), 1024 x 1024, the car centred and filling about 70% of the
> height. No shadow on the background, no road, no text, no logo, no driver visible, no perspective.

### Ending B (petrol station punchline, line 14 + doll dialogue)
- `assets/scenes/gas_station.png`: vertical 9:16 photo-style petrol station, pump with blank display on the left,
  red-and-white canopy, empty forecourt in the lower 45 %, no people/cars/text/logos/prices.
- `assets/dolls/driver_doll.png`: British road-trip traveller doll (tweed flat cap, sunglasses on the cap, beige
  travel jacket, Union Jack badge, striped scarf). NO eyes, NO mouth, NO arms (engine draws them).
- `assets/dolls/attendant_doll.png`: petrol-station attendant doll (red cap, red-and-white uniform, blank name tag,
  pen in pocket). NO eyes, NO mouth, NO arms.
(full prompt texts: see the chat of 2026-12-09; same shared doll style block as above.)
Dialogue (doll voices = Chatterbox built-in voices, not the narrator): attendant "That'll be eight thousand dollars,
please." / driver "...I should've taken the plane." Fuel estimate: ~78,000 km x 7.5 L/100 km x $1.40/L = ~$8,200.
