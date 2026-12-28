"""Grow a plant: a skeleton that reaches for its own leaves, wood round it, leaf cards on it.

Pure numpy, no Blender. Everything is at UNIT HEIGHT (the plant is 1 tall, y up, foot at 0,0,0),
because the game scales one model to every species' own height. A plant is told by a recipe:

  lumps(rand)   where its leaves gather: a list of (centre, radii) ellipsoids. This IS the crown's shape.
  trunk(rand)   the line of the trunk (or trunks), as a list of polylines, up to where it divides.

Points are scattered in the lumps and the wood grows toward them a step at a time (space colonisation),
so every bough is there because leaves are there, forks where a tree forks, and thins the way wood
thins (a branch's area is the sum of what it carries). Nothing is placed by hand.
"""
import numpy as np

UP = np.array([0., 1., 0.])
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def points_in(rand, lumps, n, shell=.55):
    """n points in the lumps, kept off their middles (leaves are on the outside of a billow)."""
    vol = np.array([np.prod(r) for _, r in lumps]) ** .8
    pick = rand.choice(len(lumps), n, p=vol / vol.sum())
    d = unit(rand.normal(size=(n, 3))) * (shell + (1 - shell) * rand.random((n, 1)) ** .6)
    C, R = np.array([c for c, _ in lumps]), np.array([r for _, r in lumps])
    p = C[pick] + d * R[pick]
    keep = p[:, 1] > .015
    return p[keep], pick[keep]


def skeleton(rand, trunks, goals, step=.028, kill=.05, wander=.25, droop=0., reach=9., hold=None):
    """Nodes and their parents, grown from the trunks to the goals. `hold`: a shoot never turns off its bough by more than this (a cosine), so a thick bough makes no hairpin."""
    pos, par = [], []
    for line in trunks:
        line = np.asarray(line, float)
        seg = np.linalg.norm(np.diff(line, axis=0), axis=1)
        s = np.r_[0, np.cumsum(seg)]
        t = np.arange(0, s[-1] + step * .5, step)
        prev = -1
        if pos:                                  # a limb is joined to the stem it starts on
            d = np.linalg.norm(np.array(pos) - line[0], axis=1)
            if d.min() < step * 1.2 and line[0][1] > .05: prev = int(d.argmin()); t = t[1:]
        for q in np.c_[[np.interp(t, s, line[:, k]) for k in range(3)]].T:
            pos.append(q); par.append(prev); prev = len(pos) - 1
    pos = [np.array(p) for p in pos]
    G = goals.copy()
    P = np.array(pos)
    d = np.linalg.norm(G[:, None] - P[None], axis=2)
    near, dist = d.argmin(1), d.min(1)
    grown = {}
    for _ in range(400):
        live = dist < reach
        if not live.any(): break
        new = []
        for i in np.unique(near[live]):
            v = unit(G[live & (near == i)] - pos[i]).sum(0)
            v = unit(unit(v) + rand.normal(size=3) * wander * .5 + np.array([0, -droop, 0]))
            if hold is not None and par[i] >= 0: h = unit(pos[i] - pos[par[i]]).ravel(); v = unit(v.ravel() + h * max(0, hold - float(v.ravel() @ h)) * 1.4).ravel()
            q = pos[i] + v * step
            key = (i, tuple(np.round(v, 1)))
            if grown.get(i, 0) >= 3 or q[1] < .01: near_i = live & (near == i); dist[near_i] = 1e9 if grown.get(i, 0) >= 3 else dist[near_i]; continue
            grown[i] = grown.get(i, 0) + 1
            new.append((q, i))
        if not new: break
        base = len(pos)
        for q, i in new: pos.append(q); par.append(i)
        Q = np.array([q for q, _ in new])
        dn = np.linalg.norm(G[:, None] - Q[None], axis=2)
        b, bd = dn.argmin(1), dn.min(1)
        better = bd < dist
        near[better], dist[better] = base + b[better], bd[better]
        keep = dist > kill
        G, near, dist = G[keep], near[keep], dist[keep]
        if not len(G): break
    return np.array(pos), np.array(par)


def radii(pos, par, trunk_r, tip=.0022, power=2.3):
    """How thick each node is: what it carries, added up, and the whole scaled to the trunk."""
    n = len(pos); a = np.zeros(n); kids = np.zeros(n, int)
    for i in range(n):
        if par[i] >= 0: kids[par[i]] += 1
    for i in range(n - 1, -1, -1):
        if kids[i] == 0: a[i] += tip ** power
        if par[i] >= 0: a[par[i]] += a[i]
    r = a ** (1 / power)
    big = r.max()
    return tip + (r - tip) * (trunk_r - tip) / max(big - tip, 1e-9), kids


