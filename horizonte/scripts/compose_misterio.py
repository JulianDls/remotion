"""Banda sonora de «Ida y vuelta», version misteriosa y alarmante con un fondo de nostalgia.
90 s, 120 pulsos/min, re menor con acorde napolitano (mi bemol). Escribe public/audio/mix.wav.
Tres ideas: un reloj y una alarma de semitono (la-si bemol), la sirena grave del faro, y una nana
de piano gastado y caja de musica. Samples: VS Chamber Orchestra 2 CE (CC0) en .cache/samples/vsco."""
import os, numpy as np, soundfile as sf, pyloudnorm as pyln
import dsp, score_lib as L
from common import PUBLIC, SAMPLES

SR = 48000; B = .5; BAR = 2.0; DUR = 90.0; N = int(DUR * SR)
rng = np.random.default_rng(8)
new = lambda: np.zeros((N + 8 * SR, 2))
ST = {k: new() for k in ("piano", "cajita", "cuerdas", "ostinato", "tremolo", "metal", "faro", "alarma", "bajo", "coro", "percusion", "reloj", "efectos", "mar")}


def put(s, x, t, g=1.0, p=0.0):
    dsp.add_at(ST[s], dsp.pan(x, p) if x.ndim == 1 else x, max(0, t), gain=g)


# ------------------------------------------------------------------ armonia y nana
CH = {"Dm": (38, (57, 62, 65)), "Bb": (34, (58, 62, 65)), "Gm": (43, (58, 62, 67)), "A": (33, (57, 61, 64)), "Eb": (39, (58, 63, 67)), "F": (41, (57, 60, 65))}
PROG = ("Dm Dm Bb A  Dm Bb Gm A  Dm Dm Bb Bb Gm Gm Eb A  Dm Eb Dm Eb Bb A  Dm Bb F Gm Dm Bb Gm A  Dm Bb Gm A Dm Bb Eb Eb A  Dm Bb F Gm Dm Dm").split()
assert len(PROG) == 45
NANA = {"Dm": [(0, 69, 1.5), (1.5, 74, .5), (2, 77, 1), (3, 76, 1)], "Bb": [(0, 74, 2), (2, 77, 1), (3, 74, 1)], "Gm": [(0, 70, 1.5), (1.5, 74, .5), (2, 79, 1), (3, 77, 1)],
        "A": [(0, 76, 2), (2, 73, 2)], "Eb": [(0, 79, 2), (2, 75, 1), (3, 70, 1)], "F": [(0, 72, 1.5), (1.5, 77, .5), (2, 81, 1), (3, 79, 1)]}
D1, D2, WORLD, NIGHT, END = range(8, 16), range(30, 39), range(16, 22), range(22, 30), range(39, 45)

# ------------------------------------------------------------------ instrumentos
RX = r"_(?P<note>[A-G]#?)(?P<oct>\d)_v(?P<vel>\d)"
S = lambda d: L.Sampler(d, RX)
vio, vla, cel = S("Strings/Violin Section/susVib"), S("Strings/Viola Section/susvib"), S("Strings/Cello Section/susvib")
vsp, asp, csp = S("Strings/Violin Section/Spic"), S("Strings/Viola Section/spic"), S("Strings/Cello Section/spic")
vtr, ctr = S("Strings/Violin Section/Trem"), S("Strings/Cello Section/trem")
tbn, tub, hrn = S("Brass/Tenor Trombone/stac"), S("Brass/Tuba/sus"), S("Brass/F Horn/stac")
glk = L.Sampler("Percussion/Glock", r"_(?P<note>[A-G]#?)(?P<oct>\d)\.wav")
PD = f"{SAMPLES}/Keys/Upright Piano"; MAP = {}
for ln in open(f"{PD}/MappingChart.txt", errors="ignore"):
    if ln[:1].isdigit() and os.path.exists(f"{PD}/Player_dyn2_rr1_{int(ln.split('=')[0]):03d}.wav"):
        MAP[int(ln.split("=")[0])] = int(ln.split("=")[1])


def perc(name, d=None):
    x, sr = sf.read(f"{SAMPLES}/Percussion/{name}", dtype="float64"); x = x if x.ndim == 2 else np.stack([x, x], 1)
    x = dsp.resample(x, sr, SR); x = x / np.abs(x).max()
    return dsp.fade(x[:int(d * SR)], 0, min(1.0, d * .4)) if d else x


