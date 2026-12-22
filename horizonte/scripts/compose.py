"""Banda sonora original de «Ida y vuelta»: 90 s, 120 pulsos/min, si menor -> re mayor. Escribe public/audio/mix.wav.
Piano, cuerdas y platos: VS Chamber Orchestra 2 CE (CC0) en .cache/samples/vsco. Lo demas es sintesis."""
import os, numpy as np, soundfile as sf, pyloudnorm as pyln
import dsp, score_lib as L
from common import PUBLIC, SAMPLES

SR = 48000; B = .5; BAR = 2.0; DUR = 90.0; N = int(DUR * SR)
rng = np.random.default_rng(5)
new = lambda: np.zeros((N + 8 * SR, 2))
ST = {k: new() for k in ("piano", "cuerdas", "arpegio", "acordes", "bajo", "melodia", "bateria", "efectos", "mar")}


def put(s, x, t, g=1.0, p=0.0):
    if x.ndim == 1:
        x = dsp.pan(x, p)
    dsp.add_at(ST[s], x, max(0, t), gain=g)


# ------------------------------------------------------------------ armonia (un acorde por compas)
CH = {"Bm": (47, [59, 62, 66, 71]), "G": (43, [59, 62, 67, 71]), "D": (50, [57, 62, 66, 69]), "A": (45, [57, 61, 64, 69]), "D/F#": (42, [57, 62, 66, 69])}
PROG = ["D", "G", "D", "G"] + ["Bm", "G", "D", "A"] * 3 + ["G", "A", "Bm", "D", "G", "A"] + ["Bm", "G", "D", "A"] * 4 + ["G"] + ["D", "G", "D/F#", "G", "D", "D"]
assert len(PROG) == 45
HOOK = {  # (pulso, nota, duracion en pulsos)
    "Bm": [(0, 78, 1.5), (1.5, 76, .5), (2, 74, 1), (3, 78, 1)], "G": [(0, 74, 1.5), (1.5, 76, .5), (2, 78, 1), (3, 74, 1)],
    "D": [(0, 81, 1.5), (1.5, 78, .5), (2, 76, 1), (3, 74, 1)], "A": [(0, 76, 1.5), (1.5, 73, .5), (2, 76, 1), (3, 69, 1)]}

# ------------------------------------------------------------------ bateria
def kick(v=1.0):
    n = int(.42 * SR); t = np.arange(n) / SR
    y = np.sin(2 * np.pi * np.cumsum(47 + 120 * np.exp(-t / .028)) / SR) * np.exp(-t / .13)
    c = dsp.bp(rng.standard_normal(n), 1500, 6000) * np.exp(-t / .004) * .35
    return dsp.saturate((y + c) * 1.1, 1.2) * v


def clap(v=1.0):
    n = int(.4 * SR); t = np.arange(n) / SR; e = sum(np.exp(-np.clip(t - d, 0, None) / .008) * (t >= d) for d in (0, .011, .023)) * .5 + np.exp(-np.clip(t - .03, 0, None) / .09) * (t >= .03)
    return dsp.bp(rng.standard_normal(n), 900, 7500) * e * v * .7


def hat(v=1.0, d=.03):
    n = int((d * 6 + .02) * SR); t = np.arange(n) / SR
    return dsp.hp(rng.standard_normal(n), 7500) * np.exp(-t / d) * v * .32


KICKS = []
def k_at(t, v=1.0):
    KICKS.append((t, v)); put("bateria", kick(v), t, .85)


for b in list(range(8, 16)) + list(range(30, 38)):  # estallidos: a negras
    t0 = b * BAR; two = b >= 30
    for q in range(4):
        k_at(t0 + q * B)
        put("bateria", hat(.9, .055), t0 + (q + .5) * B, p=.15)
    for q in (1, 3):
        put("bateria", clap(1.0), t0 + q * B)
    for s in range(16):
        put("bateria", hat(.32 + .2 * (s % 2) + .1 * rng.random(), .018), t0 + s * B / 4, p=-.3 + .6 * (s % 2))
    if b % 4 == 3:
        for j in range(8):
            put("bateria", L.taiko(.35 + .06 * j, 92 - 5 * j, .3, j), t0 + 1.0 + j * B / 4, .7)
    if two:
        put("bateria", L.taiko(.8, 62, .6, b), t0, .8); put("bateria", L.taiko(.55, 78, .5, b + 90), t0 + 1.25, .7)