def stub(pos, par, r, lines, thick):
    """Dead stubs carry nothing, so they are told how thick they are."""
    r = r.copy()
    for l in lines:
        d = np.linalg.norm(pos[:, None] - np.asarray(l)[None, 1:], axis=2).min(1); r[d < .02] = np.maximum(r[d < .02], thick)
    return r


def told(pos, r, lines, thick):
    """Wood that is as thick as its shape says, whatever it carries: a cane, an aerial root. `thick` is {which line: (at its foot, at its end)}."""
    r = r.copy()
    for i, (a, b) in thick.items():
        l = np.asarray(lines[i], float); d = np.linalg.norm(pos[:, None] - l[None], axis=2); at = d.argmin(1); on = d.min(1) < np.linalg.norm(np.diff(l, axis=0), axis=1).max() * .55; r[on] = np.maximum(r[on], a + (b - a) * at[on] / (len(l) - 1))
    return r


def settle(pos, par, r, turns=2):
    """Take the zigzag of growing a step at a time out of the wood."""
    n = len(pos); kid = np.full(n, -1); pos = pos.copy()
    for i in range(n):
        p = par[i]
        if p >= 0 and (kid[p] < 0 or r[i] > r[kid[p]]): kid[p] = i
    ok = np.where((par >= 0) & (kid >= 0))[0]
    for _ in range(turns): pos[ok] = pos[ok] * .5 + (pos[par[ok]] + pos[kid[ok]]) * .25
    return pos


def chains(pos, par, r):
    """The skeleton as lines: each follows its thickest child to a tip, so a fork is one line leaving another."""
    n = len(pos); kids = [[] for _ in range(n)]
    for i, p in enumerate(par):
        if p >= 0: kids[p].append(i)
    out, stack = [], [(i, -1) for i in range(n) if par[i] < 0]
    while stack:
        i, frm = stack.pop()
        line = ([frm] if frm >= 0 else []) + [i]
        while kids[i]:
            ks = sorted(kids[i], key=lambda k: -r[k])
            stack += [(k, i) for k in ks[1:]]
            i = ks[0]; line.append(i)
        out.append(line)
    return out


def thin_line(P, tol):
    """Drop the points of a line that hardly bend it."""
    if len(P) < 3: return list(range(len(P)))
    a, b = P[0], P[-1]; ab = b - a; L = np.linalg.norm(ab)
    d = np.linalg.norm((P - a) - ((P - a) @ ab)[:, None] * ab / L ** 2, axis=1) if L > 1e-9 else np.linalg.norm(P - a, axis=1)
    k = int(d.argmax())
    if d[k] < tol: return [0, len(P) - 1]
    return thin_line(P[:k + 1], tol)[:-1] + [k + q for q in thin_line(P[k:], tol)]


class Mesh:
    def __init__(s): s.p, s.n, s.uv, s.c, s.f, s.k = [], [], [], [], [], 0
    def add(s, p, n, uv, c, f):
        s.p.append(np.asarray(p, 'f4')); s.n.append(np.asarray(n, 'f4')); s.uv.append(np.asarray(uv, 'f4')); s.c.append(np.asarray(c, 'f4'))
        s.f.append(np.asarray(f, 'i4') + s.k); s.k += len(p)
    def arrays(s): return tuple(np.concatenate(x) for x in (s.p, s.n, s.uv, s.c, s.f))
    @property
    def tris(s): return sum(len(f) for f in s.f)


