"""Pista de imagen de «Ida y vuelta»: 2700 fotogramas a 1920x1080 a partir de las dos tomas.

  plates.py CARPETA stills 100 500 ...   -> CARPETA/still_XXXX.jpg
  plates.py CARPETA render               -> CARPETA/plate.mp4 y CARPETA/fg/ (rocas y faro recortados, para el titulo)
La CARPETA debe tener ya fr/ y track.json (track.py y lamp.py). 1 compas = 60 fotogramas, 1 pulso = 15.
"""
import sys, json, math, os, subprocess
import cv2, numpy as np
from multiprocessing import Pool

cv2.setNumThreads(1)
W = sys.argv[1]
OW, OH, N = 1920, 1080, 2700
T = json.load(open(f"{W}/track.json"))
A = {n: {k: np.array(v) for k, v in T[n].items() if k != "n"} for n in ("v1", "v2")}
LEN = {n: T[n]["n"] for n in ("v1", "v2")}
LAMP = np.stack([T["lamp"]["x"], T["lamp"]["y"]], 1)
YY, XX = np.mgrid[0:OH, 0:OW].astype(np.float32)
QY, QX = np.mgrid[0:OH // 4, 0:OW // 4].astype(np.float32) * 4

clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
smooth = lambda x: (lambda t: t * t * (3 - 2 * t))(clamp(x))
out3 = lambda x: 1 - (1 - clamp(x)) ** 3
out5 = lambda x: 1 - (1 - clamp(x)) ** 5
in3 = lambda x: clamp(x) ** 3
inout = lambda x: (lambda t: 4 * t ** 3 if t < .5 else 1 - (2 - 2 * t) ** 3 / 2)(clamp(x))
lerp = lambda a, b, t: a + (b - a) * t
beat = lambda i, p=15, d=5.0: math.exp(-(i % p) / d)


# ------------------------------------------------------------------ camara virtual
def src(n, f):
    f = int(round(clamp(f, 0, LEN[n] - 1)))
    return cv2.imread(f"{W}/fr/{n}_{f:04d}.jpg"), f


def mat(n, f, zoom, dx=0.0, dy=0.0, rot=0.0, cx=OW / 2, cy=OH / 2):
    """El punto (dx,dy), medido en px de la toma desde el cruce sol/horizonte, cae en (cx,cy). Horizonte nivelado."""
    a = A[n]
    sx = a["sx"][f]; sy = a["hm"][f] * sx + a["hb"][f]
    th = math.radians(rot) - math.atan(a["hm"][f]); k = zoom * 1.5
    c, s = math.cos(th) * k, math.sin(th) * k
    r = math.radians(rot); ox, oy = k * (dx * math.cos(r) - dy * math.sin(r)), k * (dx * math.sin(r) + dy * math.cos(r))
    return np.array([[c, -s, cx - ox - c * sx + s * sy], [s, c, cy - oy - s * sx - c * sy]], np.float64)


def view(n, f, zoom, dx=0.0, dy=0.0, rot=0.0, cx=OW / 2, cy=OH / 2, blur=0):
    """blur: numero de fotogramas de la toma que se funden (estela de movimiento a alta velocidad)."""
    if blur >= 2:
        acc = np.zeros((OH, OW, 3), np.uint16); k = min(6, int(blur) + 1)
        for j in range(k):
            im, ff = src(n, f + blur * (j / k - .5))
            acc += cv2.warpAffine(im, mat(n, ff, zoom, dx, dy, rot, cx, cy), (OW, OH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        return (acc // k).astype(np.uint8)
    im, ff = src(n, f)
    o = cv2.warpAffine(im, mat(n, ff, zoom, dx, dy, rot, cx, cy), (OW, OH), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
    return cv2.addWeighted(o, 1.45, cv2.GaussianBlur(o, (0, 0), 1.6 * max(1, zoom * .8)), -.45, 0)


# ------------------------------------------------------------------ color
def curve(lift=0., gamma=1., gain=1., s=0.35):
    x = np.linspace(0, 1, 256); y = np.clip(x * gain, 0, 1) ** (1 / gamma)
    y = lerp(y, y * y * (3 - 2 * y), s) + lift * (1 - x)
    return np.clip(y * 255, 0, 255).astype(np.uint8)


def lut3(b, g, r):
    return np.stack([curve(*b), curve(*g), curve(*r)], 1).reshape(1, 256, 3)


GR = {  # (LUT azul, verde, rojo), saturacion
    "oro": (lut3((.012, .98, 1.0, .45), (.0, 1.0, 1.02, .45), (.004, 1.06, 1.08, .45)), 1.28),
    "agua": (lut3((.03, 1.22, 1.16, .55), (.012, 1.12, 1.06, .55), (.0, .92, 1.0, .55)), 1.2),
    "piedra": (lut3((.014, 1.16, 1.32, .75), (.006, 1.18, 1.30, .75), (.0, 1.20, 1.34, .75)), .5),
    "fuego": (lut3((.0, .62, .9, .5), (.0, .74, .92, .5), (.02, 1.25, 1.16, .5)), 1.25),
    "aire": (lut3((.02, 1.18, 1.15, .35), (.01, 1.16, 1.12, .35), (.01, 1.16, 1.12, .35)), 1.12),
}


def sat(img, s):
    l = np.array([.114, .587, .299]); m = np.eye(3) * s + np.outer(np.ones(3), l) * (1 - s)
    return cv2.transform(img, m)


def grade(img, g="oro"):
    l, s = GR[g]
    return sat(cv2.LUT(img, l), s)


def add(img, o, k=1.0):
    return cv2.addWeighted(img, 1.0, o, k, 0)


def up(q):
    return cv2.resize(q, (OW, OH), interpolation=cv2.INTER_LINEAR)


def bloom(img, k=.45, th=175):
    q = cv2.resize(img, (OW // 4, OH // 4), interpolation=cv2.INTER_AREA)
    h = cv2.subtract(q, (th, th, th, 0))
    return add(img, up(cv2.addWeighted(cv2.GaussianBlur(h, (0, 0), 10), 1.2, cv2.GaussianBlur(h, (0, 0), 45), 1.3, 0)), k)


_v = 1 - .5 * np.clip((np.hypot((XX - 960) / 1100, (YY - 540) / 720) - .45) / .9, 0, 1) ** 1.6
VIG = cv2.merge([(_v * 255).astype(np.uint8)] * 3)
_r = np.random.default_rng(3)
GRAIN = [cv2.merge([np.clip(128 + 30 * cv2.GaussianBlur(_r.standard_normal((OH, OW)).astype(np.float32), (0, 0), .8) * 1.6, 0, 255).astype(np.uint8)] * 3) for _ in range(5)]


def finish(img, i, grain=.13, vig=True):
    if vig:
        img = cv2.multiply(img, VIG, scale=1 / 255)
    return cv2.addWeighted(img, 1, GRAIN[(i * 3 + i // 5) % 5], grain, -128 * grain)


def radial(img, s, c=(960, 540)):
    """Desenfoque de zoom de intensidad s (0..1)."""
    if s < .02:
        return img
    h = cv2.resize(img, (960, 540), interpolation=cv2.INTER_AREA); acc = np.zeros((540, 960, 3), np.uint16)
    for j in range(12):
        z = 1 + s * .55 * j / 11
        acc += cv2.warpAffine(h, np.float32([[z, 0, c[0] / 2 * (1 - z)], [0, z, c[1] / 2 * (1 - z)]]), (960, 540), borderMode=cv2.BORDER_REFLECT)
    return cv2.addWeighted(up((acc // 12).astype(np.uint8)), min(1, s * 3), img, 1 - min(1, s * 3), 0)


def whip(img, s, d=1, vertical=False):
    if s < .02:
        return img
    if vertical:
        img = cv2.transpose(img)
    w = img.shape[1]; sh = int(d * s * w * .45)
    img = cv2.warpAffine(img, np.float32([[1, 0, sh], [0, 1, 0]]), (w, img.shape[0]), borderMode=cv2.BORDER_REFLECT)
    img = cv2.blur(img, (int(s * 520) | 1, 1), borderType=cv2.BORDER_REFLECT)
    return cv2.transpose(img) if vertical else img


def white(img, s, col=(225, 242, 255)):
    return cv2.addWeighted(img, 1 - s, np.full_like(img, col), s, 0) if s > .004 else img


def glow_at(img, x, y, s, col=(120, 200, 255), sx=130, sy=130):
    g = np.exp(-((QX - x) / sx) ** 2 - ((QY - y) / sy) ** 2) * s
    return add(img, up(np.clip(g[..., None] * np.array(col), 0, 255).astype(np.uint8)))


# ------------------------------------------------------------------ apertura y cierre: la linea que se vuelve horizonte
def line(img, y, half, w=1.0, a=1.0, cx=960):
    """Linea de luz centrada en cx, media longitud half."""
    e = np.clip((half - np.abs(QX[0] - cx)) / (30 + half * .5), 0, 1) ** 1.3
    e = cv2.resize(e.astype(np.float32)[None], (OW, 1))[0]
    core = np.exp(-((YY[:, :1] - y) / (1.3 * w)) ** 2) + .30 * np.exp(-((YY[:, :1] - y) / (9 * w)) ** 2) + .10 * np.exp(-((YY[:, :1] - y) / (40 * w)) ** 2)
    hot = .55 + .45 * np.exp(-((XX[0] - cx) / 420) ** 2)
    m = core * (e * hot)[None] * a
    return add(img, np.clip(m[..., None] * np.array([150, 214, 255]), 0, 255).astype(np.uint8))


HY = 590  # altura del horizonte en las tomas amplias
SX = 1130


def aperture(img, y, h):
    """Deja ver solo una franja de media altura h alrededor de y, con borde suave."""
    s = 4 + h * .12
    m = (np.clip((h - np.abs(YY[:, :1] - y)) / s + .5, 0, 1) * 255).astype(np.uint8)
    return cv2.multiply(img, cv2.merge([np.repeat(m, OW, 1)] * 3), scale=1 / 255)


def s_open(i, n):
    img = np.zeros((OH, OW, 3), np.uint8)
    if i >= 105:
        z = lerp(1.22, 1.13, out3((i - 105) / 255))
        img = bloom(grade(view("v1", i - 105, z, cx=SX, cy=HY)), .4)
        h = 2 + 700 * inout((i - 112) / 122) ** 1.3
        img = aperture(img, HY, h)
    img = finish(img, i, .13 * clamp((i - 105) / 60))
    p = smooth(i / 18)  # chispa inicial
    a = p * (1 - smooth((i - 150) / 75))
    half = 6 + 1300 * inout((i - 22) / 88)
    img = line(img, HY, half, 1 + .9 * beat(i, 60, 9) * (i < 150), a * (.85 + .3 * beat(i, 60, 9)), SX)
    return glow_at(img, SX, HY, .8 * a * (1 - .5 * smooth((i - 22) / 88)), sx=120, sy=60)


def s_title(i, n):
    return finish(bloom(grade(view("v1", i + 135, lerp(1.13, 1.16, i / n), cx=SX, cy=HY)), .4), i)


def s_rush(i, n):  # acelera hacia el sol hasta fundir en blanco
    t = i / n; e = in3(t)
    f = 255 + 60 * t + 200 * t ** 2.2
    z = 1.16 * (1 + 3.6 * e)
    img = view("v1", f, z, cx=lerp(SX, 960, smooth(t)), cy=lerp(HY, 560, smooth(t)), blur=(60 + 440 * t ** 1.2) / n * .8)
    return white(finish(radial(bloom(grade(img), .4 + .7 * e), .75 * e), i), in3((t - .72) / .28))


# ------------------------------------------------------------------ los cuatro elementos
def crop(n, f0, sp, z0, z1, p0, p1, g, rot=(0, 0), bl=.35, kick=.07):
    def fn(i, m):
        t = i / m; q = out3(t * 1.0)
        z = lerp(z0, z1, q) * (1 + kick * beat(i, 15, 4))
        img = view(n, f0 + sp * i, z, lerp(p0[0], p1[0], q), lerp(p0[1], p1[1], q), lerp(*rot, q), blur=abs(sp) if abs(sp) >= 3 else 0)
        return finish(bloom(grade(img, g), bl), i)
    return fn


def heat(img, i, a=5.0):
    dx = a * np.sin(YY[:, :1] / 17 + i * .55) + a * .6 * np.sin(YY[:, :1] / 7 - i * .8)
    return cv2.remap(img, XX + dx.astype(np.float32), YY, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def s_fire(z0, z1, f0, dy0, dy1, a):
    def fn(i, m):
        t = out3(i / m); z = lerp(z0, z1, t) * (1 + .08 * beat(i, 15, 4))
        return finish(bloom(heat(grade(view("v2" if f0 < 0 else "v1", abs(f0) + i, z, 0, lerp(dy0, dy1, t)), "fuego"), i, a), .5), i)
    return fn


def s_strobe(i, m):  # las dos tomas alternan con el sol clavado en el centro
    k = i // 10
    img = view(("v1", "v2")[k % 2], (60, 300, 160, 420, 260, 500)[k % 6] + i, 1.55 + .05 * k, 0, 10)
    return finish(bloom(grade(img, "fuego" if k % 2 else "oro"), .5), i)


# ------------------------------------------------------------------ mundos imposibles
def s_mirror(i, n):
    t = i / n
    img = grade(view("v1", 150 + i * 1.6, 1.22, cx=1060, cy=790 + 30 * t))
    low = img[540:]
    img = np.vstack([cv2.flip(low, 0), low])
    r = 180 * inout((i - 50) / 62) + 5 * math.sin(t * 3)
    a = math.radians(r); z = max(abs(math.cos(a)) + abs(math.sin(a)) * 16 / 9, abs(math.sin(a)) * 1 + abs(math.cos(a)))
    z = 1.04 * (z ** .82) + .05 * beat(i, 30, 5)
    M = cv2.getRotationMatrix2D((960, 540), r, z)
    img = cv2.warpAffine(img, M, (OW, OH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return finish(bloom(img, .35), i)


def s_planet(i, n):
    im, f = src("v2", 170 + i)
    M = mat("v2", f, 1.0, cx=1180, cy=600); base = cv2.warpAffine(im, M, (OW, OH), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    e = out5(i / 75)
    R = lerp(1500, 255, e) * (1 + .05 * beat(i, 30, 6)) * (1 + .10 * smooth((i - 75) / 45))
    dx, dy = XX - 960, YY - 545
    r = np.sqrt(dx * dx + dy * dy) + 1e-3
    th = np.arctan2(dx, -dy) + (1.9 * (1 - e) + .55 * i / n)  # 0 = arriba
    th = np.mod(th + np.pi, 2 * np.pi) - np.pi
    q = r / R
    v = np.where(q < 1, 600 + 470 * (1 - q ** .85), 600 - 590 * (1 - np.maximum(q, 1) ** -.75)).astype(np.float32)
    u = (1180 + th / np.pi * 960).astype(np.float32)
    u = np.where(u > 1919, u - 1920, u).astype(np.float32)  # el sol en th=0; la costura se funde en u=0/1920
    a = cv2.remap(base, u, v, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    w = 260.0
    u2 = np.where(u < w, 1920 + u, u - 1920).astype(np.float32)
    b = cv2.remap(cv2.copyMakeBorder(base, 0, 0, 0, int(w) + 4, cv2.BORDER_REFLECT), np.where(u < w, u2, u).astype(np.float32), v, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    k = np.clip(1 - u / w, 0, 1); k = (k * k * (3 - 2 * k))[..., None]
    img = (a * (1 - k) + b * k).astype(np.uint8)
    return finish(bloom(grade(img), .35), i)


def s_kaleido(i, n):
    t = i / n
    im, f = src("v2", 60 + i * 2)
    a = A["v2"]; sx, sy = a["sx"][f], a["hm"][f] * a["sx"][f] + a["hb"][f] - 18
    dx, dy = XX - 960, YY - 540
    r = np.sqrt(dx * dx + dy * dy); seg = 2 * np.pi / (12 if i >= 60 else 8)
    th = np.arctan2(dy, dx) + .9 * t + .25 * math.floor(i / 30)
    th = np.abs(np.mod(th, seg) - seg / 2)
    k = lerp(.95, .42, out3(t)) * (1 - .07 * beat(i, 15, 5))
    ph = -2.2 + 2.6 * t
    img = cv2.remap(im, (sx + r * k * np.cos(th + ph)).astype(np.float32), (sy + r * k * np.sin(th + ph)).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    img = finish(bloom(grade(img), .4), i)
    return cv2.multiply(img, np.full_like(img, int(255 * (1 - in3((t - .8) / .2))), np.uint8), scale=1 / 255)


# ------------------------------------------------------------------ noche y faro
_s = np.random.default_rng(11); NS = 1500
SP = np.stack([_s.uniform(-1500, 1300, NS), -_s.uniform(6, 760, NS) ** 1.0], 1)
SM = _s.pareto(2.2, NS) * .32 + .16; SF = _s.uniform(0, 6.28, NS)
_mw = np.zeros((270, 480), np.float32)
for _o, _k in ((40, .5), (16, .3), (6, .2)):
    _mw += _k * cv2.resize(_s.standard_normal((270 // _o + 2, 480 // _o + 2)).astype(np.float32), (480, 270), interpolation=cv2.INTER_CUBIC)
_d = (QX - 520) * .62 + (QY - 180) * .78
MW = np.clip(np.exp(-(_d / 230) ** 2) * (.62 + .45 * _mw), 0, 1)


def night(img, k, cx, cy, i, z):
    """k: 0 = dia, 1 = noche. Convierte el sol en luna y enciende las estrellas."""
    L = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    d = np.hypot(XX - cx, (YY - cy + 26 * z) * 1.15)
    L *= 1 - .52 * np.exp(-(d / (270 * z)) ** 2)
    c = np.clip(L - .12, 0, 1) ** 1.45
    nt = np.stack([.036 + c * 1.02, .018 + c * .72, .010 + c * .47], 2)
    sky = np.clip((cy - YY) / (420 * z), 0, 1)
    nt *= (1 - .45 * sky)[..., None]
    st = np.zeros((OH, OW), np.float32)
    px = cx + SP[:, 0] * z; py = cy + SP[:, 1] * z
    tw = .7 + .3 * np.sin(SF + i * (.12 + .1 * np.sin(SF * 3)))
    for x, y, m, w in zip(px, py, SM, tw):
        if 2 < x < OW - 3 and 2 < y < OH - 3:
            hz = clamp((cy - y) / (170 * z)); v = min(1.6, m * w) * hz
            st[int(y), int(x)] += v
            if m > .62:
                for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    st[int(y) + b, int(x) + a] += v * .55
    st = cv2.GaussianBlur(st, (0, 0), .75) * 4.2
    mw = up(MW.astype(np.float32)) * sky * .26
    clear = np.clip(1.25 - 2.6 * np.clip(L - .30, 0, 1), 0, 1) * (YY < cy - 3)
    nt += ((st + mw) * clear)[..., None] * np.array([1.0, .90, .80], np.float32)
    o = np.clip(nt * 255, 0, 255).astype(np.uint8)
    return cv2.addWeighted(o, k, img, 1 - k, 0) if k < 1 else o


def s_dusk(i, n):  # cae la noche sobre el final de la toma 2
    z = 1.14; img = grade(view("v2", 478 + i, z, cx=SX, cy=HY))
    return finish(bloom(night(img, smooth(i / 50), SX, HY, i, z), .3), i)


def s_night(i, n):
    z = lerp(1.14, 1.2, i / n); f = min(429, i)
    cx = lerp(SX, 1200, smooth(i / n)); day = grade(view("v1", f, z, cx=cx, cy=HY)); img = night(day, 1, cx, HY, i + 60, z)
    M = mat("v1", f, z, cx=cx, cy=HY); lx, ly = (M @ np.array([LAMP[f][0], LAMP[f][1], 1])).tolist()
    on = clamp((i - 52) / 8)
    if on > 0:
        # giro de 4 s; mira a camara en los segundos 48, 52, 56 y 60
        ph = 2 * math.pi * (i + 1380 - 1440) / 120
        s, c = math.sin(ph), math.cos(ph)
        dx, dy = QX - lx, QY - ly
        ds = np.hypot(dx, dy) + 1
        ax = np.array([s, .10 * c - .015]); ax /= np.hypot(*ax) + 1e-6
        ca = (dx * ax[0] + dy * ax[1]) / ds; ang = np.arccos(np.clip(ca, -1, 1))
        wd = .050 + .70 * abs(c) ** 7 + 5 / ds
        near = 1.0 if c > 0 else .62
        reach = 300 + 2300 * abs(s)
        bm = (np.exp(-(ang / wd) ** 2) * .85 + .25 * np.exp(-(ang / (wd * 2.6)) ** 2)) * np.exp(-ds / reach) * np.clip(ds / 14, 0, 1)
        bm *= near * on * (.35 + .75 * abs(s) ** .7)
        B = np.clip(up(bm.astype(np.float32)), 0, 1)
        hide = 1 - np.exp(-((XX - cx) / 330) ** 2 - ((YY - HY + 30) / 190) ** 2) * np.clip((HY + 130 - YY) / 130, 0, 1)  # el sol no reaparece bajo el haz
        lit = cv2.multiply(day, cv2.merge([(B * hide * 255).astype(np.uint8)] * 3), scale=1 / 255)
        img = add(img, lit, 1.0)
        img = add(img, np.clip(B[..., None] * np.array([150, 205, 228]), 0, 255).astype(np.uint8))
        fl = max(0, c) ** 26 * on; sc = .6 + 1.1 * i / n
        img = glow_at(img, lx, ly, .9 * on, (170, 225, 255), 15 * sc, 15 * sc)
        g = (.55 * on * np.exp(-ds / (38 * sc)) + fl * (.95 * np.exp(-ds / (120 * sc)) + .30 * np.exp(-ds / 620)))[..., None]
        img = add(img, up(np.clip(g * np.array([130, 200, 250]), 0, 255).astype(np.uint8)))
        if fl > .02:
            img = glow_at(img, lx, ly, fl, (190, 200, 215), 1100 * sc, 7)
    if 150 <= i < 172:  # estrella fugaz
        t = (i - 150) / 22; x0, y0 = 1560 - 560 * t, 110 + 190 * t; l = 190 * math.sin(math.pi * t)
        o = np.zeros_like(img)
        for j in range(14):
            q = j / 14; v = int(235 * (1 - q) ** 2 * math.sin(math.pi * t))
            cv2.line(o, (int(x0 + l * q), int(y0 - l * .34 * q)), (int(x0 + l * (q + .08)), int(y0 - l * .34 * (q + .08))), (v, v, v), 2, cv2.LINE_AA)
        img = add(img, cv2.GaussianBlur(o, (0, 0), .8))
    img = finish(bloom(img, .3), i, .11)
    return white(img, in3((i - 402) / 18), (215, 240, 255))


# ------------------------------------------------------------------ segundo estallido: la vuelta
def s_back(i, n):  # retroceso a golpes: cada pulso es un tiron
    b = i / 15; k = math.floor(b); f = 45 + 60 * (k + out5(b - k)); sp = 60 / 15 * 5 * (1 - (b - k)) ** 4
    img = view("v2", f, lerp(1.35, 1.14, i / n) * (1 + .10 * beat(i, 15, 4)), cx=lerp(960, SX, i / n), cy=HY, blur=sp)
    return finish(radial(bloom(grade(img), .4), .35 * (1 - (b - k)) ** 5), i)


def s_fuse(i, n):  # las dos tomas en un solo cuadro; el corte gira alrededor del sol
    z = 1.42 + .05 * beat(i, 15, 5); c = (960, HY)
    a = grade(view("v1", 60 + i * 2.6, z, cx=c[0], cy=c[1]), "oro"); b = grade(view("v2", 60 + i * 2.6, z, cx=c[0], cy=c[1]), "agua")
    ang = math.pi / 2 + math.pi * inout((i - 45) / 62)
    d = (XX - c[0]) * math.sin(ang) - (YY - c[1] + 24) * math.cos(ang)
    m = np.clip(d + .5, 0, 1)[..., None].astype(np.float32)
    img = (a * (1 - m) + b * m).astype(np.uint8)
    ln = np.exp(-(d / 1.6) ** 2) + .25 * np.exp(-(d / 9) ** 2)
    return finish(add(bloom(img, .4), np.clip(ln[..., None] * np.array([190, 230, 255]), 0, 255).astype(np.uint8)), i)


def s_strips(i, n):  # rebanadas de tiempo
    k = (4, 4, 6, 6, 10, 10, 16, 16)[i // 15]; out = np.zeros((OH, OW, 3), np.uint8); w = OW / k
    z = 1.2; cache = {}
    for j in range(k):
        n_ = ("v1", "v2")[j % 2]; f = (40 + i * 3 + j * 480 / k) % 500; f = 5 * round(f / 5) if k > 10 else round(f)
        if (n_, f) not in cache:
            cache[(n_, f)] = grade(view(n_, f, z, cx=SX - 60, cy=HY), "agua" if j % 2 else "oro")
        x0, x1 = round(j * w), round((j + 1) * w)
        off = int((1 if j % 2 else -1) * 700 * (1 - out5((i % 15) / 9)) * (i % 30 < 15) * (.5 if i >= 30 else 1))
        out[:, x0:x1] = np.roll(cache[(n_, f)], off, 0)[:, x0:x1]
        out[:, x0:min(OW, x0 + 2)] //= 3
    return finish(bloom(out, .35), i)


def s_rings(i, n):  # anillos concentricos alrededor del sol
    t = i / n; z = 1.5 + .3 * t; c = (960, 520)
    d = np.hypot(XX - c[0], YY - c[1]); out = np.zeros((OH, OW, 3), np.uint8); K = 7
    for j in range(K):
        r0, r1 = 120 * j ** 1.12, 120 * (j + 1) ** 1.12
        sgn = 1 if j % 2 else -1
        rot = sgn * (150 + 12 * j) * (1 - out3(clamp(i / 52 - .03 * j))) if j else 0
        img = grade(view(("v1", "v2")[j % 2], 200 + 2 * i + 30 * j, z, rot=rot, cx=c[0], cy=c[1] + 20), "oro" if j % 2 == 0 else "fuego")
        m = (d >= r0) & (d < (r1 if j < K - 1 else 9e9)); out[m] = img[m]
        if j:
            out[np.abs(d - r0) < 1.2] = (200, 230, 250)
    return finish(bloom(out, .4), i)


def s_double(i, n):  # doble exposicion y caida hacia la luz
    t = i / n; e = in3(t)
    a = grade(view("v1", 200 + 4 * i, 1.2 + 2.6 * e, cx=960, cy=560, blur=4)); b = grade(view("v2", 520 - 4 * i, 1.2 + 1.6 * e, rot=180, cx=960, cy=520, blur=4), "fuego")
    img = 255 - cv2.multiply(255 - a, 255 - cv2.convertScaleAbs(b, alpha=.8), scale=1 / 255)
    return white(finish(radial(bloom(img, .5), .2 * beat(i, 15, 5) + .7 * e, (960, 560)), i), in3((t - .7) / .3))


# ------------------------------------------------------------------ final
def s_end(i, n):
    img = np.zeros((OH, OW, 3), np.uint8)
    if i < 290:
        z = lerp(1.24, 1.13, smooth(i / 260))
        img = bloom(grade(view("v2", 215 + i, z, cx=SX, cy=HY)), .42)
        img = aperture(img, HY, max(0, 900 * (1 - inout((i - 215) / 70)) ** 1.6))
    img = finish(img, i, .13 * (1 - smooth((i - 250) / 35)))
    a = smooth((i - 235) / 40) * (1 - smooth((i - 333) / 22))
    half = 1300 * (1 - inout((i - 262) / 78)) + 4
    img = line(img, HY, half, 1, a, lerp(SX, 960, inout((i - 250) / 70)))
    return white(img, .9 * (1 - out3(i / 16)) if i < 16 else 0)


C = crop
SHOTS = [
    (0, 240, s_open), (240, 360, s_title), (360, 480, s_rush),
    # agua
    (480, 510, C("v2", 4, 1, 2.3, 2.0, (260, 240), (200, 215), "agua")), (510, 540, C("v1", 455, 1, 1.9, 2.3, (0, 190), (0, 215), "agua")),
    (540, 555, C("v2", 70, 1, 2.9, 2.6, (60, 170), (30, 190), "agua", (90, 82))), (555, 570, C("v1", 480, 1, 2.6, 2.9, (330, 130), (290, 150), "agua")),
    (570, 600, C("v1", 330, 4, 1.35, 1.6, (90, 120), (60, 150), "agua")),
    # piedra
    (600, 630, C("v1", 405, 1, 1.75, 2.0, (-400, 190), (-380, 200), "piedra")), (630, 660, C("v2", 118, 1, 2.6, 2.3, (-520, 80), (-480, 90), "piedra")),
    (660, 675, C("v1", 360, 1, 3.0, 3.3, (-540, 60), (-545, 60), "piedra", (-4, 0))), (675, 690, C("v1", 495, 1, 2.6, 2.3, (-560, 180), (-520, 190), "piedra")),
    (690, 720, C("v1", 150, 5, 1.3, 1.5, (-330, 130), (-330, 150), "piedra")),
    # fuego
    (720, 750, s_fire(3.6, 3.0, 40, -25, -25, 3)), (750, 780, s_fire(2.0, 2.4, 470, 90, 160, 4)),
    (780, 795, s_fire(5.2, 4.4, -300, -22, -22, 6)), (795, 810, s_fire(2.8, 3.3, -20, 40, 40, 4)), (810, 840, s_strobe),
    # aire
    (840, 870, C("v1", 10, 2, 2.0, 1.75, (-190, -265), (-90, -250), "aire")), (870, 900, C("v2", 30, 2, 2.0, 2.3, (300, -120), (260, -130), "aire")),
    (900, 915, C("v1", 200, 2, 1.7, 1.5, (0, -170), (0, -150), "aire", (180, 168))), (915, 930, C("v2", 12, 1, 3.2, 3.0, (415, 180), (400, 178), "aire")),
    (930, 960, C("v2", 180, 6, 1.5, 1.16, (-60, -60), (-80, -20), "aire", (-7, 0))),
    (960, 1080, s_mirror), (1080, 1200, s_planet), (1200, 1320, s_kaleido),
    (1320, 1380, s_dusk), (1380, 1800, s_night),
    (1800, 1920, s_back), (1920, 2040, s_fuse), (2040, 2160, s_strips), (2160, 2220, s_rings),
    (2220, 2235, C("v2", 10, 2, 2.4, 2.1, (250, 230), (200, 215), "agua")), (2235, 2250, C("v1", 372, 1, 2.7, 3.0, (-560, 70), (-560, 75), "piedra")),
    (2250, 2265, s_fire(4.6, 3.8, 90, -22, -22, 5)), (2265, 2280, C("v1", 60, 2, 1.9, 1.7, (-170, -260), (-120, -250), "aire")),
    (2280, 2340, s_double), (2340, 2700, s_end),
]
# transiciones en los cortes: (fotograma, tipo)
CUTS = {510: "l", 540: "z", 555: "r", 570: "z", 600: "f", 630: "r", 660: "z", 675: "l", 690: "z", 720: "f", 750: "u", 780: "z", 795: "u", 810: "z",
        840: "f", 870: "l", 900: "z", 915: "r", 930: "z", 960: "f", 1080: "z", 1200: "z", 1920: "z", 2040: "u", 2160: "z", 2220: "l", 2235: "r", 2250: "l", 2265: "r", 2280: "f"}
FLASH = {480: 14, 1800: 14}


def render(i):
    a, b, fn = next(s for s in SHOTS if s[0] <= i < s[1])
    img = fn(i - a, b - a)
    for c, k in CUTS.items():
        d = i - c
        if -4 <= d < 5:
            s = (1 - abs(d + .5) / 5) ** 1.8; sg = -1 if d < 0 else 1
            if k in "lr":
                img = whip(img, s, sg * (1 if k == "r" else -1) * -1)
            elif k == "u":
                img = whip(img, s, -sg, True)
            elif k == "z":
                img = radial(img, s * .8)
            elif d >= 0:
                img = white(radial(img, s * .6), s * .75)
    for c, L in FLASH.items():
        if 0 <= i - c < L:
            img = white(img, .95 * (1 - (i - c) / L) ** 2)
    return img


def title_fg(i):
    """Rocas y faro con transparencia, para que el titulo pase por detras (fotogramas 236-360)."""
    img = render(i); g = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (0, 0), 1.0).astype(np.float32)
    ref = cv2.blur(g, (301, 41)); m = np.clip((np.minimum(62, ref * .9) - g) / 14, 0, 1); m[:HY + 6] = 0
    n, lab, st, _ = cv2.connectedComponentsWithStats((m > .3).astype(np.uint8))
    # el espigon es la mancha oscura que contiene la base de la torre
    f = i - 105 if i < 240 else i - 240 + 135
    M = mat("v1", f, 1.14, cx=SX, cy=HY); x, y = M @ np.array([LAMP[f][0], LAMP[f][1], 1])
    lab0 = np.bincount(lab[int(y) + 30:int(y) + 160, int(x) - 60:int(x) + 60].ravel(), minlength=n); lab0[0] = 0
    keep = cv2.dilate((lab == lab0.argmax()).astype(np.uint8), np.ones((5, 5), np.uint8))
    # relleno: todo lo que queda bajo el contorno superior del espigon es primer plano
    body = keep.copy(); body[(np.abs(XX - x) < 36) & (YY < y + 100)] = 0  # la torre no proyecta relleno hacia abajo
    sil = np.maximum.accumulate(cv2.morphologyEx(body, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8)), 0)
    hol = cv2.morphologyEx(sil, cv2.MORPH_CLOSE, np.ones((1, 141), np.uint8))  # tapa huecos, 45 px por debajo del contorno
    sil[45:] = np.maximum(sil[45:], hol[:-45])
    # la celosia del faro es fina: se recorta por contraste local
    bx = (YY > y - 5) & (YY < y + 90) & (np.abs(XX - x) < 6 + .24 * np.maximum(YY - y, 0))
    tw = np.clip((cv2.blur(g, (61, 5)) * .88 - g) / 8, 0, 1) * bx
    a = np.maximum(np.maximum(m * keep, sil * (YY > HY + 30)), tw)
    return cv2.merge([img, (cv2.GaussianBlur(a.astype(np.float32), (0, 0), .7) * 255).astype(np.uint8)])


def job(r):
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{OW}x{OH}", "-r", "30", "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "11", "-g", "15", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-threads", "1",
                          f"{W}/seg_{r[0]:04d}.mp4"], stdin=subprocess.PIPE)
    for i in range(*r):
        p.stdin.write(render(i).tobytes())
    p.stdin.close(); p.wait()
    return r


def fg(i):
    cv2.imwrite(f"{W}/fg/{i:04d}.webp", title_fg(i), [cv2.IMWRITE_WEBP_QUALITY, 92])


def still(i):
    cv2.imwrite(f"{W}/still_{i:04d}.jpg", cv2.resize(render(i), (960, 540), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 88])


if __name__ == "__main__":
    if sys.argv[2] == "stills":
        ids = [int(x) for x in sys.argv[3:]]
        with Pool(4) as p:
            p.map(still, ids, 1)
        k = 4; ims = [cv2.resize(cv2.imread(f"{W}/still_{i:04d}.jpg"), (640, 360)) for i in ids]
        for i, m in zip(ids, ims):
            cv2.putText(m, str(i), (8, 26), 0, .8, (0, 255, 255), 2)
        ims += [ims[0] * 0] * (-len(ims) % k)
        cv2.imwrite(f"{W}/sheet.jpg", np.vstack([np.hstack(ims[j:j + k]) for j in range(0, len(ims), k)]))
    elif sys.argv[2] == "fg":
        with Pool(4) as p:
            p.map(fg, range(240, 372), 4)
    else:
        os.makedirs(f"{W}/fg", exist_ok=True)
        rs = [(a, min(a + 50, N)) for a in range(0, N, 50)]
        with Pool(4) as p:
            p.map(fg, range(240, 372))
            for r in p.imap_unordered(job, rs, 1):
                print(r, flush=True)
        open(f"{W}/segs.txt", "w").write("".join(f"file 'seg_{a:04d}.mp4'\n" for a, _ in rs))
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-i", f"{W}/segs.txt", "-c", "copy", f"{W}/plate.mp4"], check=True)
