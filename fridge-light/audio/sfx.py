"""Synthesized SFX library. Each function returns a mono float array at 48 kHz.
Cartoon-leaning but physically motivated (seal suction, stick-slip scraping, tearing turf, power-down)."""
import numpy as np
from dsp import *


def click(f=2600, d=0.03):
    x = noise(0.004) * 0.6; x = np.pad(x, (0, int(d * SR)))
    x[:len(x)] += 0.8 * np.sin(2 * np.pi * f * t_(len(x) / SR)) * np.exp(-t_(len(x) / SR) * 180)
    return hp(x, 600)


def switch_click():
    return norm(np.concatenate([click(2400), np.zeros(int(0.018 * SR)), click(3100) * 0.6]), 0.9)


def thud(f=70, d=0.35, knock=0.3):
    t = t_(d); x = np.sin(2 * np.pi * np.cumsum(glide(f * 1.8, f, d)) / SR) * np.exp(-t * 14)
    x += knock * lp(noise(d), 900) * np.exp(-t * 40)
    return norm(x, 0.95)


def bulb_die():
    d = 0.5; t = t_(d)
    fizz = bp(noise(d), 3000, 9000) * np.exp(-t * 9) * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 37 * t)))
    tink = bell(3300, 0.35) * 0.35
    return norm(np.pad(tink, (0, len(fizz) - len(tink))) + fizz * 0.5, 0.7)


def bulb_on():
    d = 0.7; t = t_(d)
    tung = bell(1650, 0.6) * 0.5
    hum = (np.sin(2 * np.pi * 100 * t) + 0.4 * np.sin(2 * np.pi * 200 * t)) * env(len(t), 0.05, 0.3, 0.2, 0.2) * 0.25
    return norm(np.pad(tung, (0, len(t) - len(tung))) + hum, 0.7)


def step(kind='wood'):
    d = 0.09; t = t_(d)
    if kind == 'wood': x = bp(noise(d), 180, 1400) * np.exp(-t * 60) + 0.5 * np.sin(2 * np.pi * rng.uniform(110, 150) * t) * np.exp(-t * 50)
    else: x = hp(noise(0.14), 1500) * np.exp(-t_(0.14) * 28)
    return norm(x, 0.6)


def seal_pop(open_=True):
    d = 0.35; t = t_(d)
    suction = sweep_bp(noise(d), 300 if open_ else 1200, 1400 if open_ else 250, q=3) * env(len(t), 0.01, 0.08, 0, 0.1)
    pop = np.sin(2 * np.pi * np.cumsum(glide(220, 90, d)) / SR) * np.exp(-t * 30)
    return norm(suction * 0.8 + pop * (0.6 if open_ else 1.0), 0.85)


def fridge_door_close():
    return norm(seal_pop(False) + np.pad(thud(60, 0.3), (0, int(0.05 * SR)))[:int(0.35 * SR)] * 0.8, 0.9)


def fridge_hum(d):
    t = t_(d)
    x = 0.5 * np.sin(2 * np.pi * 50 * t) + 0.35 * np.sin(2 * np.pi * 100 * t) + 0.15 * osc(150, d, 'saw')
    x += 0.05 * bp(noise(d), 2000, 6000)
    return lp(x, 1200) * 0.5


def chord_swell(root=60, d=1.6, bright=0.5, intervals=(0, 4, 7, 12, 16)):
    t = t_(d); x = np.zeros_like(t)
    for k, iv in enumerate(intervals):
        f = 440 * 2 ** ((root + iv - 69) / 12)
        for det in (-0.12, 0.0, 0.11):
            x += osc(f * 2 ** (det / 12) * (1 + 0.004 * np.sin(2 * np.pi * 5 * t + k)), d, 'saw') / 15
    # vowel-ish "aah" formants
    x = bp(x, 600, 1300) * 0.9 + bp(x, 2300, 3100) * 0.5 * bright + lp(x, 400) * 0.5
    return norm(reverb(x * env(len(t), 0.45, 1.0, 0.7, 0.6), 0.35, 2.2), 0.8)


def brrr():
    d = 0.7; t = t_(d)
    trill = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 28 * t))
    v = osc(glide(165, 140, d), d, 'saw') * trill
    v = bp(v, 300, 900) + 0.4 * bp(v, 1100, 1700)
    teeth = np.zeros_like(t)
    for k in range(8): i = int((0.05 + k * 0.075) * SR); teeth[i:i + 200] += hp(noise(200 / SR), 2500)[:len(teeth[i:i + 200])] * 0.5
    return norm(v * env(len(t), 0.03, 0.5, 0.6, 0.15) + teeth, 0.7)


def knuckles():
    x = np.zeros(int(0.5 * SR))
    for k, ti in enumerate([0.0, 0.09, 0.16, 0.29]):
        i = int(ti * SR); c = hp(noise(0.012), 1800) * np.exp(-t_(0.012) * 400)
        x[i:i + len(c)] += c * (0.8 + 0.2 * k % 2)
    return norm(x, 0.8)