def wood(pos, par, r, min_r, sides, tol=.004, flare=0., bark_v=1., tint=None, end_at=None, roots=5, phase=0., dome=None, foot=.12):
    """Round wood along the skeleton: smooth normals, bark laid along it, a flare at the foot, up to `foot` high; a flare over 1 stands out in planks, a buttress to each root."""
    planks = flare > 1
    m = Mesh()
    for line in chains(pos, par, r):
        first = line[0]
        idx = [i for i in line if r[i] >= min_r]
        if len(idx) < 2 or idx[0] != first: continue
        P, R = pos[idx], r[idx].copy()
        if par[first] >= 0 or len(line) > 1 and par[line[1]] == first and first != line[1] and par[first] != -1: R[0] = min(R[0], R[1] * 1.15)  # a branch starts at its own thickness, inside its parent
        end = np.r_[np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1)[::-1])[::-1], 0]; R *= np.sqrt(np.clip(end / (1.9 * R[-1]), .02, 1)) if dome and R[0] > dome else np.clip(end / (9 * R[-1]), .12, 1)  # a bottle closes in a dome; for the rest, it runs out to a point where the thinner wood it carries is not drawn, never to a sawn end
        keep = thin_line(np.c_[P, R * (2 + (flare * np.clip(1 - P[:, 1] / foot, 0, 1) ** 2.2 if planks and par[first] < 0 else 0))], tol)
        P, R = P[keep], R[keep]
        n_side = sides(R.max())
        T = unit(np.gradient(P, axis=0)) if len(P) > 2 else unit(np.repeat((P[-1:] - P[:1]), len(P), 0))
        ref = np.array([1., 0, 0]) if abs(T[0][0]) < .9 else np.array([0, 0, 1.])
        u = unit(ref - T[0] * (ref @ T[0]))
        ring, nor, uv, col = [], [], [], []
        s, reps = 0., max(1, round(R[0] / .015)) if R[0] > .008 else 1
        if planks and par[first] < 0: n_side = max(1, round(n_side / roots)) * roots if n_side > roots else 2 * roots  # a side or more to every buttress, or some are missed
        th = np.linspace(0, 2 * np.pi, n_side + 1) - (phase / roots if planks and par[first] < 0 else 0)
        for k in range(len(P)):
            u = unit(u - T[k] * (u @ T[k])); w = np.cross(T[k], u)
            if k: s += np.linalg.norm(P[k] - P[k - 1])
            rr = np.full(n_side + 1, R[k])
            if flare and par[first] < 0 and P[k][1] < foot:
                g = (1 - P[k][1] / foot) ** 2.2; lobe = .55 + .45 * np.cos(roots * th + phase)
                if planks: lobe = (.5 + .5 * np.cos(roots * th + phase)) ** 4.5 * (1 + .16 * np.cos(2 * th + phase * 3)) + .05
                rr = rr * (1 + flare * g * lobe)
            d = np.cos(th)[:, None] * u + np.sin(th)[:, None] * w
            face = unit(d - (np.gradient(rr, th) / rr)[:, None] * (np.cos(th)[:, None] * w - np.sin(th)[:, None] * u)) if planks and par[first] < 0 and P[k][1] < foot else d
            ring.append(P[k] + d * rr[:, None]); nor.append(face)
            uv.append(np.c_[(th - th[0]) / (2 * np.pi) * reps, np.full(n_side + 1, s * bark_v)])
            c = np.ones((n_side + 1, 3)) * (.72 + .28 * min(1, P[k][1] / .1 + .35))
            if planks and par[first] < 0 and P[k][1] < foot: c = c * (1 - .5 * min(1, g * 3) * np.clip(1 - lobe * 1.8, 0, 1))[:, None]  # shade between the planks
            if tint is not None: c = c * tint(P[k], R[k])
            col.append(c)
        f = []
        for k in range(len(P) - 1):
            for j in range(n_side):
                a = k * (n_side + 1) + j; b = a + n_side + 1
                f += [[a, b, a + 1], [a + 1, b, b + 1]]
        m.add(np.concatenate(ring), np.concatenate(nor), np.concatenate(uv), np.concatenate(col), f)
    # wind the faces outward
    p, n, uv, c, f = m.arrays()
    fn = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    bad = (fn * n[f[:, 0]]).sum(1) < 0
    f[bad] = f[bad][:, ::-1]
    out = Mesh(); out.add(p, n, uv, c, f)
    return out


