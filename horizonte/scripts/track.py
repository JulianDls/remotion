"""Sigue el sol, el horizonte y la torre del faro en las dos tomas. Uso: track.py CARPETA (con v1.mp4 y v2.mp4)."""
import sys, json, cv2, numpy as np
from scipy.signal import savgol_filter
W = sys.argv[1]
out = {}
for name in ("v1", "v2"):
    cap = cv2.VideoCapture(f"{W}/{name}.mp4")
    suns, hor, gs = [], [], []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        cv2.imwrite(f"{W}/fr/{name}_{len(suns):04d}.jpg", f, [cv2.IMWRITE_JPEG_QUALITY, 98])
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        # sol: solo la zona por encima del reflejo
        m = (g[250:400] > 248).astype(np.uint8)
        n, lab, st, c = cv2.connectedComponentsWithStats(m)
        k = 1 + np.argmax(st[1:, 4])
        suns.append((st[k, 0] + st[k, 2] / 2, 250 + st[k, 1] + st[k, 3] / 2, st[k, 2]))
        # horizonte: recta que maximiza el salto cielo->mar cerca de la base del sol
        gb = cv2.GaussianBlur(g, (15, 1), 0).astype(np.float32)
        d = np.clip(gb[320:416] - gb[323:419], 0, 14)
        xs = np.array([x for x in range(10, 1275, 6) if abs(x - suns[-1][0]) > 100])
        base = 250 + st[k, 1] + st[k, 3] if not hor else hor[-1][0] * suns[-1][0] + hor[-1][1]
        s0, rad, ms = (0.0, 14, 0.06) if not hor else (hor[-1][0], 5, 0.012)
        best = (-1, None)
        for sl in np.arange(s0 - ms, s0 + ms + 1e-9, 0.0015):
            for y0 in np.arange(base - rad, base + rad, 0.5):
                yy = np.clip(np.round(y0 + sl * (xs - suns[-1][0]) - 321.5).astype(int), 0, 95)
                v = d[yy, xs].sum()
                if v > best[0]:
                    best = (v, (sl, y0 - sl * suns[-1][0]))
        p = np.array(best[1])
        hor.append(p)
        gs.append(g)
    suns, hor = np.array(suns), np.array(hor)
    sm = lambda a, w=11: savgol_filter(a, w, 2)
    out[name] = dict(n=len(suns), sx=sm(suns[:, 0]).tolist(), sy=sm(suns[:, 1]).tolist(),
                     hm=sm(hor[:, 0], 15).tolist(), hb=sm(hor[:, 1], 15).tolist())
    print(name, len(suns), "sol", suns[::60, 0], "horizonte en el sol", (hor[:, 0] * suns[:, 0] + hor[:, 1])[::60].round(1), "inclin", np.degrees(hor[::60, 0]).round(2),
          "ruido", np.std(np.diff(suns[:, 0])), np.std(np.diff(hor[:, 1])))
json.dump(out, open(f"{W}/track.json", "w"))