for b in range(16, 22):  # mundos: medio tiempo
    t0 = b * BAR
    k_at(t0); k_at(t0 + 1.25, .7)
    put("bateria", clap(1.1), t0 + 1.0); put("bateria", L.taiko(.7, 66, .7, b), t0 + 1.0)
    for s in range(8):
        put("bateria", hat(.35 + .25 * (s % 2), .025), t0 + s * B / 2, p=.35 * (-1) ** s)
for t0, bars in ((12.0, 2), (56.0, 2), (76.0, 1)):  # subidas
    k = 0; t = t0; end = t0 + bars * BAR - .25
    while t < end:
        x = (t - t0) / (bars * BAR); step = B if x < .5 else B / 2 if x < .75 else B / 4
        put("bateria", clap(.25 + .6 * x), t); put("bateria", L.taiko(.3 + .5 * x, 70 + 40 * x, .25, k), t, .6); t += step; k += 1
for q in range(8):
    k_at(8 + q * 1.0 if q < 4 else 12 + (q - 4) * B, .7)

# bombeo: todo lo sostenido respira con el bombo
duck = np.ones(N + 8 * SR)
for t, v in KICKS:
    i = int(t * SR); m = int(.34 * SR); e = 1 - .72 * v * (1 - np.linspace(0, 1, m) ** 1.4); duck[i:i + m] = np.minimum(duck[i:i + m], e)

# ------------------------------------------------------------------ sintetizadores
def pluck(m, v, cut):
    n = int(.5 * SR); t = np.arange(n) / SR; f = np.full(n, L.mtof(m))
    x = L.saw(f, rng.random()) + L.saw(f * 1.006, rng.random()) + .5 * L.saw(f * .5, rng.random())
    x = L.svf(x, 250 + cut * np.exp(-t / .07), np.full(n, 1.6), 0)
    return x * np.exp(-t / .16) * np.clip(t / .002, 0, 1) * v * .16


def lead(m, d, v):
    n = int((d + .25) * SR); t = np.arange(n) / SR; vib = 1 + .004 * np.sin(2 * np.pi * 5.4 * t) * np.clip((t - .15) / .3, 0, 1); out = np.zeros((n, 2))
    for j, c in enumerate((-9, -3, 4, 10)):
        out += dsp.pan(L.saw(L.mtof(m) * vib * 2 ** (c / 1200), rng.random()), -.6 + .4 * j)
    out += dsp.pan(np.sin(2 * np.pi * L.mtof(m) * np.cumsum(vib) / SR) * 1.6, 0)
    for c in (0, 1):
        out[:, c] = L.svf(out[:, c], 900 + 3600 * np.exp(-t / .35), np.full(n, .9), 0)
    return out * L.env_adsr(n, .008, .2, .7, d, .22)[:, None] * v * .10


def bass(m, d, v):
    n = int((d + .06) * SR); t = np.arange(n) / SR; f = np.full(n, L.mtof(m))
    x = L.svf(L.saw(f, 0.) + .7 * L.saw(f * 1.004, .3), 140 + 900 * np.exp(-t / .09), np.full(n, 1.3), 0) * .5 + np.sin(2 * np.pi * f * t) * .75
    return dsp.saturate(x, .8) * L.env_adsr(n, .004, .1, .8, d, .05) * v * .5