def fins(m, rand, n, tall, reach, r0, near, bark_v=1., thick=.0046):
    """Buttresses that stand apart: `n` thin upright plates round the foot of a trunk `r0` thick, each running up it to about `tall`
    and out over the ground to about `reach` in a hollow curve, no two alike, some forking as they come to earth. Added to the wood `m`."""
    a0 = rand.uniform(0, 2 * np.pi); jobs = []
    for k in range(n):
        a = a0 + (k + rand.uniform(-.20, .20)) * 2 * np.pi / n; big = [1., .66, .86, .52][k % 4] * rand.uniform(.92, 1.08); jobs.append((a, r0 * .45, reach * (.45 + .55 * big), tall * big, rand.normal() * .16, 1.))
        if rand.random() < .4: _, x0, x1, h, b, _ = jobs[-1]; jobs.append((a + rand.choice([-1, 1]) * .13, x0 + (x1 - x0) * .30, x1 * rand.uniform(.80, .95), h * .36, b + rand.choice([-1, 1]) * .38, .8))
    for a, x0, x1, h, bend, w in jobs:
        S = np.linspace(0, 1, 7 if near else 5) ** 1.25; X = x0 + (x1 - x0) * S; A = a + bend * S ** 2; H = h * (1 - S) ** 2.5 + .014 * (1 - S ** 3) - .012 * S ** 3
        C = np.c_[np.cos(A) * X, 0 * X, np.sin(A) * X]; D = unit(np.gradient(C, axis=0)); L = np.c_[-D[:, 2], 0 * X, D[:, 0]]; G = np.gradient(H, X); R = unit(np.c_[-D[:, 0] * G, np.ones(len(X)), -D[:, 2] * G])
        W = thick * w * (1 + 1.6 * (1 - S) ** 5) * (1 - .55 * S ** 3); rows = ((-1.8, 0.), (-.85, .90), (0, 1.), (.85, .90), (1.8, 0.)); q = len(rows); P, N, U, K = [], [], [], []
        for i in range(len(X)):
            for e, y in rows:
                yy = -.03 if y == 0 else max(H[i] * y, -.02); P.append(C[i] + L[i] * W[i] * e * (1 if y == 0 else .30 + .70 * min(1, S[i] * 2.2)) + [0, yy, 0]); N.append(unit(L[i] * np.sign(e) * (1 if abs(e) > .9 else .8) + R[i] * (1. if e == 0 else .45 if y > .8 else .12))); U.append([X[i] / (2 * np.pi * r0) * 1.6 + .2 * a, yy * bark_v])
                deep = (1 - S[i]) ** .8 * max(0, 1 - max(yy, 0) / tall) ** 1.5; K.append(np.ones(3) * (1.30 - .20 * S[i] if y == 1 else (1.02 - .34 * deep if y else .90 - .62 * deep) * (1 if near else .80)))  # pale along the ridge, deep shade where two plates meet
        f = [t for i in range(len(X) - 1) for j in range(q - 1) for t in ([i * q + j, i * q + j + 1, (i + 1) * q + j], [i * q + j + 1, (i + 1) * q + j + 1, (i + 1) * q + j])]; P, N, f = np.array(P), np.array(N), np.array(f)
        out = (np.cross(P[f[:, 1]] - P[f[:, 0]], P[f[:, 2]] - P[f[:, 0]]) * N[f].sum(1)).sum(1) < 0; f[out] = f[out][:, ::-1]; m.add(P, N, U, K, f)


def tips(pos, par, r, kids, max_r):
    """Where leaves can sit: every thin node, and the way its twig points."""
    i = np.where((r <= max_r) & (par >= 0))[0]
    return i, unit(pos[i] - pos[par[i]])


def cards(rand, at, along, face, size, cells, crown, lumps, own, bend=.18, base=.05, dark=.52, aspect=1., normal_lump=.72, m=None, grid=2, tint=None, spin=1.):
    """
    Leaf cards: a picture of a spray, held at its stalk, pointing `along`, its flat toward `face`.
    Each is lit as part of its billow and not as a flat square: its normals point out from the billow's
    middle and the crown's, and it is darker the deeper in and the lower down it sits.
    """
    m = m or Mesh()
    C, Rr = np.array([c for c, _ in lumps]), np.array([q for _, q in lumps])
    cc, cr = crown
    for k in range(len(at)):
        v = unit(along[k]); s = size[k]
        nn = face[k] - v * (face[k] @ v)
        nn = unit(nn + rand.normal(size=3) * .35 * spin); nn = unit(nn - v * (nn @ v)); side = np.cross(v, nn)
        cell = cells[rand.integers(len(cells))]; flip = rand.random() < .5
        rows = np.linspace(0, 1, grid + 1); P, UV = [], []
        for t in rows:
            for e in (-.5, .5):
                P.append(at[k] + v * s * (t - base) + side * s * aspect * e + nn * s * bend * (t * (1 - t) * 2 - t * .6))
                UV.append([cell[0] + cell[2] * ((e + .5) if not flip else (.5 - e)), cell[1] + cell[3] * (1 - t)])
        P = np.array(P)
        L = own[k]
        a = unit((P - C[L]) / Rr[L]); b = unit((P - cc) / cr)
        n = unit(a * normal_lump + b * (1 - normal_lump) + UP * .22)
        deep = np.clip(np.linalg.norm((P - C[L]) / Rr[L], axis=1), 0, 1.15) / 1.15
        out = np.clip(np.linalg.norm((P - cc) / cr, axis=1), 0, 1.1) / 1.1
        light = dark + (1 - dark) * (deep ** 1.5 * .55 + out ** 2 * .45)
        light = light * (.80 + .24 * a[:, 1]) * rand.uniform(.92, 1.08)
        c = np.repeat(light[:, None], 3, 1)
        if tint is not None: c = c * tint(P)
        f = []
        for q in range(grid): i = q * 2; f += [[i, i + 1, i + 2], [i + 1, i + 3, i + 2]]
        m.add(P, n, UV, c, f)
    return m


