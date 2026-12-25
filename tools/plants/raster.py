"""A small painter of triangles, for two jobs: the flat picture a far-off plant is, and a quick look at a plant while it is made."""
import numpy as np


def raster(parts, yaw, px, box, light=None):
    """
    parts: [(id, (p, n, uv, c, f), texture as float array h,w,4[, how much nearer than it is])]. box: (half width, y0, y1) in view.
    Returns grey-or-colour, alpha, part id, depth - orthographic, looking level along -z after turning by yaw.
    """
    hw, y0, y1 = box; H = px; W = int(round(px * 2 * hw / (y1 - y0)))
    col = np.zeros((H, W, 3)); dep = np.full((H, W), -1e9); who = np.full((H, W), -1); nor = np.zeros((H, W, 3))
    ca, sa = np.cos(yaw), np.sin(yaw); M = np.array([[ca, 0, -sa], [0, 1, 0], [sa, 0, ca]])
    for pid, (p, n, uv, c, f), tex, *near in parts:
        q = p @ M.T; nn = n @ M.T; X = (q[:, 0] + hw) / (2 * hw) * W; Y = (y1 - q[:, 1]) / (y1 - y0) * H; Z = q[:, 2] + (near[0] if near else 0); th, tw = tex.shape[:2]
        for t in f:
            x, y = X[t], Y[t]; a0, a1 = max(0, int(x.min())), min(W, int(x.max()) + 2); b0, b1 = max(0, int(y.min())), min(H, int(y.max()) + 2)
            if a0 >= a1 or b0 >= b1: continue
            D = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
            if abs(D) < 1e-9: continue
            gy, gx = np.mgrid[b0:b1, a0:a1] + .5
            u = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / D; v = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / D; w = 1 - u - v
            ok = (u >= 0) & (v >= 0) & (w >= 0)
            if not ok.any(): continue
            B = np.stack([u, v, w], -1); z = B @ Z[t]; ok &= z > dep[b0:b1, a0:a1]
            st = B @ uv[t]; tx = tex[(st[..., 1] * th).astype(int) % th, (st[..., 0] * tw).astype(int) % tw]; ok &= tx[..., 3] > .42
            if not ok.any(): continue
            k = tx[..., :3] * (B @ c[t]); sl = (slice(b0, b1), slice(a0, a1))
            col[sl][ok] = k[ok]; dep[sl][ok] = z[ok]; who[sl][ok] = pid; nor[sl][ok] = (B @ nn[t])[ok]
    return col, who, dep, nor


def shrink(col, mask, k):
    """Average k by k, colour weighted by what is there."""
    H, W = mask.shape[0] // k * k, mask.shape[1] // k * k; m = mask[:H, :W].astype(float); c = col[:H, :W] * m[..., None]
    f = lambda a: a.reshape(H // k, k, W // k, k, *a.shape[2:]).mean((1, 3)); a = f(m); return f(c) / np.maximum(a, 1e-6)[..., None], a
