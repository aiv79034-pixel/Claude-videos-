"""Movement test: four shots, 24 fps. Faces are listed here so they can be drawn before rendering."""
FPS = 24
SHOTS = dict(run=dict(n=52, cast=("cr26", "e24", "e19")), kick=dict(n=46, cast=("cr26",)), siu=dict(n=70, cast=("rm13",)), sad=dict(n=80, cast=("cr22",)))
FACES = dict(
    run=dict(cr26=[(0, "effort"), (.9, "effort"), (1.2, "smug"), (2.2, "smug")], e24=[(0, "angry"), (.7, "effort"), (1.1, "shock")], e19=[(0, "effort"), (1.4, "worry")]),
    kick=dict(cr26=[(0, "effort"), (2, "effort")]),
    siu=dict(rm13=[(0, "smile"), (.7, "effort"), (1.35, "effort"), (1.52, "roar"), (2.3, "roar"), (2.9, "smug")]),
    sad=dict(cr22=[(0, "neutral"), (.7, "neutral"), (1.4, "sad"), (2.1, "sad"), (2.7, "broken"), (3.4, "broken")]))
BLINK = dict(sad=(.55, 1.75), siu=(.35,))
# everyone else in the shot: (name, who, expression)
BG = dict(
    run=[("p8", "p8", "roar"), ("p17", "p17", "effort"), ("e16", "e16", "angry"), ("e22", "e22", "shock"), ("e8", "e8", "effort"), ("ref", "ref", "neutral"), ("p25", "p25", "effort"), ("co", "coach", "roar"), ("st1", "stew", "neutral"), ("st2", "photo", "neutral"), ("k1", "kid", "laugh"), ("p3", "p3", "neutral")],
    kick=[("gk", "gk", "effort"), ("e16", "e16", "effort"), ("e24", "e24", "shock"), ("e22", "e22", "effort"), ("p8", "p8", "roar"), ("p17", "p17", "shock"), ("ref", "ref", "neutral")] + [(f"ph{i}", "photo", "neutral") for i in range(7)] + [("k1", "kid", "shock"), ("st1", "stew", "neutral")],
    siu=[("m12", "m12", "laugh"), ("m19", "m19", "roar"), ("m11", "m11", "laugh"), ("m9", "m9", "roar"), ("m4", "m4", "roar")] + [(f"ph{i}", "photo", "neutral") for i in range(8)] + [("k1", "kid", "laugh"), ("k2", "kid", "roar"), ("st1", "stew", "smile")],
    sad=[("a2", "a2", "laugh"), ("a7", "a7", "roar"), ("a4", "a4", "laugh"), ("a8", "a8", "laugh"), ("a19", "a19", "roar"), ("co", "coach", "laugh"), ("q8", "q8", "broken"), ("q3", "q3", "sad"), ("ref", "ref", "neutral"), ("ph0", "photo", "neutral"), ("st1", "stew", "neutral")])