def scrape(d):
    t = t_(d)
    stick = np.abs(np.sin(2 * np.pi * 7.5 * t + 2 * np.sin(2 * np.pi * 1.3 * t))) ** 3
    grit = bp(noise(d), 500, 2600) * (0.4 + stick)
    groan = bp(osc(glide(90, 120, d), d, 'saw'), 150, 700) * 0.6 * (0.5 + 0.5 * stick)
    rumble = lp(noise(d, 'brown'), 200) * 0.6
    return norm((grit + groan + rumble) * env(len(t), 0.08, 3, 1, 0.15), 0.85)


def whoosh(d=0.5, f0=300, f1=2500):
    t = t_(d); x = sweep_bp(noise(d, 'pink'), f0, f1, q=2.5) * np.sin(np.pi * np.linspace(0, 1, len(t))) ** 1.5
    return norm(x, 0.8)


def plop():
    d = 0.15; t = t_(d); return norm(np.sin(2 * np.pi * np.cumsum(glide(700, 180, d)) / SR) * np.exp(-t * 25) + 0.2 * lp(noise(d), 600) * np.exp(-t * 40), 0.7)


def creak(d=0.45, f=170):
    t = t_(d); f0 = f * (1 + 0.15 * np.sin(2 * np.pi * 3 * t) + 0.05 * rng.standard_normal(len(t)).cumsum() / np.sqrt(len(t)))
    x = osc(f0, d, 'saw') * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * f / 6 * t)))
    x = bp(x, 600, 2200) + 0.4 * bp(x, 2600, 3600)
    return norm(x * env(len(t), 0.02, 0.4, 0.6, 0.1), 0.6)


def slide_whistle_down(d=0.65):
    t = t_(d); f = glide(950, 320, d) * (1 + 0.025 * np.sin(2 * np.pi * 6 * t))
    return norm((osc(f, d) + 0.2 * osc(f * 2, d)) * env(len(t), 0.02, 2, 1, 0.08) + 0.03 * bp(noise(d), 800, 3000), 0.6)


def meter_spin(d=2.3):
    t = t_(d); f = 40 * (22 ** (np.linspace(0, 1, len(t)) ** 1.6))
    whir = osc(f, d, 'saw') * 0.35 + osc(f * 2.01, d) * 0.3
    rattle = bp(noise(d), 1500, 5000) * (0.3 + 0.7 * (np.sin(2 * np.pi * np.cumsum(f / 4) / SR) > 0.7)) * np.linspace(0.1, 1, len(t))
    return norm(lp(whir, 3000) * np.linspace(0.3, 1, len(t)) + rattle * 0.5, 0.85)


def meter_pop():
    d = 0.9; t = t_(d)
    bang = lp(noise(0.12), 2500) * np.exp(-t_(0.12) * 25)
    sp = np.zeros_like(t)
    for k in range(14): i = int(rng.uniform(0, 0.4) * SR); c = hp(noise(0.006), 3000); sp[i:i + len(c)] += c * rng.uniform(0.2, 0.6)
    boing = osc(glide(220, 520, 0.5) * (1 + 0.08 * np.sin(2 * np.pi * 14 * t_(0.5))), 0.5) * np.exp(-t_(0.5) * 5) * 0.5
    x = sp; x[:len(bang)] += bang; x[int(0.05 * SR):int(0.05 * SR) + len(boing)] += boing
    return norm(x, 0.95)


def tick():
    return norm(click(4200, 0.02), 0.5)


def slam():
    d = 0.3; t = t_(d)
    return norm(hp(noise(d), 800) * np.exp(-t * 60) + np.sin(2 * np.pi * 95 * t) * np.exp(-t * 22) * 0.8, 0.95)


def yank():
    d = 0.9; t = t_(d)
    tear = bp(noise(0.35), 150, 1800) * np.exp(-t_(0.35) * 9) * (0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 23 * t_(0.35))))
    sch = np.zeros_like(t); sch[:len(tear)] += tear
    pop = np.sin(2 * np.pi * np.cumsum(glide(90, 220, 0.25)) / SR) * np.exp(-t_(0.25) * 10)
    i = int(0.12 * SR); sch[i:i + len(pop)] += pop * 0.8
    crumbs = np.zeros_like(t)
    for k in range(10): j = int(rng.uniform(0.25, 0.8) * SR); c = bp(noise(0.02), 800, 4000) * np.exp(-t_(0.02) * 200); crumbs[j:j + len(c)] += c * rng.uniform(0.1, 0.3)
    return norm(sch + crumbs, 0.95)


def boing(f0=300, f1=650, d=0.25):
    t = t_(d); return norm(osc(glide(f0, f1, d) * (1 + 0.06 * np.sin(2 * np.pi * 18 * t)), d) * np.exp(-t * 7), 0.6)


def pop_zip():
    pop = lp(noise(0.04), 3000) * np.exp(-t_(0.04) * 80)
    z = osc(glide(700, 2800, 0.18), 0.18) * np.linspace(1, 0, int(0.18 * SR)) * 0.5
    return norm(np.concatenate([pop, z]), 0.8)