def piano(m, v=.5, d=4.0):
    k = min(MAP, key=lambda a: abs(MAP[a] - m)); x, sr = sf.read(f"{PD}/Player_dyn{1 if v < .45 else 2}_rr1_{k:03d}.wav", dtype="float64")
    x = dsp.resample(x if x.ndim == 2 else np.stack([x, x], 1), sr, SR); on = np.argmax(np.abs(x).max(1) > .02 * np.abs(x).max())
    x = x[max(0, on - 200):on + int((d + 1) * SR)]
    x = np.stack([dsp.pitch_shift_resample(x[:, c], m - MAP[k]) for c in (0, 1)], 1)[:int(d * SR)]
    return dsp.fade(x / (np.abs(x).max() + 1e-9), .001, min(1.4, d * .45)) * v ** 1.3


def tick(v=1.0, hi=True):
    n = int(.09 * SR); t = np.arange(n) / SR; f = 2350 if hi else 1720
    return (np.sin(2 * np.pi * f * t) * np.exp(-t / .006) + .5 * np.sin(2 * np.pi * f * 2.43 * t) * np.exp(-t / .003) + .35 * dsp.hp(rng.standard_normal(n), 4000) * np.exp(-t / .002)) * v


def foghorn(d=2.4, v=1.0):
    """Sirena de niebla: dos tonos graves algo desafinados entre si, con ataque lento y caida final."""
    n = int((d + .5) * SR); t = np.arange(n) / SR; f = 73.4 * (1 - .06 * np.clip((t - d + .15) / .5, 0, 1)); y = np.zeros(n)
    for r, a in ((1, 1.0), (1.007, .8), (1.498, .45), (2.0, .4)):
        y += a * L.saw(f * r, rng.random())
    y = L.svf(y, 180 + 620 * np.clip(t / .5, 0, 1), np.full(n, 1.5), 0)
    return dsp.saturate(y * .5, 1.5) * L.env_adsr(n, .22, .3, .9, d, .45) * v


def alarm(d, v):
    """Alarma: un la que salta a si bemol, dos veces por pulso, con timbre hueco y filtrado, como oida a lo lejos."""
    n = int(d * SR); t = np.arange(n) / SR; up = (np.floor(t / .25) % 2) == 1
    f = np.where(up, L.mtof(82), L.mtof(81)); k = np.ones(360) / 360; f = np.convolve(np.pad(f, 180, mode="edge"), k, "same")[180:-180]
    ph = 2 * np.pi * np.cumsum(f) / SR; y = np.sin(ph) + .33 * np.sin(3 * ph) + .15 * np.sin(5 * ph)
    gate = .35 + .65 * np.exp(-(t % .25) / .12)
    return dsp.bp(y * gate, 500, 3200) * v


# ------------------------------------------------------------------ reloj
def clock(a, b, v0, v1, step=B):
    ts = np.arange(a, b - 1e-6, step)
    for j, x in enumerate(ts):
        put("reloj", tick(v0 + (v1 - v0) * j / max(1, len(ts) - 1), j % 2 == 0), x, 1, -.25 if j % 2 else .25)
clock(1, 8, .35, .8); clock(8, 12, .5, .6); clock(12, 15.5, .6, 1, B / 2); clock(16, 32, .45, .45, B / 2); clock(32, 44, .7, .7, 1.0)
clock(45, 56, .35, .7); clock(56, 59.5, .7, 1.1, B / 2); clock(60, 77.5, .45, .5, B / 2); clock(78, 86, .55, .35, 1.0)
for x, v in ((87.25, .3), (88.75, .22)):  # se va parando
    put("reloj", tick(v), x)

# ------------------------------------------------------------------ persecucion: ostinato, metales a los cortes, tambores
OST = ("r", "r", "5", "r", "3", "r", "5", "r", "b6", "r", "5", "r", "3", "2", "r", "7")
def degree(c, k):
    root = CH[c][0] + 12; minor = c in ("Dm", "Gm")
    return root + {"r": 0, "2": 1 if c == "A" else 2, "3": 3 if minor else 4, "5": 7, "b6": 8 if c != "Eb" else 9, "7": -1}[k]
for b in [*range(5, 16), *D2]:
    t0 = b * BAR; c = PROG[b]; g = .28 + .10 * (b - 5) if b < 8 else .85 if b < 16 else 1.0
    for s, k in enumerate(OST):
        if (b < 8 and s % 2) or (b in (15, 38) and s >= 14):
            continue
        m = degree(c, k); a = (1.0 if s % 8 in (0, 3, 6) else .6) * g; h = t0 + s * B / 4 + rng.uniform(0, .004)
        put("ostinato", csp.note(m, None, .85 if a > .6 else .4), h, a, .3)
        put("ostinato", asp.note(m + 12, None, .85 if a > .6 else .4), h, a * .8, -.1)
        if b >= 30 or b >= 12:
            put("ostinato", vsp.note(m + 24, None, .7), h, a * (.6 if b >= 30 else .4), -.45)


