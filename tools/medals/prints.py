"""The print files, one for each medal in each metal: python3 tools/medals/prints.py <outdir> [id ...] -> <outdir>/<id>-<metal>.stl
A closed solid with upright sides and a flat back, so it prints lying down with no supports. tools/check-medals.mjs proves every one."""
import sys, json, os, struct; import sheet; from relief import *
mesh = ctypes.CDLL(os.environ.get('MESH_SO', '/tmp/medals/mesh.so')); mesh.rtin.restype = ctypes.c_long
N, SPAN, S, ERR = 257, 58.0, 12., float(os.environ.get('ERR', .12))
CELL = SPAN / (N - 1)

def solid(s):
    """Points and faces of the medal `s` (relief.Relief), in mm, z up, the back at 0."""
    X0, Y1 = -SPAN / 2, 32.; gx, gy = np.meshgrid(X0 + np.arange(N) * CELL, Y1 - np.arange(N) * CELL)
    sd = (edt(s.body) - edt(~s.body)) / s.S; sd = blur(sd, .06 * s.S); g = np.where(s.body, s.h, 0)
    # what stands highest is pressed down, so it is under 6 mm on the bed and nothing thin is left to snap off; thin lines are made a nozzle's width wider
    g = np.where(g > 3.4, 3.4 + 2.2 * (1 - np.exp(-(g - 3.4) / 2.2)), g); g = np.max([np.roll(g, k, (0, 1)) for k in ((0, 0), (0, 1), (0, -1), (1, 0), (-1, 0))], 0); h = blur(np.where(s.body, g, 0), .12 * s.S) / np.maximum(blur(s.body.astype(np.float32), .12 * s.S), .02)
    def at(a, x, y, out):
        u, v = (x - s.x0) * s.S - .5, (s.y1 - y) * s.S - .5; i, j = np.floor(u).astype(int), np.floor(v).astype(int); ok = (i >= 0) & (j >= 0) & (i < s.w - 1) & (j < s.H - 1)
        i, j = np.clip(i, 0, s.w - 2), np.clip(j, 0, s.H - 2); f, g = u - i, v - j; r = a[j, i] * (1 - f) * (1 - g) + a[j, i + 1] * f * (1 - g) + a[j + 1, i] * (1 - f) * g + a[j + 1, i + 1] * f * g
        return np.where(ok, r, out)
    D = at(sd, gx, gy, -5.); px, py = gx.copy(), gy.copy(); rim = np.abs(D) < .72 * CELL
    # the grid's own points beside the outline are moved onto it, so the edge is a line and not a stair
    for _ in range(4):
        e = .06; q = at(sd, px, py, -5.); nx, ny = at(sd, px + e, py, -5.) - at(sd, px - e, py, -5.), at(sd, px, py + e, -5.) - at(sd, px, py - e, -5.); l = np.maximum(np.hypot(nx, ny), 1e-6)
        px = np.where(rim, px - q * nx / l, px); py = np.where(rim, py - q * ny / l, py)
    inside = (D > 0) & ~rim
    # where moving them would fold a triangle over, they go back part of the way
    q = np.arange(N * N).reshape(N, N); a, b, c, d = [k.ravel() for k in (q[:-1, :-1], q[:-1, 1:], q[1:, 1:], q[1:, :-1])]; al = np.r_[np.c_[a, b, c], np.c_[a, c, d], np.c_[a, b, d], np.c_[b, c, d]]
    al = al[rim.ravel()[al].any(1)]; full = CELL * CELL
    for _ in range(40):
        x, y = px.ravel()[al], py.ravel()[al]; ar = (x[:, 1] - x[:, 0]) * (y[:, 2] - y[:, 0]) - (y[:, 1] - y[:, 0]) * (x[:, 2] - x[:, 0]); bad = np.unique(al[ar > -.04 * full])
        if not len(bad): break
        k = np.zeros(N * N, bool); k[bad] = True; k = k.reshape(N, N); px = np.where(k, gx + (px - gx) * .7, px); py = np.where(k, gy + (py - gy) * .7, py)
    z = np.where(inside | rim, np.maximum(at(h, px, py, 0.), 1.2), 0).astype(np.float32); near = np.abs(D) < 1.5 * CELL
    def faces(z, err):
        o = np.empty(N * N * 6, np.int32); n = mesh.rtin(P(np.ascontiguousarray(z, np.float32)), P(np.ascontiguousarray(near.astype(np.uint8))), N, ctypes.c_float(err), P(o)); f = o[:n * 3].reshape(-1, 3).copy()
        ok = (inside | rim).ravel()[f].all(1); f = f[ok]; r = rim.ravel()[f].all(1); c = at(sd, px.ravel()[f].mean(1), py.ravel()[f].mean(1), -5.); f = f[~r | (c > 0)]
        a, b, c = [np.c_[px.ravel()[f[:, k]], py.ravel()[f[:, k]]] for k in range(3)]; ar = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
        return f, ar
    top, ar = faces(z, ERR); s_ = np.sign(np.median(ar)); bot, br = faces(np.zeros_like(z), 1.)
    if s_ < 0: top = top[:, ::-1]; ar = -ar; bot = bot[:, ::-1]; br = -br
    if ar.min() <= 0 or br.min() <= 0: raise SystemExit(f'folded: {(ar <= 0).sum()} {(br <= 0).sum()}')
    M = N * N; V = np.r_[np.c_[px.ravel(), py.ravel(), z.ravel()], np.c_[px.ravel(), py.ravel(), np.zeros(M)]]
    e = np.r_[top[:, [0, 1]], top[:, [1, 2]], top[:, [2, 0]]]; k = e[:, 0].astype(np.int64) * M + e[:, 1]; back = e[:, 1].astype(np.int64) * M + e[:, 0]; edge = e[~np.isin(k, back)]
    wall = np.r_[np.c_[edge[:, 1], edge[:, 0], edge[:, 0] + M], np.c_[edge[:, 1], edge[:, 0] + M, edge[:, 1] + M]]
    F = np.r_[top, bot[:, ::-1] + M, wall]; return V.astype(np.float32), F, len(top)

def write(path, V, F):
    T = V[F]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    r = np.zeros(len(F), np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])); r['n'] = n; r['v'] = T
    with open(path, 'wb') as f: f.write(b'game1 medal, millimetres, flat back down'.ljust(80)); f.write(struct.pack('<I', len(F))); f.write(r.tobytes())

if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); pick = sys.argv[2:]
    for m in json.load(open(os.path.join(HERE, '..', '..', 'data', 'medals.json')))['medals']:
        if pick and m['id'] not in pick: continue
        for lv in (['bronze', 'silver', 'gold'] if 'levels' in m else [m['one']]):
            f = f"{out}/{m['id']}-{lv}.stl"; V, F, n = solid(sheet.A[m['id']](S, lv)); write(f, V, F); print(f, len(F), n, os.path.getsize(f), flush=True)