ARP = [0, 2, 1, 3, 2, 3, 1, 2, 0, 2, 3, 1, 3, 2, 1, 2]
for b, c in enumerate(PROG):
    t0 = b * BAR; root, notes = CH[c]; d1, d2, w, nt, fin = 8 <= b < 16, 30 <= b < 39, 16 <= b < 22, 22 <= b < 30, b >= 39
    low = root - 12 if root >= 45 else root
    if 4 <= b < 16 or d2 or w or 26 <= b < 30:
        op = 700 + 700 * (b - 4) if b < 8 else 3600 if d1 else 4600 if d2 else 1700 if w else 500 + 700 * (b - 26)
        for s in range(16):
            if w and s % 2:
                continue
            m = notes[ARP[s]] + (12 if s % 8 >= 4 or d2 else 0)
            put("arpegio", pluck(m, (.8 if s % 4 == 0 else .55) * (.6 if b < 8 or 26 <= b < 30 else 1), op), t0 + s * B / 4, p=.5 * np.sin(s * 1.3))
    if d1 or d2:
        put("acordes", L.saw_pad([n + 12 for n in notes] + notes, BAR - .02, 1.0, 5200 if d2 else 3800, .01, .08, 16, 5, b), t0, .85)
        for s in range(8):
            put("bajo", bass(low + (12 if s % 4 == 3 else 0), B / 2 * .9, .95), t0 + s * B / 2)
        for q, m, l in HOOK[c] if b < 38 else [(0, 83, 4)]:
            put("melodia", lead(m, l * B * .92, 1.0 if d2 else .85), t0 + q * B)
            if d2:
                put("melodia", lead(m - 12, l * B * .92, .55), t0 + q * B)
    elif w:
        put("acordes", L.saw_pad(notes, BAR, 1.0, 1500, .05, .3, 18, 5, b), t0, .85); put("bajo", bass(low, 1.1, .9), t0); put("bajo", bass(low, .6, .8), t0 + 1.25)
        for q, m in ((0, notes[3] + 12), (.75, notes[2] + 12), (1.5, notes[1] + 12), (2.5, notes[2] + 12)):
            put("melodia", lead(m, .3, .5), t0 + q * B)
    elif 4 <= b < 8:
        put("acordes", L.saw_pad(notes, BAR, .8, 500 + 450 * (b - 4), .1, .3, 14, 4, b), t0, .7); put("bajo", L.sub_bass(low, BAR * .95, .7), t0)
    elif nt or fin or b < 4:
        put("bajo", L.sub_bass(low, BAR * .95, .30 if b >= 4 else .16), t0); put("acordes", L.saw_pad(notes, BAR, .6, 520 if not fin else 1100, .7, 1.4, 12, 4, b), t0, .6)

# ------------------------------------------------------------------ piano y cuerdas
MAP = {}
P = f"{SAMPLES}/Keys/Upright Piano"
for ln in open(f"{P}/MappingChart.txt", errors="ignore"):
    if ln[:1].isdigit():
        a, m = ln.strip().split("=")
        if os.path.exists(f"{P}/Player_dyn2_rr1_{int(a):03d}.wav"):
            MAP[int(a)] = int(m)
def piano(m, v=.6, d=4.0):
    lay = 1 if v < .45 else 2 if v < .75 else 3
    k = min(MAP, key=lambda a: abs(MAP[a] - m))
    f = next((g for y in (lay, 2, 1) for g in [f"{P}/Player_dyn{y}_rr1_{k:03d}.wav"] if os.path.exists(g)), None)
    x, sr = sf.read(f, dtype="float64"); x = x if x.ndim == 2 else np.stack([x, x], 1); x = dsp.resample(x, sr, SR)
    on = np.argmax(np.abs(x).max(1) > .02 * np.abs(x).max()); x = x[max(0, on - 200):on + int((d + 1) * SR)]
    x = np.stack([dsp.pitch_shift_resample(x[:, c], m - MAP[k]) for c in (0, 1)], 1)[:int(d * SR)]
    return dsp.fade(x / (np.abs(x).max() + 1e-9), .001, min(1.2, d * .4)) * v ** 1.3
for t, m, v in ((1.0, 78, .4), (2.5, 74, .35), (4.0, 81, .45), (5.0, 78, .4), (6.0, 76, .45), (7.0, 74, .45), (2.0, 50, .35), (4.0, 43, .4), (6.0, 50, .4), (7.0, 57, .3)):
    put("piano", piano(m, v, 4), t, .8)
for b in range(4, 8):
    c = PROG[b]
    for q, m, l in HOOK[c]:
        put("piano", piano(m, .6 + .04 * (b - 4), 2.2), b * BAR + q * B, .75)
for b in range(22, 30):  # la misma melodia, sola, en la noche
    c = PROG[b]; root, notes = CH[c]; t0 = b * BAR
    for q, m, l in ([(HOOK[c][0]), (HOOK[c][2])] if b < 26 else HOOK[c]):
        put("piano", piano(m, .42 + .03 * (b - 22), 3.5), t0 + q * B + rng.uniform(0, .012), .95)
    for s, m in enumerate((root, root + 7, root + 12, notes[1], notes[2], notes[1], root + 12, root + 7)):
        put("piano", piano(m, .30 + .02 * (b - 22) + (.06 if s == 0 else 0), 2.5), t0 + s * B / 2 + rng.uniform(0, .012), .7)
for b, c in zip(range(39, 44), ("D", "G", "D", "A", "D")):
    root, notes = CH[PROG[b]]; t0 = b * BAR
    line = HOOK[c] if b < 42 else [(0, 74, 2), (2, 76, 2)] if b == 42 else [(0, 78, 4)]
    for q, m, l in line:
        put("piano", piano(m, .62 - .06 * (b - 39), 4.5), t0 + q * B, 1.0)
    for s, m in enumerate((root, root + 7, root + 12, notes[2]) if b < 43 else (38, 50, 57)):
        put("piano", piano(m, .45 - .04 * (b - 39), 4), t0 + s * B, .8)