def stab(t, c, v, big=False):
    root, ns = CH[c]; r = root if root >= 34 else root + 12
    for m, s, p in ((r + 12, tbn, .25), (r + 7 if r + 7 < 50 else r, tbn, .3), (ns[0], hrn, -.2), (ns[1], hrn, -.3)):
        put("metal", s.note(m, None, v), t, v, p)
    if big:
        put("metal", L.braam(r if r < 38 else r - 12, 1.1, v, int(t * 7)), t, .55)
for e in range(4):  # cada elemento: acentos exactamente en los cortes de imagen
    t0 = 16 + 4 * e
    for q, v in ((0, 1.0), (2, .6), (4, .75), (5, .6), (6, .8)):
        stab(t0 + q * B, PROG[8 + 2 * e + (q >= 4)], v, q == 0)
for t, v, big in ((60, 1.0, True), (62, .7, False), (64, .95, True), (66, .7, False), (68, .95, True), (69, .6, False), (70, .7, False), (71, .75, False), (72, 1.0, True), (74, .7, False), (74.5, .75, False), (75, .8, False), (75.5, .85, False), (76, 1.0, True), (77, .8, False)):
    stab(t, PROG[int(t // 2)], v, big)
HITS = []
for b in [*D1, *range(30, 39)]:  # 3-3-2 grave
    t0 = b * BAR; two = b >= 30
    for q, v, f in ((0, 1.0, 58), (.75, .6, 76), (1.5, .75, 66), (2, .85, 58), (2.75, .55, 76), (3.5, .7, 88)):
        if b in (15, 38) and q > 3:
            continue
        put("percusion", L.taiko(v, f, .55, int(b * 10 + q * 4)), t0 + q * B, .9 if two else .75)
    put("percusion", L.boom(.55, 60, 34, .7, .4, b), t0, .8); HITS.append(t0); HITS.append(t0 + 1)
    if b % 4 == 3 or two and b % 2:
        for j in range(6):
            put("percusion", L.taiko(.3 + .08 * j, 104 - 6 * j, .25, 40 + j), t0 + 1.0 + j * B / 4, .7)
for t0, d in ((12, 3.6), (56, 3.5)):  # subidas
    k = 0; t = 0.0
    while t < d:
        x = t / d; put("percusion", L.taiko(.2 + .6 * x, 60 + 30 * x, .25, k), t0 + t, .6); t += B if x < .4 else B / 2 if x < .75 else B / 4; k += 1

# ------------------------------------------------------------------ alarma y sirena del faro
def put_alarm(a, b, v0, v1):
    x = alarm(b - a, 1.0); e = np.linspace(v0, v1, len(x)) * np.clip(np.arange(len(x)) / (.4 * SR), 0, 1) * np.clip((len(x) - np.arange(len(x))) / (.05 * SR), 0, 1)
    put("alarma", x * e, a, 1, -.35); put("alarma", np.roll(x * e, 960), a, .7, .5)
put_alarm(12, 15.7, .1, .7); put_alarm(24, 32, .35, .55); put_alarm(55, 59.7, .08, .9); put_alarm(60, 64, .6, .35); put_alarm(72, 77.7, .45, .9)
for t, d, v in ((5.6, 2.2, .35), (16, 1.6, .7), (24, 1.6, .6), (32, 2.6, .7), (40, 2.4, .5), (48, 2.4, .7), (52, 2.4, .8), (56, 2.6, .9), (60, 1.8, .9), (68, 1.6, .7), (78, 2.8, .8), (86, 2.6, .35)):
    put("faro", foghorn(d, v), t)

# ------------------------------------------------------------------ nostalgia: piano gastado y caja de musica
def nana(b, v, box=0.0, sparse=False, octave=0):
    c = PROG[b]
    for q, m, l in NANA[c]:
        if sparse and q in (1.5, 3):
            continue
        t = b * BAR + q * B + rng.uniform(0, .02)
        put("piano", piano(m + octave, v, 4.0), t)
        if box:
            put("cajita", glk.note(m + 12, None, .5), t, box, .3)
def left(b, v):
    root, ns = CH[PROG[b]]; r = root if root > 36 else root + 12
    for s, m in enumerate((r, ns[0], ns[2], ns[1])):
        put("piano", piano(m, v * (1 if s == 0 else .75), 3.0), b * BAR + s * B + rng.uniform(0, .02), .8)
for b in range(0, 4):
    nana(b, .40 + .02 * b, .35, sparse=b < 2)
for b in range(4, 8):
    nana(b, .5, .25); left(b, .34)
for b in WORLD:  # la nana se tuerce: solo caja de musica, a contratiempo y con el semitono
    c = PROG[b]
    for q, m, l in NANA[c]:
        put("cajita", glk.note(m + 12, None, .6), b * BAR + q * B + .25 * (b % 2), .42, .4 * (-1) ** int(q))
        put("cajita", glk.note(m + 12, None, .4), b * BAR + q * B + .25 * (b % 2) + .375, .16, -.4 * (-1) ** int(q))
for b in NIGHT:
    nana(b, .44 + .02 * (b - 22), .22 if b >= 26 else 0); left(b, .32 + .015 * (b - 22))
for b in range(30, 38):  # en la persecucion final, la nana vuelve en violines
    for q, m, l in NANA[PROG[b]]:
        for o, p in ((0, -.3), (12, -.5)):
            put("cuerdas", vio.note(m + o, l * B, .85, .04, .25), b * BAR + q * B, .9, p)
for b in range(39, 43):
    nana(b, .52 - .03 * (b - 39), .4); left(b, .36 - .03 * (b - 39))
for q, m, v in ((0, 69, .4), (1.5, 74, .36), (3, 77, .33), (5, 76, .28)):  # termina sin resolver, en el segundo grado
    put("piano", piano(m, v, 5), 86 + q * B); put("cajita", glk.note(m + 12, None, .4), 86 + q * B, .35, .3)
put("piano", piano(38, .35, 4), 86); put("piano", piano(45, .28, 4), 86.02)
# cinta vieja: la afinacion ondula y se pierden agudos
t = np.arange(N + 8 * SR) / SR
wob = .00115 * np.sin(2 * np.pi * .62 * t) + .00016 * np.sin(2 * np.pi * 5.1 * t) + .0015
for k, w in (("piano", 1.0), ("cajita", 1.3)):
    for ch in (0, 1):
        ST[k][:, ch] = np.interp(t - wob * w, t, ST[k][:, ch])
ST["piano"] = dsp.lp(dsp.saturate(ST["piano"] * .9, .5), 5200)
crack = np.zeros(N); ix = rng.integers(0, N, 900); crack[ix] = rng.normal(0, 1, 900) * rng.random(900) ** 3
crack = dsp.bp(crack, 900, 7000) * 1.6 + dsp.bp(rng.standard_normal(N), 1500, 6000) * .008

# ------------------------------------------------------------------ cuerdas, coro, bajo
for b, c in enumerate(PROG):
    root, ns = CH[c]; t0 = b * BAR; r = root if root > 35 else root + 12
    if b in NIGHT or b in END or 4 <= b < 8:
        v = .22 + .05 * (b - 22) if b in NIGHT else .5 - .06 * (b - 39) if b in END else .3
        for s, m, p in ((cel, r, .35), (cel, r + 7, .25), (vla, ns[1], .1), (vio, ns[2], -.3)):
            put("cuerdas", s.note(m, BAR + .1, v, .45, 1.0), t0 - .05, v, p)
    if b in D2:
        for s, m, p in ((cel, r, .35), (vla, ns[0], .1), (vla, ns[1], -.1)):
            put("cuerdas", s.note(m, BAR, .8, .1, .4), t0, .7, p)
    if b < 45:
        lv = .35 if b < 4 else .5 if b < 8 else .8 if b < 16 else .75 if b < 22 else .35 if b < 30 else .85 if b < 39 else .4
        put("bajo", L.sub_bass(root if root > 35 else root + 12, BAR * .93, lv), t0)
        if b in D1 or b in D2:
            for s in range(8):
                put("bajo", dsp.lp(L.saw(np.full(int(.2 * SR), L.mtof(r)), 0.) * L.env_adsr(int(.2 * SR), .004, .08, .5, .15, .05), 420) * .35, t0 + s * B / 2)
# tremolos en semitono: la inquietud
def trem(a, d, notes, v0, v1, s=vtr):
    for j, m in enumerate(notes):
        x = s.note(m, d, .6, .5, .3); put("tremolo", x * np.linspace(v0, v1, len(x)), a, 1, -.5 + j * .9 / max(1, len(notes) - 1))
trem(4, 8, (69, 70), .12, .3); trem(12, 3.7, (69, 70, 76), .3, 1.0)
for j, a in enumerate(range(32, 44, 4)):
    trem(a, 4, ((74, 75), (77, 78), (69, 70))[j], .5, .7); trem(a, 4, (38, 39), .4, .6, ctr)
trem(52, 4, (81, 82), .1, .4); trem(56, 3.7, (69, 70, 76, 81), .4, 1.1); trem(76, 1.7, (69, 70, 75, 81), .7, 1.0); trem(78, 8, (81,), .3, .08)
for a, d, n, v in ((0, 8, (50, 57), .35), (32, 4, (50, 57, 62), .8), (36, 4, (51, 58, 63), .8), (40, 4, (46, 53, 62), .8), (44, 8, (50, 57), .4), (52, 7.6, (50, 57, 65), .6), (60, 8, (50, 57, 62, 65), .9), (68, 9.7, (51, 58, 62, 67), .9), (78, 8, (50, 57, 65), .5)):
    put("coro", L.choir_chord(n, d, v, "o" if d > 4 or a == 0 else "u", 1.0, 1.4, int(a)), a - .3)

# ------------------------------------------------------------------ efectos (en segundos = fotograma/30)
GONG = perc("gongHit_f.wav", 6); CR = perc("cymbal-crash1_ff_rr1.wav", 3.5); BOW = [perc(f"susCymb1-bow-{j}.wav", 4) for j in (1, 2, 3)]; REV = dsp.fade(CR[:2 * SR][::-1], 1.2, .01)
for t_, v in ((8, .45), (16, .8), (32, .7), (60, .9), (78, .7)):
    put("efectos", GONG, t_, v)
for t_, v in ((16, .45), (24, .25), (60, .5), (68, .35), (72, .3)):
    put("efectos", CR, t_, v)
for j, t_ in enumerate((.3, 4, 32.5, 36, 40, 45, 53, 79.5)):
    put("efectos", BOW[j % 3], t_, .4)
for t_, v in ((8, .3), (16, .5), (32, .35), (60, .55), (78, .4)):
    put("efectos", REV, t_ - 2, v)
for t_, v in ((8, .8), (16, 1.1), (32, .9), (44, .5), (60, 1.2), (78, 1.0)):
    put("efectos", L.boom(v, seed=int(t_)), t_, .8)
for a, b, v in ((12.5, 15.75, .45), (55.5, 59.75, .5), (75.5, 78, .45)):
    put("efectos", dsp.fade(L.riser(b - a, v, int(a)), 0, .02), a, .5)
for j, c in enumerate((510, 540, 555, 570, 630, 660, 675, 690, 750, 780, 795, 870, 900, 915, 930, 1080, 1200, 1920, 2040, 2070, 2100, 2130, 2160, 2220, 2235, 2250, 2265)):
    d = .5 if c < 1000 or c > 2030 else 1.1
    put("efectos", L.whoosh(d, .6, j, 1 if j % 2 else -1, .8 + .25 * (j % 3)), c / 30 - d * .62, .45)
put("efectos", L.whoosh(2.4, .6, 77, 1, .6), 33.67, .45)
for t_ in (48, 52, 56):  # paso del haz del faro
    put("efectos", L.whoosh(2.2, .7, t_, -1, .4), t_ - 1.36, .55)
put("efectos", L.light_thunk(.8, 4), 47.75, .6)
for t_ in np.arange(32, 44, 2):
    put("percusion", L.heartbeat(.9), t_, 1.0)
for t_ in (57, 58, 59):
    put("percusion", L.heartbeat(.7), t_, .8)
put("efectos", L.thunder(4, .5, 3), 40, .4); put("efectos", L.whoosh(2.2, .6, 92, 1, .5), 85.2, .5)
t = np.arange(N) / SR
for ch in (0, 1):
    x = L.pink(N, rng); sw = .4 + .6 * np.clip(np.sin(2 * np.pi * t / 7.3 + ch * .9) * .6 + np.sin(2 * np.pi * t / 4.6 + 2 + ch) * .4, 0, 1) ** 1.4
    ST["mar"][:N, ch] = dsp.hp(L.svf(x, 320 + 2000 * sw, np.full(N, .7), 0), 140) * sw + L.wind(DUR, .5, 5 + ch)[:N, ch] * .5
ST["mar"][:N] *= np.interp(t, [0, 2, 7, 8.5, 15, 16, 43, 45, 47, 56, 59.5, 60, 77.5, 80, 87, 89.5], [.2, .6, .8, .5, .3, .1, .15, .6, .7, .5, .2, .08, .08, .6, .8, 0])[:, None]

# ------------------------------------------------------------------ mezcla
duck = np.ones(N + 8 * SR)
for h in HITS:
    i = int(h * SR); m = int(.28 * SR); duck[i:i + m] = np.minimum(duck[i:i + m], 1 - .45 * (1 - np.linspace(0, 1, m) ** 1.4))
for k in ("bajo", "ostinato", "tremolo", "coro"):
    ST[k] *= duck[:, None]
ST["ostinato"] = dsp.eq(dsp.hp(ST["ostinato"], 110), dsp.peaking(2800, 3, .8)); ST["coro"] = dsp.hp(ST["coro"], 150); ST["tremolo"] = dsp.hp(ST["tremolo"], 90)
act = lambda x: np.sqrt(np.mean(x[np.abs(x).max(1) > 1e-3 * np.abs(x).max()] ** 2) + 1e-12)
TARGET = dict(piano=-20, cajita=-29, cuerdas=-23, ostinato=-18, tremolo=-28, metal=-17, faro=-23, alarma=-25, bajo=-24, coro=-27, percusion=-19, reloj=-25, efectos=-23, mar=-30)
SEND = dict(piano=.35, cajita=.6, cuerdas=.4, ostinato=.16, tremolo=.4, metal=.3, faro=.55, alarma=.7, bajo=0, coro=.5, percusion=.18, reloj=.25, efectos=.3, mar=0)
ir = dsp.make_ir(4.2, seed=9, damping_hz=4500); ir = ir / np.sqrt((ir ** 2).sum(0).mean())
mix, snd = new(), new()
for k in ST:
    ST[k] = ST[k] * (10 ** (TARGET[k] / 20) / act(ST[k])); mix += ST[k]; snd += ST[k] * SEND[k]
wet = dsp.convolve_stereo(snd, ir)[:len(mix)] * .6
nost = np.interp(t, [0, 8, 9, 44, 45, 58, 59, 78, 79, 88, 90], [1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 0])
mix = (mix + wet)[:N]; mix += (crack * nost * .05)[:, None] * [1, .9]
# corte casi en seco justo antes de cada estallido
mix *= np.interp(t, [0, 8, 15.68, 15.74, 15.98, 16, 31.9, 33, 45, 56, 59.68, 59.74, 59.98, 60, 78, 80, 88, 90], [.85, .72, .85, .08, .08, 1, 1, .8, .62, .68, .85, .08, .08, 1.08, 1.08, .85, .75, 0])[:, None]
mix = dsp.eq(dsp.hp(mix, 32), dsp.lowshelf(95, -2.0), dsp.highshelf(5500, 3.0)); mix, _ = dsp.compressor(mix, -16, 2.0, 25, 180, 8)
M = pyln.Meter(SR)
for _ in range(3):
    mix = dsp.limiter(mix * 10 ** ((-14 - M.integrated_loudness(mix)) / 20), -1.5); mix = mix[0] if isinstance(mix, tuple) else mix
mix = dsp.fade(mix[:N], .02, .6)
print("LUFS", round(M.integrated_loudness(mix), 1), "pico dB", round(20 * np.log10(np.abs(mix).max()), 1))
for a, b, n in ((0, 8, "intro"), (8, 16, "titulo"), (16, 32, "elementos"), (32, 44, "mundos"), (44, 56, "noche"), (56, 60, "subida"), (60, 78, "vuelta"), (78, 90, "final")):
    s = slice(a * SR, b * SR); X = np.abs(np.fft.rfft(mix[s].mean(1))) ** 2; f = np.fft.rfftfreq((b - a) * SR, 1 / SR); z = lambda lo, hi: round(100 * X[(f >= lo) & (f < hi)].sum() / X.sum(), 1)
    print(f"{n:10s}{M.integrated_loudness(mix[s]):6.1f} LUFS  %<120:{z(0, 120)} 120-500:{z(120, 500)} .5-2k:{z(500, 2000)} 2-8k:{z(2000, 8000)} >8k:{z(8000, 24000)} ", {k: int(round(20 * np.log10(np.sqrt(np.mean(ST[k][s] ** 2)) + 1e-6))) for k in ST})
sf.write(f"{PUBLIC}/audio/mix.wav", mix.astype(np.float32), SR, subtype="PCM_24")