def boughs(rand, lines, cells, wide=1., every=1, sides=True):
    """
    A tiered conifer's leaf: each bough is one picture seen from the side (cells 0 and 1), one from above
    (cells 2 and 3), and one hung across it, so the tiers show from every way round. The first line is the
    trunk: its top is a leader of three crossed sprays.
    """
    m = Mesh(); f = [[0, 1, 2], [1, 3, 2]]; R = max(np.hypot(*(l[-1] - l[0])[[0, 2]]) for l in lines[1:])
    def quad(o, ex, ey, cell, root, tip, flip=False):
        P = np.array([o, o + ex, o + ey, o + ex + ey]); x = (1, 0, 1, 0) if flip else (0, 1, 0, 1); U = [[cell[0] + cell[2] * x[k], cell[1] + cell[3] * (1 - (k > 1))] for k in range(4)]
        d = P * np.array([1, 0, 1]); far = np.hypot(P[:, 0], P[:, 2]) / R; n = unit(d / max(.02, np.abs(d).max()) + UP * .55); g = np.array([root, tip, root, tip]) if not flip else np.array([tip, root, tip, root]); low = np.array([.72, .72, 1.06, 1.06])
        c = np.clip(g * low * (.84 + .2 * P[:, 1]) * rand.uniform(.92, 1.08), .2, 1.3); m.add(P, n, U, np.repeat(c[:, None], 3, 1), f)
    for k, l in enumerate(lines[1:]):
        if k % every and l[0][1] < .60: continue  # thinned from further off, but never at the top, where a gap is sky
        a, b = l[0], l[-1]; v = b - a; L = np.linalg.norm(v); e = v / L; flat = unit(e * [1, 0, 1]); side = np.cross(UP, flat); up = unit(np.cross(e, -side)); up = up * np.sign(up[1]); w = L * 1.12; h = min(w * .80 * (.8 + .2 * wide), max(.03, (min(a[1], b[1]) - .004) / .74)); s = side * rand.uniform(-.10, .10)
        quad(a - up * h * .78, unit(e + s) * w, up * h, cells[int(rand.integers(2))], .50, 1.08)                               # from the side
        q = w * wide * .78; o = a + v * .16 - up * L * .06; quad(o - side * q / 2, side * q, unit(e + s) * w * .92, cells[2 + int(rand.integers(2))], .92, .92)  # from above
        if sides: q = w * wide * .92; o = a + v * rand.uniform(.60, .78); t = rand.random() < .5; t2 = min(q * .52, o[1] - .004); quad(o - side * q * .5 - UP * t2, side * q, UP * (q * .20 + t2) + flat * q * .10, cells[2 + int(rand.integers(2))], .80, .80, t)   # hung across it
    top = lines[0][-1]; H = R * .52
    for k in range(3): a = k * np.pi / 3; d = np.array([np.cos(a), 0, np.sin(a)]); quad(top - UP * H * .86 - d * H * .34, d * H * .68, UP * H, cells[2 + k % 2], 1., 1.)
    return m


def some_cards(m, share, crown):
    """A share of a mesh's cards over again, the highest and furthest out, for the blossom to be drawn on."""
    p, n, uv, c, f = m.arrays(); k = 4; q = p.reshape(-1, k, 3); o = (q.mean(1) - crown[0]) / crown[1]; w = np.linalg.norm(o, axis=1) + .45 * o[:, 1]; m_ = int(len(q) * share); i = np.argsort(-w)[:int(m_ * 1.7)]; i = np.sort(i[(np.arange(len(i)) * 7919) % len(i) < m_]); j = (i[:, None] * k + np.arange(k)).ravel()
    out = Mesh(); out.add(p[j], n[j], uv[j], np.clip(c[j] * .55 + .45, 0, 1.1), (np.array([[0, 1, 2], [1, 3, 2]])[None] + np.arange(len(i))[:, None, None] * k).reshape(-1, 3)); return out


def spread_pick(rand, P, n):
    """n of the points, spaced as evenly as they allow."""
    if len(P) <= n: return np.arange(len(P))
    out = [int(rand.integers(len(P)))]; d = np.linalg.norm(P - P[out[0]], axis=1)
    for _ in range(n - 1):
        i = int((d * rand.uniform(.75, 1, len(P))).argmax()); out.append(i); d = np.minimum(d, np.linalg.norm(P - P[i], axis=1))
    return np.array(out)