RX = r"_(?P<note>[A-G]#?)(?P<oct>\d)_v(?P<vel>\d)"
def sec(inst, key):
    r = f"{SAMPLES}/Strings/{inst} Section"; d = next(x for x in os.listdir(r) if x.lower() == key)
    return L.Sampler(f"Strings/{inst} Section/{d}", RX)
vio, vla, cel = sec("Violin", "susvib"), sec("Viola", "susvib"), sec("Cello", "susvib")
for b, c in enumerate(PROG):
    if b < 2:
        continue
    root, notes = CH[c]; big = 8 <= b < 16 or 30 <= b < 39
    v = .22 if b < 4 else .35 + .08 * (b - 4) if b < 8 else .7 if big else .4 if b < 22 else .2 + .05 * (b - 22) if b < 30 else .62 - .07 * (b - 39)
    for s, m, p in ((cel, root, .4), (cel, root + 7, .3), (vla, notes[1], .1), (vio, notes[3], -.35), (vio, notes[2] + 12, -.45)):
        put("cuerdas", s.note(m, BAR + .1, v, .25, .8), b * BAR - .05, v * .8, p)

# ------------------------------------------------------------------ efectos (en segundos = fotograma/30)
cym = lambda n: dsp.resample(sf.read(f"{SAMPLES}/Percussion/{n}", dtype="float64")[0], sf.info(f"{SAMPLES}/Percussion/{n}").samplerate, SR)
CR = cym("cymbal-crash1_ff_rr1.wav"); CR = CR if CR.ndim == 2 else np.stack([CR, CR], 1); CR = CR / np.abs(CR).max()
REV = dsp.fade(CR[:int(2 * SR)][::-1], 1.2, .01)
for t, v in ((8, .9), (16, 1.1), (32, .8), (44, .55), (60, 1.2), (78, 1.0)):
    put("efectos", L.boom(v, seed=int(t)), t, .8)
for t, v in ((16, .5), (24, .3), (32, .35), (60, .55), (68, .35), (72, .3), (78, .45)):
    put("efectos", CR[:int(3.5 * SR)], t, v)
for t, v in ((8, .3), (16, .4), (32, .25), (60, .45), (78, .35)):
    put("efectos", REV, t - 2, v)
for a, b, v in ((12, 16, .55), (55, 60, .6), (75.5, 78, .5)):
    put("efectos", dsp.fade(L.riser(b - a, v, int(a)), 0, .02), a, .55)
cuts = [510, 540, 555, 570, 630, 660, 675, 690, 750, 780, 795, 870, 900, 915, 930, 1080, 1200, 1920, 2040, 2070, 2100, 2130, 2160, 2220, 2235, 2250, 2265]
for j, c in enumerate(cuts):
    d = .5 if c < 1000 or c > 2030 else 1.1
    put("efectos", L.whoosh(d, .6, j, 1 if j % 2 else -1, 1.0 + .3 * (j % 3)), c / 30 - d * .62, .5)
put("efectos", L.whoosh(2.4, .6, 77, 1, .7), 1.67 + 32, .45)  # giro del mundo espejo
for t in (48, 52, 56):  # paso del haz del faro
    put("efectos", L.whoosh(2.2, .7, t, -1, .45), t - 1.36, .6); put("efectos", L.boom(.35, 50, 32, 1.6, 0, t), t, .5)
put("efectos", L.light_thunk(.7, 4), 47.75, .5)
put("efectos", L.whoosh(2.0, .6, 91, -1, .6), 5.6, .55); put("efectos", L.whoosh(2.2, .6, 92, 1, .5), 85.2, .5)
# mar: dos oleajes de ruido con vaiven independiente
t = np.arange(N) / SR
for ch in (0, 1):
    x = L.pink(N, rng); sw = .45 + .55 * np.clip(np.sin(2 * np.pi * t / 7.3 + ch * .9) * .6 + np.sin(2 * np.pi * t / 4.6 + 2 + ch) * .4, 0, 1) ** 1.4
    ST["mar"][:N, ch] = dsp.hp(L.svf(x, 380 + 2600 * sw, np.full(N, .7), 0), 160) * sw
