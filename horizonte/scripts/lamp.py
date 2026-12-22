"""Sigue la lampara del faro en la toma 1 desde t=13 s (punto marcado a mano) hacia ambos lados."""
import sys, json, cv2, numpy as np
from scipy.signal import savgol_filter
W = sys.argv[1]
T = json.load(open(f"{W}/track.json"))
G = lambda i: cv2.cvtColor(cv2.imread(f"{W}/fr/v1_{i:04d}.jpg"), cv2.COLOR_BGR2GRAY)
pos = {390: (158.0, 361.0)}
for step, end in ((-1, -1), (1, 430)):
    x, y = pos[390]; vx = vy = 0.0
    for i in range(390 + step, end, step):
        g = G(i).astype(np.float32)
        px, py = x + vx, y + vy
        x0, y0 = max(0, int(px) - 14), int(py) - 12
        c = g[y0:y0 + 40, x0:int(px) + 15]
        dark = np.clip(np.median(c[:, [0, 1, 2, -3, -2, -1]], axis=1, keepdims=True) - c - 14, 0, None)
        # columna del eje: centro de lo oscuro; punta: primera fila con oscuridad suficiente
        cx = (dark[8:32].sum(0) * np.arange(c.shape[1])).sum() / max(dark[8:32].sum(), 1)
        k = int(round(cx)); col = dark[:, max(0, k - 1):k + 2].max(1)
        rows = np.where((col[:-2] > 6) & (col[1:-1] > 6) & (col[2:] > 6))[0]
        if len(rows):
            nx, ny = x0 + cx, y0 + rows[0] + 1.5
            nx, ny = px + np.clip(nx - px, -2, 2), py + np.clip(ny - py, -2, 2)
            vx, vy = 0.9 * vx + 0.1 * (nx - x), 0.9 * vy + 0.1 * (ny - y)
            x, y = nx, ny
        else:
            x, y = px, py
        pos[i] = (x, y)
ks = sorted(pos)
a = np.array([pos[k] for k in ks]); s = savgol_filter(a, 31, 2, axis=0)
T["lamp"] = dict(x=s[:, 0].tolist(), y=s[:, 1].tolist())
print(ks[0], ks[-1])
json.dump(T, open(f"{W}/track.json", "w"))
R = []
for i in range(0, ks[-1], 40):
    f = cv2.copyMakeBorder(cv2.imread(f"{W}/fr/v1_{i:04d}.jpg"), 60, 60, 80, 80, cv2.BORDER_REFLECT)
    x, y = int(s[i, 0]) + 80, int(s[i, 1]) + 60
    c = cv2.resize(f[y - 50:y + 50, x - 70:x + 70], None, fx=3, fy=3)
    cv2.circle(c, (210, 150), 5, (0, 0, 255), 1); R.append(c)
R += [R[-1] * 0] * (-len(R) % 4)
cv2.imwrite(f"{W}/lamp.jpg", np.vstack([np.hstack(R[i:i + 4]) for i in range(0, len(R), 4)]))