def clank():
    d = 0.8; x = np.zeros(int(d * SR))
    for k, ti in enumerate([0, 0.11, 0.2, 0.37]):
        b = bell(rng.uniform(400, 900), 0.4, ((1, 1), (2.3, 0.6), (3.7, 0.4), (5.9, 0.3)), dec=0.25)
        i = int(ti * SR); x[i:i + len(b)] += b[:len(x) - i] * (1 - 0.15 * k)
    return norm(x, 0.8)


def power(down=True, d=1.2):
    t = t_(d); f = glide(380, 32, d) if down else glide(32, 380, d)
    x = osc(f, d, 'saw') * 0.6 + osc(f * 0.5, d) * 0.5
    x = lp(x, 1800) * (np.linspace(1, 0, len(t)) ** 0.6 if down else np.linspace(0, 1, len(t)) ** 0.6)
    if down:
        th = thud(45, 0.5, 0.5); x[:len(th)] += th * 0.8
    return norm(x, 0.9)


def ding(f=2093):
    return norm(bell(f, 1.2), 0.5)


def poofs(n=6, gap=0.06):
    x = np.zeros(int((n * gap + 0.4) * SR))
    for k in range(n):
        p = lp(noise(0.25), rng.uniform(500, 900)) * np.exp(-t_(0.25) * 14); i = int(k * gap * SR); x[i:i + len(p)] += p
    return norm(x, 0.85)


def returns(n=8, gap=0.07):
    x = np.zeros(int((n * gap + 0.4) * SR))
    for k in range(n):
        z = osc(glide(2600, 700, 0.12), 0.12) * np.linspace(0, 1, int(0.12 * SR)) * 0.4
        p = lp(noise(0.03), 2500) * np.exp(-t_(0.03) * 90)
        i = int(k * gap * SR); x[i:i + len(z)] += z; x[i + len(z):i + len(z) + len(p)] += p
    return norm(x, 0.8)


def sigh():
    d = 1.1; t = t_(d)
    breath = bp(noise(d, 'pink'), 400, 2500) * env(len(t), 0.25, 0.6, 0.3, 0.4)
    hum = osc(glide(210, 150, d), d, 'tri') * env(len(t), 0.3, 0.6, 0.5, 0.3) * 0.25
    return norm(bp(hum, 150, 1200) + breath * 0.5, 0.5)


def squeak():
    d = 0.12; return norm(osc(glide(1400, 2100, d), d) * env(int(d * SR), 0.01, 1, 1, 0.03), 0.4)


def room_tone(d):
    return lp(noise(d, 'pink'), 700) * 0.05


def crickets(d):
    t = t_(d); x = np.zeros_like(t)
    for c in range(5):
        f = rng.uniform(4200, 5200); rate = rng.uniform(1.4, 2.4); ph = rng.uniform(0, 1)
        gate = ((t * rate + ph) % 1 < 0.18).astype(float) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 45 * t)))
        x += np.sin(2 * np.pi * f * t) * lp(gate, 300) * rng.uniform(0.3, 0.6)
    return x * 0.06 + lp(noise(d, 'pink'), 400) * 0.04


LIB = {
    'lean_thump': lambda: thud(85, 0.3, 0.6) * 0.6, 'switch_click': switch_click, 'bulb_die': bulb_die, 'bulb_on': bulb_on,
    'eyes_squint': squeak, 'step_wood': lambda: step('wood'), 'step_grass': lambda: step('grass'),
    'fridge_door_open': lambda: seal_pop(True), 'fridge_door_close': fridge_door_close, 'angelic_shine': lambda: chord_swell(64, 1.8, 0.8),
    'shiver_brr': brrr, 'knuckle_crack': knuckles, 'drag_scrape': lambda: scrape(2.4), 'fridge_thud': lambda: thud(55, 0.5, 0.6),
    'whoosh_small': lambda: whoosh(0.35, 600, 3000) * 0.6, 'whoosh': lambda: whoosh(0.6), 'cap_plop': plop, 'bed_creak': creak,
    'milk_droop': slide_whistle_down, 'meter_spin': meter_spin, 'meter_pop': meter_pop, 'squint_tick': tick, 'book_slam': slam,
    'lamp_yank': yank, 'hop': lambda: boing(), 'lamp_pop_zip': pop_zip, 'bundle_clank': clank, 'town_off': lambda: power(True),
    'choir_glow': lambda: chord_swell(65, 2.4, 1.0, (0, 4, 7, 11, 14, 19)), 'tiny_ding': ding, 'poof_series': poofs,
    'lamp_return': returns, 'town_on': lambda: power(False, 0.9) * 0.7, 'content_sigh': sigh, 'door_creak': lambda: creak(0.9, 120),
    'fridge_hum_on': lambda: np.zeros(10), 'fridge_hum_off': lambda: np.zeros(10), 'amb_room': lambda: np.zeros(10),
}