lev = np.interp(t, [0, 2, 7, 8.5, 15, 16, 43, 45, 47, 56, 59.5, 60, 77.5, 80, 87, 89.5], [0, .5, .8, .4, .3, .1, .1, .45, .6, .5, .2, .08, .08, .55, .8, 0])
ST["mar"][:N] *= lev[:, None]

# ------------------------------------------------------------------ mezcla
def delay(x, g=.38, d=.375, reps=5):
    y = x.copy(); s = int(d * SR)
    for k in range(1, reps):
        z = np.zeros_like(x); z[s * k:] = dsp.lp(x[:-s * k], 4500 - 500 * k)[:, ::-1] if k % 2 else x[:-s * k]; y += z * g ** k
    return y
ST["arpegio"] = delay(dsp.hp(ST["arpegio"], 220)); ST["melodia"] = delay(ST["melodia"], .28)
for k in ("arpegio", "acordes", "bajo", "cuerdas", "melodia"):
    ST[k] *= (duck if k in ("bajo", "acordes") else .45 + .55 * duck)[:, None]
ST["acordes"] = dsp.hp(ST["acordes"], 170); ST["cuerdas"] = dsp.hp(ST["cuerdas"], 90); ST["piano"] = dsp.hp(ST["piano"], 55)
rms = lambda x: np.sqrt(np.mean(x[np.abs(x).max(1) > 1e-4] ** 2) + 1e-12)
TARGET = dict(piano=-21, cuerdas=-23, arpegio=-25, acordes=-23, bajo=-20, melodia=-22, bateria=-17, efectos=-23, mar=-29)
SEND = dict(piano=.30, cuerdas=.35, arpegio=.22, acordes=.15, bajo=0, melodia=.25, bateria=.06, efectos=.25, mar=0)
ir = dsp.make_ir(3.2, seed=7); ir = ir / np.sqrt((ir ** 2).sum(0).mean())
mix = new(); snd = new()
for k in ST:
    g = 10 ** (TARGET[k] / 20) / rms(ST[k]); ST[k] = ST[k] * g; mix += ST[k]; snd += ST[k] * SEND[k]
mix = (mix + dsp.convolve_stereo(snd, ir)[:len(mix)] * .55)[:N]
# arco dinamico y corte seco justo antes de cada estallido
arc = np.interp(t, [0, 8, 15.7, 15.76, 15.98, 16, 32, 44, 45, 56, 59.7, 59.76, 59.98, 60, 78, 80, 88, 90], [.8, .8, .9, .12, .12, 1, .95, .85, .82, .95, 1.0, .12, .12, 1.08, 1.08, 1.0, .9, 0])
mix *= arc[:, None]
mix = dsp.eq(dsp.hp(mix, 30), dsp.lowshelf(95, -2.5), dsp.peaking(2600, 1.5, .7), dsp.highshelf(5500, 5.0)); mix, _ = dsp.compressor(mix, -16, 2.0, 25, 180, 8)
m = pyln.Meter(SR)
for _ in range(3):
    mix = dsp.limiter(mix * 10 ** ((-14 - m.integrated_loudness(mix)) / 20), -1.5)
    mix = mix[0] if isinstance(mix, tuple) else mix
mix = dsp.fade(mix[:N], .02, .6)
print("LUFS", m.integrated_loudness(mix), "pico dB", 20 * np.log10(np.abs(mix).max()))
for a, b, n in ((0, 8, "intro"), (8, 16, "titulo"), (16, 32, "elementos"), (32, 44, "mundos"), (44, 60, "noche"), (60, 78, "vuelta"), (78, 90, "final")):
    s = slice(a * SR, b * SR); lv = {k: round(20 * np.log10(np.sqrt(np.mean(ST[k][s] ** 2)) + 1e-9)) for k in ST}
    X = np.abs(np.fft.rfft(mix[s].mean(1))) ** 2; f = np.fft.rfftfreq((b - a) * SR, 1 / SR); tot = X.sum()
    print(f"{n:10s} {m.integrated_loudness(mix[s]):6.1f} LUFS  bandas% <120:{100 * X[f < 120].sum() / tot:.0f} 120-500:{100 * X[(f >= 120) & (f < 500)].sum() / tot:.0f} .5-2k:{100 * X[(f >= 500) & (f < 2000)].sum() / tot:.0f} 2-8k:{100 * X[(f >= 2000) & (f < 8000)].sum() / tot:.1f} >8k:{100 * X[f >= 8000].sum() / tot:.1f}", lv)
sf.write(f"{PUBLIC}/audio/mix.wav", mix.astype(np.float32), SR, subtype="PCM_24")
