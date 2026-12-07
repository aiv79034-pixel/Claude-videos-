# ChatGPT image prompts for the "Alaska for 2 cents an acre" video

Make each image in ChatGPT, download it as PNG, and send it to me with the file name from the table.
I put them in `assets/dolls_v3/`, `assets/scenes_v3/` and `assets/props_v3/`.

**Why blank faces and no arms?** In your reference videos the faces change (blink, smirk, the huge
jaw-drop "shock" mouth) and the arms move (point, wave, shrug, hold money). If ChatGPT paints the face
and hands, they're frozen. So ChatGPT paints the doll (costume, hair, hat, beard) and my engine
draws the eyes, eyebrows, mouth, black noodle arms and white glove hands on top and animates them.
Peg dolls in the references have no legs or feet, so none are needed.

---

## 1. Doll master prompt (use the same text every time; change only the CHARACTER line)

```
Create ONE cute wooden "peg doll" cartoon character for a history explainer video.

STYLE (keep identical for every character):
- Hand-painted 2D digital illustration, like the peg-doll characters of popular YouTube map-history Shorts.
- Soft cel shading, light from the upper LEFT, right side a little darker, subtle fabric folds and
  textures (wool, fur, brass buttons), gentle painterly texture. Not flat vector, not 3D/plastic.
- Clean dark-brown outline (#2a1b12), even thickness, around the whole doll and its main shapes.
- Rich but natural historical colours.

SHAPE (very important):
- Front view, standing straight, perfectly symmetrical pose.
- A big ROUND head (about 45 % of the total height) sitting directly on a smooth bell-shaped body
  like a chess pawn. No neck.
- The body widens smoothly to a flat, slightly rounded bottom edge, about 1.3x the head width at the base.
- NO legs, NO feet. NO arms, NO hands, NO sleeves sticking out: the costume is painted onto the bell body.

FACE: completely BLANK and evenly lit. NO eyes, NO eyebrows, NO mouth, NO nose, NO blush.
(Hair, hats, beards, moustaches and sideburns ARE allowed, but keep the eye area and the mouth area clear.)

CHARACTER: <<< paste one line from the table >>>

OUTPUT: exactly one character, centred, filling about 90 % of the image height, on a TRANSPARENT
background (if transparency is not possible: plain flat pure white #FFFFFF). No ground shadow, no text,
no frame. Portrait 1024x1536 PNG.
```

If ChatGPT still draws eyes, a mouth or arms, reply:
**"Same character, same style, but remove the eyes, eyebrows, mouth and arms completely. Blank face, no arms."**

### Characters

| file name | CHARACTER line |
|---|---|
| `trader.png` | Russian fur trader in Alaska, around 1800: thick brown sheepskin coat with a cream fur trim down the front and a dark leather belt, tall brown fur hat, big bushy dark-brown beard covering the chin (keep the mouth area clear above the beard) |
| `tsar.png` | Tsar Alexander II of Russia, 1860s: dark-green Russian imperial military tunic with gold buttons and gold fringed epaulettes, a light-blue sash across the chest, receding light-brown hair, big bushy mutton-chop sideburns joined to a thick moustache (eyes and mouth area clear) |
| `redcoat.png` | British Army soldier from the Crimean War, 1850s: bright red tunic with two white cross-belts and brass buttons, tall black shako hat with a brass badge and a small white plume, short brown hair |
| `seward.png` | William H. Seward, American Secretary of State, 1867: black frock coat over a dark waistcoat, white high-collar shirt, black bow tie, untidy grey-white hair swept back, older man |
| `editor.png` | 1860s New York newspaper editor: grey suit jacket, brown waistcoat, white shirt with a dark-red tie, black bowler hat, thick moustache, a folded newspaper painted tucked into the jacket pocket |
| `miner.png` | Klondike gold prospector, 1897: red flannel shirt, dark suspenders, brown leather belt, battered wide-brim brown hat, scruffy ginger-brown beard, a small gold-pan painted at his belt |
| `oilman.png` | Alaska oil worker, 1968: orange insulated work overalls with reflective stripes, navy shirt collar, yellow hard hat, short dark hair |
| `stoeckl.png` *(optional)* | Russian diplomat Eduard de Stoeckl, 1867: dark-blue diplomatic coat with gold embroidery on the collar, white shirt, neat grey hair and a grey moustache |

---

## 2. Background scenes (the "B-roll" rooms and places, no people)

```
Vertical 9:16 illustration, 1080x1920, of: <<< PLACE >>>.
Style: soft semi-realistic painted illustration like an animated explainer, warm natural light,
slightly blurred far background (shallow depth of field), eye-level camera.
Leave the lower 40 % of the image as open floor/ground where characters will stand later.
No people, no characters, no animals, no text, no logos.
```

| file name | PLACE |
|---|---|
| `tsar_study.png` | the Tsar's private study in the Winter Palace, St Petersburg, 1860s: green walls with gold trim, a big antique map of Russian America on an easel, a wooden desk with papers and a candle, tall window with snowy evening light |
| `seward_office.png` | the US Secretary of State's office in Washington, 1867: dark wood panels, an American flag with 37 stars, a big desk with an inkwell and a treaty document, tall window with daylight |
| `alaska_coast.png` | a wild Alaskan coast in the 1700s: rocky grey beach, cold dark sea with kelp, snowy mountains in the distance, a small wooden Russian sailing ship anchored offshore, overcast sky |
| `chilkoot.png` | the snowy mountain trail to the Klondike gold fields in 1897: deep snow, a steep white pass in the background, wooden supply crates and sleds along the trail, cold blue light |
| `prudhoe.png` | flat frozen Arctic tundra at Prudhoe Bay in 1968: an oil drilling rig tower with lights, snow, a pale pink low winter sun on the horizon |

---

## 3. Props (sticker style, like the money/megaphone stickers in your refs)

```
A single <<< PROP >>>, glossy 3D-clay cartoon sticker style, soft shading lit from the upper-left,
centred, isolated on a TRANSPARENT background (or plain white), no text, no shadow on the ground, PNG 1024x1024.
```

| file name | PROP |
|---|---|
| `otter.png` | cute sea otter floating on its back holding a shell |
| `pelts.png` | a tied bundle of brown fur pelts |
| `ship_ru.png` | an 18th-century wooden sailing ship, three-quarter view, small white-blue-red Russian flag |
| `treaty.png` | a rolled paper treaty scroll with a red wax seal |
| `moneybag.png` | a big canvas money sack full of gold coins, with a $ sign |
| `icebox.png` | an old-fashioned wooden icebox (ice chest) with frost and icicles |
| `gold.png` | a pile of shiny gold nuggets |
| `derrick.png` | an oil drilling derrick with a black oil splash |
| `newspaper.png` | a folded 1860s newspaper |

---

## 4. Checklist before sending
- One character per image, front view, symmetrical, blank face, no arms, no legs.
- Same master prompt for every doll (so they all match).
- Transparent or pure-white background (I cut white out automatically).
