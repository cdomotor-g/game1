"""Dress the barrow troll's body: stones, cracks, moss, roots, sapling, dagger and ring. Step 2 of 4.

    python dress_barrow_troll.py grow  <body.npz> <rock.npz>          stones, wrinkles, moss pads and fine roots pushed out of the skin
    (thin_barrow_troll_body.py rock.npz rockmid.npz low.npz 5900)     thinned with the bumps on, so they show in the outline
    python dress_barrow_troll.py paint <body.npz> <low.npz> <dressed.npz> [size]    unwraps, adds the parts and paints the atlas

Everything is worked out from where a point is on the body (docs/art/sheets/monster-barrow-troll.png and .md say what
goes where), so nothing slides, nothing repeats and no picture is stretched over him. Coordinates: x his left, f forward, z up."""
import sys, os, numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates, gaussian_filter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_barrow_troll_body import LO, H, AX
A = np.array
ss = lambda lo, hi, x: (lambda t: t*t*(3-2*t))(np.clip((x-lo)/(hi-lo), 0, 1))
unit = lambda v: v/(np.linalg.norm(v, axis=-1, keepdims=True)+1e-12)
mix = lambda a, b, t: a + (b-a)*(t[:, None] if np.ndim(t) else t)
rgb = lambda h: (A([int(h[i:i+2], 16) for i in (0,2,4)])/255.)          # as painted (sRGB)

# ---------------------------------------------------------------- noise
_L = [np.random.default_rng(s).random((48,48,48)).astype(np.float32) for s in range(8)]
def noise(P, size, seed=0, stretch=(1,1,1)):                              # smooth, 0..1, `size` metres a lump
    q = (P/(size*A(stretch)) + 7.31*seed).T; return map_coordinates(_L[seed % 8], q, order=1, mode="grid-wrap")*1.0
def fbm(P, size, seed=0, stretch=(1,1,1), n=3):
    return sum(noise(P, size/2**i, seed+i, stretch)/2**i for i in range(n))/sum(1/2**i for i in range(n))
def warp(P, size, amt, seed): return P + amt*(np.stack([noise(P, size, seed+i) for i in range(3)], 1)-.5)*2

class Body:
    def __init__(s, path):
        s.B = np.load(path[:-4]+"_f.npy").astype(np.float32); z = np.load(path); s.V = z["V"].astype(float)*A((1,-1,1)); s.F = z["F"]
        n = np.cross(s.V[s.F[:,1]]-s.V[s.F[:,0]], s.V[s.F[:,2]]-s.V[s.F[:,0]]); vn = np.zeros_like(s.V)
        for i in range(3): np.add.at(vn, s.F[:,i], n)
        s.N = unit(vn); s.tree = cKDTree(s.V); s.nails = np.load(path[:-4]+"_nails.npy")
        if (s.N*s.grad(s.V)).sum() < 0: s.N = -s.N
        cen = A([.8,.05,.7]); s.hd = np.load(path[:-4]+"_hd.npy").astype(np.float32); s.a = np.load(path[:-4]+"_a.npy").astype(np.float32); s.t = np.load(path[:-4]+"_t.npy").astype(np.float32); s.l = np.load(path[:-4]+"_l.npy").astype(np.float32)
    def d(s, P): return map_coordinates(s.B, ((np.c_[abs(P[:,0]), P[:,1:]]-LO)/H).T, order=1, mode="nearest")
    def part(s, f, P): return map_coordinates(f, ((np.c_[abs(P[:,0]), P[:,1:]]-LO)/(2*H)).T, order=1, mode="nearest")
    def grad(s, P, e=.008): return unit(np.stack([s.d(P+e*k)-s.d(P-e*k) for k in np.eye(3)], 1))
    def drop(s, P, n=8):                                                 # onto the skin
        P = np.atleast_2d(P).astype(float).copy()
        for _ in range(n): P -= s.d(P)[:,None]*s.grad(P)*.9
        return P

# ---------------------------------------------------------------- roots, grown over the skin
MAIN = [  # control points (x, f, z) near the skin, radius at start and end. Read off the sheet
 ("front", [(-.40,-.10,2.24),(-.33,.06,2.10),(-.27,.20,1.96),(-.15,.30,1.82),(-.03,.34,1.68),(.08,.40,1.54),(.18,.44,1.42)], .026, .010),
 ("front2",[(-.36,.02,2.16),(-.20,.22,2.00),(-.02,.30,1.90),(.10,.32,1.76),(.21,.36,1.60),(.33,.36,1.42)], .018, .008),
 ("neck",  [(.17,.14,2.20),(.18,.20,2.06),(.11,.28,1.94),(.02,.32,1.80),(-.06,.36,1.62),(-.12,.42,1.44)], .013, .006),
 ("neckr", [(-.18,.12,2.22),(-.19,.20,2.08),(-.24,.24,1.92),(-.20,.30,1.72)], .012, .005),
 ("back",  [(-.40,-.12,2.26),(-.38,-.34,2.14),(-.28,-.50,1.98),(-.15,-.52,1.80),(-.02,-.50,1.62),(.11,-.46,1.47),(.24,-.42,1.33)], .027, .010),
 ("back2", [(-.24,-.52,1.94),(-.16,-.50,1.70),(-.10,-.46,1.50),(-.03,-.44,1.34)], .015, .006),
 ("fan",   [(-.32,.12,2.06),(-.17,.31,1.76),(-.03,.41,1.52),(.04,.46,1.32)], .013, .005),
 ("cross", [(.31,.06,2.14),(.25,.25,1.94),(.12,.33,1.74),(.02,.37,1.58)], .012, .005),
 ("back3", [(-.20,-.52,1.87),(-.31,-.44,1.64),(-.30,-.42,1.42)], .012, .005),
 ("back4", [(-.09,-.52,1.72),(.09,-.50,1.62),(.27,-.42,1.52)], .012, .005),
]
def spline(P, n):
    P = A(P, float); Q = np.vstack([2*P[0]-P[1], P, 2*P[-1]-P[-2]]); o = []
    for i in range(len(P)-1):
        t = np.linspace(0, 1, n, endpoint=False)[:,None]; a,b,c,d = Q[i:i+4]
        o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.vstack(o+[P[-1:]])
def roots(B):
    """[(points, radii, depth)], every point on the skin; depth 0 is a main root."""
    R = np.random.default_rng(11); out = []; todo = []
    def smooth(p):
        for _ in range(3): p[1:-1] = p[1:-1]*.5 + (p[2:]+p[:-2])*.25
        return B.drop(p)
    for nme, cp, r0, r1 in MAIN:
        p = B.drop(spline(cp, 16)); wob = (np.stack([noise(p, .09, 3+i) for i in range(3)], 1)-.5)*.05; p = smooth(p+wob)
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; n = max(6, int(L[-1]/.02)); p = np.stack([np.interp(np.linspace(0,L[-1],n), L, p[:,i]) for i in range(3)], 1)
        r = np.linspace(r0, r1, n)*.84*np.clip(.35+np.arange(n)*.16, 0, 1); out.append((p, r, 0)); todo.append((p, r, 0))
    side = 1
    while todo:
        p, r, dep = todo.pop(0)
        if dep > 2: continue
        step = [4, 5, 6][dep]
        for i in range(int(R.integers(3, 8)) if dep == 0 else 3, len(p)-1, step):
            i = min(len(p)-2, i + int(R.integers(-1, 2))); f = i/len(p)
            if r[i] < .0030: continue
            side = -side; n = B.grad(p[i:i+1])[0]; d = unit(p[i+1]-p[i]); ang = side*R.uniform(.35, .85)
            d = d*np.cos(ang) + np.cross(n, d)*np.sin(ang); q = [p[i]]; m = int(R.uniform(.45, 1.0)*[22, 13, 8][dep]*(.65+.7*f))
            for k in range(m):
                n = B.grad(q[-1][None])[0]; d = d + R.normal(0, .24, 3) + A((0,0,-.10)); d = unit(d - n*(d@n)); q.append(B.drop(q[-1][None]+d*.02, 3)[0])
            q = A(q)
            if len(q) < 4 or (q[:,2] < 1.14).any() and dep == 0 and len(q) > 14: q = q[:12]
            if len(q) < 4: continue
            rr = np.linspace(max(.0038, r[i]*[.58,.62,.65][dep]), .0026, len(q)); out.append((q, rr, dep+1)); todo.append((q, rr, dep+1))
    # hairs of root hanging from the jaw over the throat and chest
    for x in np.linspace(-.215, .215, 21):
        s = B.drop(A([[x, .30-3.4*x*x, 2.07+2.2*x*x]]))[0]; q = [s]; d = A((R.normal(0,.2), .0, -1.))
        for k in range(int(R.integers(7, 19))):
            n = B.grad(q[-1][None])[0]; d = d + R.normal(0,.22,3) + A((0,0,-.2)); d = unit(d-n*(d@n)); q.append(B.drop(q[-1][None]+d*.02, 3)[0])
        out.append((A(q), np.linspace(.0056, .0028, len(q)), 2))
    return out

# ---------------------------------------------------------------- the skin
_u = A((.70,-.10,.72)); _u /= np.linalg.norm(_u); _n = A((.22,.85,.10)); _n = _n-_u*(_n@_u); _n /= np.linalg.norm(_n)
EAR, EARX = A((.244,.060,2.352)), np.stack([np.cross(_u,_n), _u, _n])   # his ear: across, along, out (as sculpted)
def on_ear(q): e = (q-EAR)@EARX.T; return ss(1.12, .92, np.sqrt((e[:,0]/.078)**2+((e[:,1]-.012)/.128)**2+(e[:,2]/.058)**2))*ss(.185,.21,q[:,0])
FRONT_EYE = A((.086,.268,2.371))
class Skin:
    def __init__(s, B):
        s.B = B; R = np.random.default_rng(5); V, N = B.V, B.N
        s.roots = roots(B); P, r, dp = [], [], []
        for p, rr, dep in s.roots:
            if len(p) < 2: continue
            t = np.linspace(0, len(p)-1, (len(p)-1)*5+1); P.append(np.stack([np.interp(t, np.arange(len(p)), p[:,i]) for i in range(3)], 1)); r.append(np.interp(t, np.arange(len(p)), rr)); dp.append(np.full(len(t), dep))
        s.rp, s.rr = np.vstack(P), np.hstack(r); s.rd = np.hstack(dp); s.rt = cKDTree(s.rp)
        # stones: kept off the face's features, palms, fingers, toes and soles
        ok = (V[:,2] > .20) & ~s.face(V, 1.0) & ~((abs(V[:,0]) > .5) & (V[:,2] < .86)) & (N[:,2] > -.75)
        idx = np.flatnonzero(ok); R.shuffle(idx); cen, rad = [], []
        big = [(.340,.20,.62,.050),(.345,.17,.50,.036),(.71,-.48,1.49,.060),(.80,-.40,1.60,.036),(.70,-.42,1.62,.028),(.66,-.05,2.0,.045),(.13,-.45,1.10,.040),(.30,-.44,1.02,.034)]
        for sx in (1,-1):
            for x,f,z,q in big: p = B.drop(A([[sx*(x+R.normal(0,.012)), f, z+R.normal(0,.02)]]))[0]; cen.append(p); rad.append(q*R.uniform(.85,1.1))
        gx = {}; 
        for i in idx[:60000]:
            p = V[i]; limb = abs(p[0]) > .5 or p[2] < 1.0; hd = p[2] > 2.3 and p[1] > -.2
            q = min(.040, .0092*(R.random()**-.55)) if not hd else min(.017, .006*(R.random()**-.5))
            if len(cen) > 760: break
            if R.random() > (.8 if limb else .75 if hd else .8 if p[1] < 0 else .55): continue
            c = A(cen); 
            if (np.linalg.norm(c-p, axis=1) < A(rad)*1.25 + q*1.25 + .006).any(): continue
            if s.rt.query(p)[0] < q+.008: continue
            cen.append(p); rad.append(q)
        s.nc, s.nr = A(cen), A(rad); s.nt = cKDTree(s.nc); print("stones", len(cen), "roots", len(s.roots), "root metres", round(sum(np.linalg.norm(np.diff(p,axis=0),axis=1).sum() for p,_,_ in s.roots),1))
        s.cells = [s.sites(.034, 0, R)]
    def sites(s, v, k, R):
        q = np.floor((s.B.V*A((1,1,1.25)) + R.random(3)*v)/v).astype(np.int64); key = (q[:,0]*7919 + q[:,1])*104729 + q[:,2]; o = R.permutation(len(key)); _, i = np.unique(key[o], return_index=True)
        P = s.B.V[o[i]]*A((1,1,1.25)); return cKDTree(P), R.random(len(P))
    @staticmethod
    def face(P, k=1.0):                                                  # brow to chin
        return (P[:,2] > 2.05) & (P[:,2] < 2.47) & (P[:,1] > .17) & (abs(P[:,0]) < .20*k)
    def moss(s, P, N, lo=.46, hi=.62):                                                   # 0 bare .. 1 thick
        x, f, z = abs(P[:,0]), P[:,1], P[:,2]; n1 = fbm(P, .16, 1); n2 = fbm(P, .045, 4)
        back = 1.10*ss(.15, -.45, N[:,1]) * ss(1.42, 1.78, z)
        top = ss(.05, .55, N[:,2]) * ss(1.85, 2.0, z) * ss(.24, .10, f)
        arm = ss(.48, .62, x) * ss(.95, 1.35, z) * ss(-.25, .45, N[:,0]*np.sign(P[:,0]) - .35*N[:,1]) * .72
        head = ss(2.38, 2.50, z) * ss(.27, .10, f) * .95
        leg = ss(.85,.35,z)*ss(.0,.8,N[:,0]*np.sign(P[:,0]))*ss(.2,.4,z)*.42 + ss(1.0,.7,z)*ss(-.1,.6,N[:,1]*.5+N[:,0]*np.sign(P[:,0]))*.40*(x<.55)
        m = np.maximum.reduce([back, top, arm, head, leg])
        v = m*1.15 + (n1-.5)*1.20 + (n2-.5)*(.95 if hi < .9 else .55) + ((noise(P,.020,6)-.5)*.35 if hi < .9 else 0)
        v -= .42*ss(.50,.66,fbm(P,.030,3,(1,1,1.7),2)) + 1.5*on_ear(np.c_[x,f,z])   # skin shows through in flecks; none on the ears
        out = ss(lo, hi, v)
        out *= 1 - s.face(P, 1.05)*ss(2.47, 2.42, z); return out
    def shape(s, P, N):
        """Only what shows in the outline: folds, the bigger stones, the pads of moss and the thicker roots. The face stays as it was sculpted."""
        x, f, z = abs(P[:,0]), P[:,1], P[:,2]; keep = (1 - ss(2.0,2.06,z)*ss(2.60,2.50,z)*ss(.06,.14,f)*ss(.29,.22,x)) * (1 - ss(.45,.52,x)*ss(1.06,.96,z)) * ss(.13,.22,z) * (1 - ss(.16,.19,x)*ss(.38,.34,x)*ss(2.16,2.24,z)*ss(.18,.12,abs(f)))
        h = .012*(fbm(P, .12, 6)-.5) - .006*(1-abs(2*fbm(P, .13, 2, (1,1,.62))-1))**5
        g = s.nr > .019; d, i = cKDTree(s.nc[g]).query(P, k=1, workers=-1); r_ = s.nr[g][i]; stone = r_*.45*np.sqrt(np.clip(1-(d/r_)**2, 0, 1))
        m = s.moss(P, N, .30, .95); pad = fbm(P, .065, 7, (1,1,1.4), 2); g = s.rr > .0075; d, i = cKDTree(s.rp[g]).query(P, workers=-1); rr = s.rr[g][i]; root = rr*.6*np.sqrt(np.clip(1-(d/rr)**2, 0, 1))
        return (h + m*(.004+.030*pad))*keep + stone*(keep > .9) + root
    def height(s, P, N, fine=True, full=False):
        """How far the skin stands out here, metres; with full, everything the paint needs too."""
        x, f, z = abs(P[:,0]), P[:,1], P[:,2]; fc = s.face(P, 1.05); hd = (z > 2.0) & (f > .12) & (x < .22); hand = (x > .5) & (z < .98); toe = z < .13
        big = np.where(fc | hand | toe, .45, 1.0)
        h = -.0065*big*(1-abs(2*fbm(P, .13, 2, (1,1,.62))-1))**5 - .004*big*(1-abs(2*fbm(P, .07, 5, (1,1,.55))-1))**6           # folds
        h += .010*big*(fbm(P, .10, 6)-.5)
        q = warp(warp(P, .09, .022, 5), .035, .010, 1)*A((1,1,1.25)); d, i = s.cells[0][0].query(q, k=2, workers=-1); e1 = d[:,1]-d[:,0]; cid = s.cells[0][1][i[:,0]]
        crack = ss(.0060, .0005, e1)*(.15+.75*ss(.40,.62,fbm(P,.075,1,n=2)))*np.where(fc, .15, 1); h += big*(.0030*ss(0,.012,e1) + .0030*(cid-.5)*ss(.0,.008,e1)) - .0034*crack*big
        if fine:
            q = warp(P, .05, .012, 3); w1 = abs(2*noise(q, .034, 3, (1.25,1.25,.62))-1); w2 = abs(2*noise(q, .021, 6, (1.3,1.3,.7))-1); c2 = np.maximum(ss(.16, .02, w1), .75*ss(.17, .03, w2)*ss(.35,.6,noise(P,.06,4))); cid2 = noise(P, .017, 2)   # crinkles, more across him than down him
            if fc.any(): q = warp(P[fc], .05, .010, 3); c2[fc] = np.maximum(.95*ss(.13, .03, abs(2*noise(q, .021, 3, (1.7,1.7,.55))-1)), 0.80*ss(.15, .03, abs(2*noise(q, .013, 6, (1.5,1.5,.6))-1)))*ss(.20,.50,noise(P[fc],.05,4)+.15)
            h -= .0026*c2*np.where(fc, .45, np.where(hand, .75, 1))
        # lines on the brow and across the nose
        g = ss(2.445,2.46,z)*ss(2.545,2.52,z)*ss(.18,.10,x)*(f > .1); w = z + .010*np.cos(x*22) + .010*(noise(P,.05,2)-.5); line = g*ss(.0045,.0008,abs((w-2.452)/.024-np.round((w-2.452)/.024))*.024); h -= .0034*line
        g2 = hand*(z < .80)*ss(.35,.6,noise(P,.05,1)); w = z + .006*(noise(P,.03,6)-.5); l2 = g2*ss(.0032,.0006,abs(w/.017-np.round(w/.017))*.017); h -= .0016*l2; line = np.maximum(line, l2*.8)
        # stones
        d, i = s.nt.query(P, k=3, workers=-1); r = s.nr[i]; t = d/r; dome = (r*.50*np.sqrt(np.clip(1-t*t, 0, 1))); k = dome.argmax(1); a = np.arange(len(P)); stone = ss(1.02, .90, t.min(1)); ring = ss(1.55,1.12,t.min(1))*(1-stone)
        m = s.moss(P, N)
        rd, ri = s.rt.query(P, workers=-1); rr = s.rr[ri]; u = rd/rr; root = ss(1.05, .88, u); near = ss(2.6, 1.1, u)*(1-root)
        m = m*(1-root)*(1-.75*stone*(noise(P,.03,3) > .38))
        h = h*(1-stone*.75)*(1-m*.7) + dome[a,k] - .0022*ring
        strand = fbm(warp(P,.03,.004,2), .011, 2, (1,1,3.2), 2); pad = fbm(P, .028, 7, (1,1,1.5), 2)
        h += m*(.007 + .017*pad + (.010*(strand-.5) if fine else 0))
        rh = rr*1.05*np.sqrt(np.clip(1-u*u, 0, 1)); h = h*(1-root*.6) + rh*root - .0012*near
        if not full: return h
        nd = np.full(len(P), 9.); 
        for n in s.B.nails:
            q = (np.c_[x,f,z]-n[:3])@n[3:12].reshape(3,3).T; nd = np.minimum(nd, np.sqrt((q[:,0]/n[12])**2+(q[:,1]/n[13])**2+(q[:,2]/(n[14]*1.5))**2))
        return h, dict(fold=abs(2*fbm(P,.13,2,(1,1,.62))-1), crack=crack, c2=c2, cid=cid, cid2=cid2, line=line, stone=stone, ring=ring, moss=m, strand=strand, pad=pad, root=root, near=near, u=u, nail=ss(1.04,.93,nd), nid=i[a,k], fc=fc)

def grow(body, out):
    B = Body(body); S = Skin(B); n = len(B.V); h = np.concatenate([S.shape(B.V[i:i+300000], B.N[i:i+300000]) for i in range(0, n, 300000)])
    P = B.V + B.N*h[:,None]; P[:,2] = np.maximum(P[:,2], np.minimum(B.V[:,2], .002)); np.savez(out, V=(P*A((1,-1,1))).astype(np.float32), F=B.F); print("out by", h.min().round(4), h.max().round(4))

# ---------------------------------------------------------------- the parts that stand off him
class Parts:
    """Triangles with their own flat layout in metres. mat: 1 bark, 2 iron, 3 grip, 4 bronze; 9 a cutout card."""
    def __init__(s): s.V, s.F, s.UV, s.mat, s.WP, s.N, s.isl, s.n, s.k = [], [], [], [], [], [], [], 0, 0
    def add(s, V, F, uv, mat, wp, N=None, ref=None):                     # every face is turned to look outwards: along N, or along ref
        V, F = A(V, float), A(F, int); g = np.cross(V[F[:,1]]-V[F[:,0]], V[F[:,2]]-V[F[:,0]]); w = (g*(A(ref, float) if ref is not None else np.broadcast_to(N, V.shape)[F].mean(1))).sum(1) < 0; F[w] = F[w][:,::-1]; s.V.append(V); s.F.append(F+s.n); s.UV.append(A(uv, float)); s.mat.append(np.full(len(F), mat)); s.isl.append(np.full(len(F), s.k)); s.k += 1
        s.WP.append(np.broadcast_to(wp, V.shape).astype(float)); s.N.append(np.full(V.shape, np.nan) if N is None else np.broadcast_to(N, V.shape).astype(float)); s.n += len(V)
    def tube(s, P, r, B, sides, mat=1, wp=None, flat=1.0, close=False, off=0.0, up=None):
        P = A(P, float); n = len(P); d = np.gradient(P, axis=0) if not close else np.roll(P,-1,0)-np.roll(P,1,0); d = unit(d)
        nn = B.grad(P) if up is None else np.broadcast_to(A(up, float), P.shape); nn = unit(nn - d*(nn*d).sum(1)[:,None]); s_ = np.cross(d, nn); a = np.linspace(0, 2*np.pi, sides+1) + np.pi/sides*0
        rr = np.broadcast_to(r, n); V = P[:,None] + (np.cos(a)[None,:,None]*nn[:,None]*flat + np.sin(a)[None,:,None]*s_[:,None])*rr[:,None,None] + nn[:,None]*np.broadcast_to(off, n)[:,None,None]
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; uv = np.stack(np.broadcast_arrays(L[:,None], a[None]*max(rr.mean(), .004)), 2); m = sides+1
        F = [(i*m+j, (i+1)*m+j, (i+1)*m+j+1) for i in range(n-1) for j in range(sides)] + [(i*m+j, (i+1)*m+j+1, i*m+j+1) for i in range(n-1) for j in range(sides)]
        w = np.repeat(P, m, 0) if wp is None else wp
        nv = (np.cos(a)[None,:,None]*nn[:,None] + np.sin(a)[None,:,None]*s_[:,None]).reshape(-1,3)
        s.add(V.reshape(-1,3), F, uv.reshape(-1,2), mat, w, unit(nv))
    def slab(s, prof, c, U, W, T, th, mat, wp):                          # a flat shape with a ridge: prof (along, half width)
        c, U, W, T = A(c), A(U), A(W), A(T); V, uv = [], []
        for l, w in prof: V += [c+U*l-W*w, c+U*l+T*th*(.3+.7*min(1,w/.01)), c+U*l+W*w, c+U*l-T*th*(.3+.7*min(1,w/.01))]; uv += [(l,-w),(l,0),(l,w),(l,2.2*w)]
        for sd in (0, 1):                                                # front and back, each its own piece
            F = []; ix = [0,1,2] if sd == 0 else [2,3,0]; vv = []; uu = []
            for i, (l, w) in enumerate(prof): vv += [V[4*i+j] for j in ix]; uu += [(l,-w),(l,0),(l,w)]
            for i in range(len(prof)-1):
                for j in (0,1): a = 3*i+j; F += [(a, a+3, a+4), (a, a+4, a+1)]
            s.add(vv, F, uu, mat, wp, ref=T*(1 if sd == 0 else -1))

CUT = dict(tuft=(0,0,.5,.5), tuft2=(.5,0,1,.5), hang=(0,.5,.5,1), twig=(.5,.5,1,1))   # where each cutout sits in its picture (top left origin)
def parts(B, S, wpfix):
    Q = Parts(); R = np.random.default_rng(3)
    lift = lambda p: p + B.grad(p)*(np.interp(np.arange(len(p)), [0, len(p)], [.012, .008]))[:,None]*S.moss(p, B.grad(p))[:,None]
    n0 = 0
    for (p, r, dep) in S.roots:
        L = len(p)*.02
        if dep == 0: n = max(5, int(L/.075)); sd = 5
        elif dep == 1 and L > .20 and r[0] > .0060: n = max(4, int(L/.075)); sd = 3
        else: continue
        t = np.linspace(0, len(p)-1, n); q = np.stack([np.interp(t, np.arange(len(p)), p[:,i]) for i in range(3)], 1); rr = np.interp(t, np.arange(len(p)), r)*(1.18+.22*np.sin(np.arange(n)*2.4))
        rr[-1] *= .3; Q.tube(lift(q), rr, B, sd, 1, wp=np.repeat(q, sd+1, 0), off=rr*.35); n0 += 1
    # the dead sapling on his right shoulder: a stem, four boughs, and cutout twigs
    b0 = B.drop(A([[-.43,-.13,2.22]]))[0]; stem = b0 + A([(.03,0,-.03),(-.005,-.005,.06),(-.03,-.01,.14),(-.035,-.005,.23),(-.06,0,.31)]); Q.tube(stem, A([.021,.016,.013,.010,.005]), B, 5, 1, wp=b0, up=(0,1,.1))
    for a, b, c in ((1,(-.10,.02,.16),(-.17,.03,.22)),(2,(.03,-.02,.21),(.07,-.03,.27)),(2,(-.11,-.03,.21),(-.14,-.05,.29)),(3,(.01,.03,.28),(.02,.03,.35))):
        Q.tube(np.vstack([stem[a], b0+A(b), b0+A(c)]), A([.0085,.006,.003]), B, 3, 1, wp=b0, up=(0,1,.1))
    def card(c, right, up, w, h, name, wp, N, ref=None, both=True):
        c, right, up = A(c), A(right), A(up); u0,v0,u1,v1 = A(CUT[name])+A((1,2.5 if name in ("hang","twig") else 1,-1,-1))*.010
        if R.random() < .5 and name != "twig": u0, u1 = u1, u0
        V = [c-right*w/2, c+right*w/2, c+right*w/2+up*h, c-right*w/2+up*h]; Q.add(V, [(0,1,2),(0,2,3)], [(u0,v1),(u1,v1),(u1,v0),(u0,v0)], 9, wp, N, ref)
        if both:                                                         # a second one a hair behind, facing the other way: one-sided cards light the same from either side
            g = unit(np.cross(right, up)); g = g*np.sign(g@(A(ref, float) if ref is not None else A(N, float)) or 1)*.003; Q.add([v-g for v in V], [(0,1,2),(0,2,3)], [(u0,v1),(u1,v1),(u1,v0),(u0,v0)], 9, wp, N, -(A(ref, float) if ref is not None else A(N, float)))
    for ang in (0, 1.3, 2.4): card(b0+A((-.035,0,.07)), (np.cos(ang),np.sin(ang),0), (0,0,1), .36, .36, "twig", b0, (0,.45,.9))
    # moss tufts: thick where the outline shows them, leaning the way the shag hangs
    m = S.moss(B.V, B.N); x, f, z = abs(B.V[:,0]), B.V[:,1], B.V[:,2]; N = B.N
    wgt = m*(1 + 1.6*ss(.2,.7,N[:,2])*(z>1.9) + 1.0*(x>.6)*(N[:,0]*np.sign(B.V[:,0])>.5)); wgt[(S.rt.query(B.V, workers=-1)[0] < .02)] = 0; wgt[(m < .55) | (z < .30) | ((x > .5) & (z < 1.02)) | ((x > .16) & (x < .42) & (z > 2.17) & (abs(f) < .22))] = 0
    idx = R.choice(len(wgt), 9000, p=wgt/wgt.sum()); got = np.zeros((0,3)); 
    for i in idx:
        if len(got) >= 250: break
        if len(got) and (np.linalg.norm(got-B.V[i], axis=1) < .072).any(): continue
        got = np.vstack([got, B.V[i]]); p, n = B.V[i], N[i]; dn = A((0,0,-1.))+n*0; dn = dn - n*(dn@n); up_ = n[2] > .55
        lean = unit(n*(.70 if up_ else .30) + (dn*.35 if up_ else unit(dn)*.80) + R.normal(0,.16,3) + (A((0,0,.35)) if up_ else 0)); rt = unit(np.cross(lean, n) + R.normal(0,.22,3)); s_ = R.uniform(.8,1.25)
        card(p + n*.006 - lean*.018, rt, lean, .125*s_, .072*s_, "tuft" if R.random() < .5 else "tuft2", p, unit(n*.8+A((0,0,.35))), A((p[0]-(.0 if abs(p[0]) < .5 else np.sign(p[0])*.55), p[1]+.05, .0)) + n*.05, both=up_ or n[2] > .2)
    # hanging root hair: forearms' undersides, elbows, crotch, rump and the edge of the back's moss
    hang = [((sx*.72,-.36,1.28),.15,.21) for sx in (1,-1)] + [((sx*.74,-.33,1.18),.12,.18) for sx in (1,-1)] + [((sx*.76,-.26,1.08),.10,.15) for sx in (1,-1)] + [((sx*.72,-.46,1.42),.15,.21) for sx in (1,-1)] + [((sx*.86,-.10,1.20),.12,.18) for sx in (1,-1)] + [((sx*.88,-.18,1.36),.14,.2) for sx in (1,-1)] + \
           [((.07,.06,.93),.13,.2),((-.08,.02,.93),.13,.18),((.10,-.12,.93),.12,.2),((-.11,-.10,.93),.13,.17)] + [((sx*.30,-.40,.88),.14,.16) for sx in (1,-1)] + \
           [((sx*.205,.12,2.17),.13,.27) for sx in (1,-1)] + [((sx*.215,.02,2.24),.13,.26) for sx in (1,-1)] + [((sx*.15,.24,2.08),.12,.21) for sx in (1,-1)] + [((.05,.30,2.05),.11,.15),((-.06,.30,2.05),.12,.18)]
    for c, w_, l_ in hang:
        p = B.drop(A([c]))[0]; n = B.grad(p[None])[0]
        if abs(B.d(p[None])[0]) > .01: continue
        n_ = unit(A((n[0],n[1],0))+1e-6); rt = unit(np.cross(n_, (0,0,1.))+R.normal(0,.15,3)); card(p+n*.004+n_*.006+A((0,0,.02)), -rt, unit(A((0,0,-1.))+n_*.16), w_, l_*R.uniform(.9,1.15), "hang", p, unit(n_+A((0,0,.3))), n_)
    # the old bronze ring brooch, caught under the roots on his right breast
    c = B.drop(A([[-.245,.30,1.835]]))[0]; n = B.grad(c[None])[0]; up = unit(A((.10,0,1.))-n*n[2]); rt = np.cross(up, n); a = np.linspace(.55, 2*np.pi-.25, 19); o = c + n*.020
    rp = o + (np.cos(a+1.1)[:,None]*rt + np.sin(a+1.1)[:,None]*up)*.098 + n*(.012*np.cos(a*2))[:,None]; Q.tube(rp, .0115, B, 5, 4, wp=c, up=n)
    for e, k in ((0,-1),(18,1)):                                         # knobs at the gap
        t = unit(rp[e]-rp[e-k*1 if e else 1]); Q.tube(np.vstack([rp[e]-t*.012, rp[e], rp[e]+t*.013, rp[e]+t*.022]), A([.006,.019,.018,.004]), B, 5, 4, wp=c, up=n)
    pn = unit(rt*.50+up*.86); Q.tube(np.vstack([o-pn*.115, o+n*.012, o+pn*.135]), A([.005,.0055,.0022]), B, 4, 4, wp=c, up=n)
    # the short rusted dagger, thrust slantwise through the roots at the waist
    c = B.drop(A([[.215,.36,1.555]]))[0]; n = B.grad(c[None])[0]; U = unit(A((-.42,0,-.90))); U = unit(U - n*(U@n)); W = np.cross(n, U); o = c + n*.026
    Q.slab([(0,.030),(.07,.029),(.155,.025),(.215,.015),(.250,.001)], o, U, W, n, .008, 2, c)
    Q.tube(np.vstack([o-W*.062, o-W*.03, o+W*.03, o+W*.062])+U*-.006, A([.0095,.012,.012,.0095]), B, 5, 2, wp=c, up=n)
    Q.tube(np.vstack([o-U*.010, o-U*.045, o-U*.080, o-U*.105]), A([.0125,.0150,.0140,.0115]), B, 6, 3, wp=c, up=n)
    Q.tube(np.vstack([o-U*.100, o-U*.108, o-U*.126, o-U*.138]), A([.008,.020,.019,.004]), B, 6, 2, wp=c, up=n)
    print("root tubes", n0, "tufts", len(got)); return Q

# ---------------------------------------------------------------- unwrap
def unwrap(B, V, F, Q):
    import bpy, bmesh
    from build_barrow_troll_body import J
    nV = len(V); solid = np.hstack(Q.mat) < 9; PV, PF, PU = np.vstack(Q.V), np.vstack(Q.F), np.vstack(Q.UV)
    C = V[F].mean(1); fn = unit(np.cross(V[F[:,1]]-V[F[:,0]], V[F[:,2]]-V[F[:,0]])); sn = B.grad(C, .02); x, f, z = abs(C[:,0]), C[:,1], C[:,2]; sg = np.sign(C[:,0])
    hd, a, l = [B.part(q, C) for q in (B.hd, B.a, B.l)]; t = B.part(B.t, C)
    head = (hd < t+.01) & (z > 2.03) & (f > -.06) | (z > 2.36); ear = head & (x > .200) & (z > 2.26); arm = (a < t) & (a < l) & (x > .40) & ~head; leg = (l < t+.01) & (z < 1.03) & ~arm
    part = np.zeros(len(F), int); part[leg] = 1; part[leg & (z < .60)] = 2; part[leg & (z < .20)] = 3; part[arm] = 4; part[arm & (z < 1.50)] = 5; part[arm & (z < .97)] = 6; part[head] = 7; part[ear] = 8
    ax = {0:(0,1,0), 1:(0,1,0), 2:(0,1,0), 3:(0,.35,1), 4:(.8,.5,.2), 5:(.9,.3,0), 6:(1,0,0), 7:(0,1,.12), 8:(.3,.9,0)}
    side = np.zeros(len(F))
    for k, v in ax.items(): v = A(v, float); m = part == k; side[m] = (sn[m]*np.c_[np.full(m.sum(), v[0])*sg[m], np.full(m.sum(), v[1]), np.full(m.sum(), v[2])]).sum(1)
    lab = part*4 + (side > (0 if 0 else -.05))*2 + ((C[:,0] < 0) & np.isin(part, (1,2,3,4,5,6,8)))
    # neighbours vote, so the charts have clean edges
    e = {}; nb = [[] for _ in F]
    for i, tr in enumerate(F):
        for a_, b_ in ((0,1),(1,2),(2,0)):
            k = (min(tr[a_],tr[b_]), max(tr[a_],tr[b_])); 
            if k in e: nb[i].append(e[k]); nb[e[k]].append(i)
            else: e[k] = i
    for _ in range(12):
        new = lab.copy()
        for i, q in enumerate(nb):
            u, c = np.unique(lab[q], return_counts=True)
            if c.max() >= 2: new[i] = u[c.argmax()]
        if (new == lab).all(): break
        lab = new
    bpy.ops.wm.read_factory_settings(use_empty=True)
    AV = np.vstack([V, PV]); AF = np.vstack([F, PF[solid]+nV]); isl = np.r_[lab, 1000+np.hstack(Q.isl)[solid]]
    me = bpy.data.meshes.new("u"); me.from_pydata((AV*A((1,-1,1))).tolist(), [], AF.tolist()); me.update(); uvl = me.uv_layers.new(name="UVMap"); o = bpy.data.objects.new("u", me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True)
    assert len(me.polygons) == len(AF)
    bpy.ops.object.mode_set(mode="EDIT"); bm = bmesh.from_edit_mesh(me); bm.faces.ensure_lookup_table(); uv = bm.loops.layers.uv.active
    for ed in bm.edges: ed.seam = bool(len(ed.link_faces) == 2 and isl[ed.link_faces[0].index] != isl[ed.link_faces[1].index])
    for fc in bm.faces: fc.select = fc.index < len(F)
    bmesh.update_edit_mesh(me); bpy.ops.uv.unwrap(method="MINIMUM_STRETCH", iterations=60, margin=.0)
    bm = bmesh.from_edit_mesh(me); bm.faces.ensure_lookup_table(); uv = bm.loops.layers.uv.active
    U = A([[lp[uv].uv[:] for lp in fc.loops] for fc in bm.faces]); U[len(F):] = PU[PF[solid]]*1.0
    # every chart at true size, the face half as big again
    ar3 = lambda q: np.linalg.norm(np.cross(q[:,1]-q[:,0], q[:,2]-q[:,0]), axis=1)/2; a3 = ar3(AV[AF]); d1, d2 = U[:,1]-U[:,0], U[:,2]-U[:,0]; a2 = abs(d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0])/2
    # charts really in one piece
    import scipy.sparse as sp; from scipy.sparse.csgraph import connected_components as cc
    r, c = [], []
    for i, q in enumerate(nb):
        for j in q:
            if lab[i] == lab[j]: r.append(i); c.append(j)
    r += list(range(len(F), len(AF))); c += [len(F)+int(np.flatnonzero(isl[len(F):] == isl[i])[0]) for i in range(len(F), len(AF))]
    k, ch = cc(sp.coo_matrix((np.ones(len(r)), (r, c)), (len(AF),)*2), False)
    for q in range(k):
        m = ch == q; s_ = np.sqrt(a3[m].sum()/max(a2[m].sum(), 1e-12))
        if m[:len(F)].any():
            pt, sd = np.bincount(part[np.flatnonzero(m)]).argmax(), np.median(side[np.flatnonzero(m)]); s_ *= {7: 1.75 if sd > 0 else 1.0, 8: 1.25, 6: 1.1, 3: 1.0 if sd > -.3 else .6}.get(pt, 1.0)
        else: s_ *= 1.6 if np.hstack(Q.mat)[solid][np.flatnonzero(m)[0]-len(F)] in (2,3,4) else .9
        U[m] *= s_
        U[m] += A((q*7.0, 0))
    for fc in bm.faces:
        fc.select = True
        for j, lp in enumerate(fc.loops): lp[uv].uv = U[fc.index, j]
    bmesh.update_edit_mesh(me); bpy.ops.uv.select_all(action="SELECT") if False else None
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="FRACTION", margin=.0035, shape_method="CONCAVE")
    bm = bmesh.from_edit_mesh(me); bm.faces.ensure_lookup_table(); uv = bm.loops.layers.uv.active; U = A([[lp[uv].uv[:] for lp in fc.loops] for fc in bm.faces]); bpy.ops.object.mode_set(mode="OBJECT")
    d1, d2 = U[:,1]-U[:,0], U[:,2]-U[:,0]; print("charts", k, "atlas used", (abs(d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0])/2).sum().round(3), "range", U.min().round(3), U.max().round(3))
    return AV, AF, U

def raster(U, n):
    """For each texel the triangle over it and where in it; a picture's rows run down from the top."""
    tri = np.full((n,n), -1, np.int32); bc = np.zeros((n,n,3), np.float32); hits = np.zeros((n,n), np.uint8)
    Px = np.stack([U[:,:,0]*n-.5, (1-U[:,:,1])*n-.5], 2)
    for t, p in enumerate(Px):
        lo = np.maximum(np.floor(p.min(0)).astype(int), 0); hi = np.minimum(np.ceil(p.max(0)).astype(int), n-1)
        if (hi < lo).any(): continue
        X, Y = np.meshgrid(np.arange(lo[0],hi[0]+1), np.arange(lo[1],hi[1]+1)); d = (p[1,0]-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(p[1,1]-p[0,1])
        if abs(d) < 1e-9: continue
        b1 = ((X-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(Y-p[0,1]))/d; b2 = ((p[1,0]-p[0,0])*(Y-p[0,1])-(X-p[0,0])*(p[1,1]-p[0,1]))/d; b0 = 1-b1-b2; m = (b0 >= -1e-6)&(b1 >= -1e-6)&(b2 >= -1e-6)
        if m.any(): tri[Y[m],X[m]] = t; bc[Y[m],X[m]] = np.stack([b0[m],b1[m],b2[m]], 1); hits[Y[m],X[m]] += 1
    print("texels", (tri >= 0).mean().round(3), "covered twice", (hits > 1).sum()); return tri, bc

# ---------------------------------------------------------------- paint
OCHRE, OLIVE, EARTH, MOSS, ROOT, STONE, DARK = [rgb(h) for h in ("b99c6e","8c8568","937651","7b6f50","c2a97d","b7a07a","3a2f20")]
def along(q, pts, w0, w1):                                               # 1 on a drawn line, 0 past its edge
    pts = A(pts); d = np.full(len(q), 9.)
    for a, b in zip(pts[:-1], pts[1:]): t = np.clip(((q-a)@(b-a))/((b-a)@(b-a)), 0, 1); d = np.minimum(d, np.linalg.norm(q-a-t[:,None]*(b-a), axis=1))
    return ss(w1, w0, d)
def features(q):
    """The face as the sheet inks it: how dark, how light. q is a point on his left half."""
    n = (noise(q,.030,8)-.5)*.004; p = q + n[:,None]; f = q[:,1]
    dark = np.maximum.reduce([
        .95*along(p, [(0,.364,2.187),(.055,.354,2.188),(.103,.318,2.174),(.142,.280,2.126)], .0045, .0125),   # the mouth
        .55*along(p, [(.142,.280,2.126),(.150,.268,2.100)], .003, .014),
        .80*along(p, [(.030,.325,2.392),(.060,.320,2.386),(.110,.296,2.388),(.150,.255,2.376)], .006, .017),   # under the brow
        .75*along(p, [(.013,.350,2.436),(.020,.350,2.398)], .003, .010),                                       # the frown
        .55*along(p, [(.050,.330,2.322),(.090,.320,2.310),(.138,.284,2.318)], .002, .010),                     # under the bags
        .62*along(p, [(.066,.345,2.300),(.106,.326,2.240),(.156,.280,2.150)], .004, .017),                     # nose to jowl
        .60*along(p, [(.028,.325,2.375),(.040,.325,2.330),(.062,.335,2.292)], .004, .015),                     # beside the nose
        .85*along(p, [(.022,.340,2.232),(.036,.330,2.236)], .006, .016),                                       # nostrils
        .55*along(p, [(0,.345,2.140),(.050,.332,2.138),(.090,.300,2.128)], .004, .016)])                       # under the lip
    light = np.maximum.reduce([
        along(p, [(.040,.365,2.416),(.110,.330,2.436)], .012, .034), along(p, [(0,.372,2.360),(0,.390,2.280)], .010, .036),
        .8*along(p, [(0,.366,2.162),(.080,.336,2.160)], .006, .018), .7*along(p, [(0,.362,2.206),(.070,.336,2.206)], .004, .012),
        .7*along(p, [(.110,.300,2.280),(.135,.270,2.262)], .010, .040), .7*along(p, [(0,.356,2.090),(.040,.345,2.090)], .015, .045)])
    k = ss(.20,.24,f); return dark*k, light*k*(1-dark)
def skin_colour(S, P, N):
    h, m = S.height(P, N, full=True); B = S.B
    ao = np.ones(len(P))
    for d_, k in ((.02,.35),(.06,.4),(.15,.45)): ao *= 1-k*np.clip(1-B.d(P+N*d_)/d_, 0, 1)
    t = ss(.35,.65, fbm(P,.22,3)*.6 + fbm(P,.05,6)*.4); c = mix(OCHRE[None], OLIVE[None], t*np.where(m["fc"], .35, .85)); c = mix(c, EARTH[None], ss(.5,.72,fbm(P,.12,5))*np.where(m["fc"], .25, .6))
    c = c*(1 + .26*(m["cid"]-.5) + .16*(m["cid2"]-.5))[:,None]*(1.06)
    c = mix(c, MOSS[None]*.95, ss(.50,.62,fbm(P,.040,2))*.50*(~m["fc"]))                                     # lichen stain
    c = c*(1-.10*m["fc"])[:,None]
    c = mix(c, DARK[None], np.clip(ss(.10,.0,m["fold"])*.55, 0, 1)); c = mix(c, DARK[None], np.clip(m["crack"]*.70 + m["c2"]*np.where(m["fc"], .34, .50) + m["line"]*.45 + m["ring"]*.55, 0, .86))
    sc = STONE[None]*(.80+.34*S_rand(m["nid"]))[:,None]*(.86+.28*fbm(P,.012,4))[:,None]; c = mix(c, sc*(1-.35*m["c2"])[:,None], m["stone"])
    g = mix((MOSS*.52)[None], (MOSS*1.22)[None], np.clip((m["strand"]-.30)*2.3, 0, 1)); g = mix(g, rgb("9a8a60")[None], ss(.50,.75,m["pad"])*.45); c = mix(c, g, np.clip(m["moss"]*1.05, 0, 1)*(1-.55*ss(.56,.70,fbm(P,.024,6,(1,1,1.6),2))))
    c = mix(c, DARK[None], m["near"]*.72*(1-m["moss"]*.4)); rc = ROOT[None]*(1.10-.50*np.clip(m["u"],0,1)**2)[:,None]*(.82+.36*noise(P,.012,1))[:,None]; c = mix(c, rc, m["root"])
    c = mix(c, (rgb("9c8a62"))[None]*(.85+.3*noise(P,.02,3))[:,None], m["nail"])
    # eyes, lids, lips, nostrils
    q = np.c_[abs(P[:,0]),P[:,1],P[:,2]]; d = np.linalg.norm(q-FRONT_EYE, axis=1); ball = (d < .0388) & (q[:,1] > FRONT_EYE[1]); look = A((.083,.304,2.371)); a = np.hypot(q[:,0]-look[0], q[:,2]-look[2])
    eye = np.where((a < .0056)[:,None], rgb("0d0a07"), np.where((a < .0120)[:,None], mix(rgb("94601c")[None], rgb("dba53c")[None], ss(.0115,.005,a)), rgb("8f7f58")[None]*.66)); eye = eye*(1-.55*ss(.0108,.0122,a)*ss(.0150,.0130,a))[:,None]
    dk, li = features(q); c = c*(1+.30*li)[:,None]; c = mix(c, DARK[None], dk); rim = ss(.052,.040,d)*(~ball); c = mix(c, DARK[None], rim*.78*(q[:,1] > .27)); eye = eye*(.60+.40*ss(2.386,2.374,q[:,2]))[:,None]; c = np.where(ball[:,None], eye, c); h = np.where(ball, 0, h)
    lip = ss(.020,.010, abs(q[:,2]-2.186+ss(.06,.14,q[:,0])*.03))*(q[:,1] > .26)*(q[:,0] < .125); c = mix(c, rgb("8a5f45")[None], lip*.30)
    ear = on_ear(q); bare = OCHRE[None]*(.94+.22*fbm(P,.02,4))[:,None]; bare = mix(bare, DARK[None], m["c2"]*.45); c = mix(c, bare, ear*.85*(1-m["root"]))
    e_ = (q-EAR)@EARX.T; hol = ss(1.10,.55,np.sqrt((e_[:,0]/.041)**2+((e_[:,1]-.010)/.068)**2))*ss(-.35,.1,np.c_[N[:,0]*np.sign(P[:,0]),N[:,1:]]@EARX[2]); c = mix(c, DARK[None], hol*ear*.72)
    k = np.where(m["fc"], .34, .50); c = c*(k+(1-k)*np.maximum(np.clip(ao,0,1), ear*.8))[:,None]; return c, h
S_rand = lambda i: np.random.default_rng(9).random(2000)[i]
def part_colour(P, N, mat, uv):
    c = np.zeros((len(P),3)); h = np.zeros(len(P)); L, a = uv[:,0], uv[:,1]; g = np.c_[L*.35, a*3.0, a*0]
    b = fbm(g, .012, 3); m = mat == 1; c[m] = (ROOT[None]*(.50+.72*b)[:,None])[m]; h[m] = (.005*b)[m]; k = ss(.42,.30,b); c[m] = mix(c, DARK[None], k*.65)[m]
    r = fbm(P, .018, 5); r2 = fbm(P,.006,2); m = mat == 2; c[m] = mix(rgb("736c60")[None]*(.75+.5*r2)[:,None], rgb("7a5638")[None], ss(.45,.62,r)*.8)[m]; h[m] = (.0022*r+.0012*r2)[m]
    m = mat == 3; w = abs(np.sin(L*420+a*60)); c[m] = (rgb("6a5238")[None]*(.55+.65*w)[:,None])[m]; h[m] = (.0016*w)[m]
    m = mat == 4; c[m] = mix(rgb("8a6d3c")[None]*(.7+.6*r2)[:,None], rgb("66785f")[None], ss(.55,.72,r)*.6)[m]; h[m] = (.0014*r2)[m]; return c, h

def cutouts(n=256):
    """The see-through picture: two moss tufts, hanging root hair, dead twigs with a few leaves."""
    from PIL import Image, ImageDraw
    k = 4; im = Image.new("RGBA", (n*2*k,)*2, (0,0,0,0)); D = ImageDraw.Draw(im); R = np.random.default_rng(21); q = n*k; c8 = lambda c: tuple(int(max(0,min(255,v*255))) for v in c)+(255,)
    def stroke(P, w0, w1, c):
        P = A(P); m = len(P)
        for i in range(m-1):
            w = w0+(w1-w0)*i/(m-1); D.line([tuple(P[i]), tuple(P[i+1])], fill=c, width=max(1,int(w*k))); D.ellipse([P[i][0]-w*k/2, P[i][1]-w*k/2, P[i][0]+w*k/2, P[i][1]+w*k/2], fill=c)
    for ox in (0, q):                                                    # a mat of blades, thick at the foot
        for j in range(120):
            u = R.beta(1.6,1.6) if j > 60 else R.uniform(.1,.9); L = R.uniform(.25,.95)*(1-1.3*abs(u-.5)**1.4); le = (u-.5)*.55+R.normal(0,.13); t = np.linspace(0,1,7); x = ox+q*(np.clip(u,.08,.92)+le*L*t**1.6); y = q*(.995-L*t*(1-.10*t))
            x = np.clip(x, ox+9*k, ox+q-9*k); s = R.uniform(.55,1.35)*(.75+.25*j/230); stroke(np.c_[x,y], R.uniform(4,7), 2.2, c8(mix(MOSS, rgb("a08c5c"), R.random()*.7)*s))
    for j in range(38):                                                  # hair of root
        u = np.clip(R.normal(.5,.17),.09,.91); L = R.uniform(.35,.97)*(1-.9*abs(u-.5)); t = np.linspace(R.uniform(0,.16)+.5*abs(u-.5),1,14); x = q*(u + np.cumsum(R.normal(0,.011,14))); y = q+q*(.995-L*t); s = R.uniform(.45,.95); stroke(np.c_[np.clip(x,6*k,q-6*k),y], R.uniform(3,6), 1.6, c8(mix(ROOT, MOSS, R.random()*.55)*s))
    def bough(p, a, L, w, d):
        P = [p]
        for i in range(5): a += R.normal(0,.13); p = p+A((np.sin(a),-np.cos(a)))*L/5; P.append(p)
        stroke(P, w, w*.6, c8(ROOT*R.uniform(.42,.62)))
        if d == 0:
            for _ in range(2):
                e = p+R.normal(0,3*k,2); w_ = R.uniform(2.6,4.2)*k; D.ellipse([e[0]-w_*.6,e[1]-w_,e[0]+w_*.6,e[1]+w_], fill=c8(mix(MOSS, rgb("9a7a3c"), R.random())*.85))
            return
        for sg in (-1,1): bough(p, a+sg*R.uniform(.25,.6), L*R.uniform(.60,.78), w*.68, d-1)
        if d > 1: bough(P[3], a+R.choice((-1,1))*R.uniform(.5,.9), L*.55, w*.55, d-2)
    bough(A((q*1.5, q*1.985)), 0, q*.265, 7, 4)
    im = im.resize((n*2,)*2, Image.LANCZOS); a = np.asarray(im).astype(float); rgbp = a[:,:,:3]*(a[:,:,3:]>0); w = (a[:,:,3]>0).astype(float)
    # colour carried out past the edges, so no dark rim shows at a distance
    for s_ in (2,5,12,30): nw = gaussian_filter(w, s_); fill = np.stack([gaussian_filter(rgbp[:,:,i]*w, s_) for i in range(3)],2)/np.maximum(nw,1e-4)[:,:,None]; m = (w < .5)&(nw > .02); rgbp[m] = fill[m]; w = np.where(m, 1, w)
    al = np.clip((a[:,:,3]-60)*2.2, 0, 255); return np.dstack([rgbp, al]).astype(np.uint8)

def paint(body, low, out, size=1024):
    from PIL import Image
    B = Body(body); S = Skin(B); z = np.load(low); V, F = z["V"].astype(float)*A((1,-1,1)), z["F"].astype(int); Q = parts(B, S, None)
    fn = np.cross(V[F[:,1]]-V[F[:,0]], V[F[:,2]]-V[F[:,0]])
    if (fn*B.grad(V[F].mean(1))).sum() < 0: F = F[:,::-1]
    AV, AF, U = unwrap(B, V, F, Q); nf, nv = len(F), len(V); mat = np.r_[np.zeros(nf, int), np.hstack(Q.mat)]; solid = mat[nf:] < 9
    # smooth normals: the sculpt's own slope a little spread, so the bumps are left to the bump picture
    NL = unit(sum(B.N[B.tree.query(V, k=24)[1]].transpose(1,0,2))); g = B.grad(V, .02); NL = unit(NL+g*.6); PN = np.vstack(Q.N); fnp = np.zeros_like(PN); pv, pf = np.vstack(Q.V), np.vstack(Q.F); q = np.cross(pv[pf[:,1]]-pv[pf[:,0]], pv[pf[:,2]]-pv[pf[:,0]])
    for i in range(3): np.add.at(fnp, pf[:,i], q)
    bad = np.isnan(PN[:,0]); PN[bad] = unit(fnp)[bad]; AN = np.vstack([NL, PN]); AWP = np.vstack([V, np.vstack(Q.WP)]); AUV0 = np.vstack([np.zeros((nv,2)), np.vstack(Q.UV)])
    tri, bc = raster(U, size); ys, xs = np.nonzero(tri >= 0); t = tri[ys,xs]; b = bc[ys,xs]; fm = np.r_[np.zeros(nf,int), mat[nf:][solid]][t]
    P = (AV[AF[t]]*b[:,:,None]).sum(1); N = unit((AN[AF[t]]*b[:,:,None]).sum(1)); uv0 = (AUV0[AF[t]]*b[:,:,None]).sum(1)
    # which way u and v run on the skin, for the bump picture (right for +u, up for +v)
    e1, e2 = AV[AF[:,1]]-AV[AF[:,0]], AV[AF[:,2]]-AV[AF[:,0]]; d1, d2 = U[:,1]-U[:,0], U[:,2]-U[:,0]; det = d1[:,0]*d2[:,1]-d2[:,0]*d1[:,1]; det = np.where(abs(det) < 1e-14, 1e-14, det)[:,None]
    Tu = (e1*d2[:,1:]-e2*d1[:,1:])/det; Tv = (e2*d1[:,:1]-e1*d2[:,:1])/det
    # shared along the chart, so facets do not show
    key = np.c_[AF.ravel(), np.round(U.reshape(-1,2)*1e5).astype(int)]; _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel(); w = np.repeat(np.linalg.norm(np.cross(e1,e2),axis=1), 3)[:,None]
    TU, TV = np.zeros((inv.max()+1,3)), np.zeros((inv.max()+1,3)); np.add.at(TU, inv, np.repeat(unit(Tu),3,0)*w); np.add.at(TV, inv, np.repeat(unit(Tv),3,0)*w); TU, TV = unit(TU)[inv].reshape(-1,3,3), unit(TV)[inv].reshape(-1,3,3)
    T = (TU[t]*b[:,:,None]).sum(1); T = unit(T-N*(T*N).sum(1)[:,None]); Bi = np.cross(N, T); sgn = np.sign((Bi*(TV[t]*b[:,:,None]).sum(1)).sum(1)); Bi *= sgn[:,None]
    col = np.zeros((len(P),3)); nrm = np.zeros((len(P),3)); s = fm == 0
    # skin: from the thinned shape back to the sculpt, then the detail's slope
    d, i = B.tree.query(P[s], k=6, workers=-1); w = 1/(d+1e-3); w /= w.sum(1)[:,None]; Pb = B.drop((B.V[i]*w[:,:,None]).sum(1), 3); Ns = unit((B.N[i]*w[:,:,None]).sum(1))
    def chunks(fn, *a): n = len(a[0]); r = [fn(*[q[k:k+200000] for q in a]) for k in range(0, n, 200000)]; return [np.concatenate(q) for q in zip(*r)] if isinstance(r[0], tuple) else np.concatenate(r)
    c, h = chunks(lambda p, n: skin_colour(S, p, n), Pb, Ns); col[s] = c; t1 = unit(np.cross(Ns, A((.3,.5,.81)))); t2 = np.cross(Ns, t1); e = .0016
    h0 = chunks(lambda p, n: S.height(p, n), Pb, Ns); g1 = (chunks(lambda p, n: S.height(p, n), Pb+t1*e, Ns)-h0)/e; g2 = (chunks(lambda p, n: S.height(p, n), Pb+t2*e, Ns)-h0)/e
    dq = np.linalg.norm(np.c_[abs(Pb[:,0]),Pb[:,1],Pb[:,2]]-FRONT_EYE, axis=1) < .039; g1[dq] = 0; g2[dq] = 0; k = 1/np.maximum(1, np.hypot(g1,g2)/1.5)
    nrm[s] = unit(Ns - (t1*g1[:,None]+t2*g2[:,None])*k[:,None])
    s = ~s; c, h = part_colour(P[s], N[s], fm[s], uv0[s]); col[s] = c
    # the parts' bumps, straight off their own height across the picture
    HM = np.zeros((size,size)); HM[ys[s],xs[s]] = h; px = np.sqrt((np.linalg.norm(np.cross(e1,e2),axis=1)/np.maximum(abs(det[:,0]),1e-12)))/size; gx = np.gradient(HM, axis=1)[ys,xs][s]; gy = -np.gradient(HM, axis=0)[ys,xs][s]; r = np.clip(np.stack([gx,gy],1)/px[t[s]][:,None], -.8, .8)
    nrm[s] = unit(N[s]-T[s]*r[:,:1]-Bi[s]*r[:,1:])
    tn = np.stack([(nrm*T).sum(1), (nrm*Bi).sum(1), np.maximum((nrm*N).sum(1), .25)], 1); tn = unit(tn)
    # shade from what lies over the skin: roots, ring and dagger darken what is under them
    from scipy.ndimage import distance_transform_edt as edt
    C = np.zeros((size,size,3)); M = np.zeros((size,size,3)); M[:,:,2] = 1; C[ys,xs] = np.clip(col,0,1); M[ys,xs] = tn; _, (iy,ix) = edt(tri < 0, return_indices=True); C, M = C[iy,ix], M[iy,ix]
    Image.fromarray((C*255+.5).astype(np.uint8)).save(out[:-4]+"_colour.png"); Image.fromarray(((M*.5+.5)*255+.5).astype(np.uint8)).save(out[:-4]+"_bump.png"); Image.fromarray(cutouts(192), "RGBA").quantize(96, method=Image.Quantize.FASTOCTREE).save(out[:-4]+"_cut.png")
    # one list of triangles for the rig: skin and solid parts on the atlas, cards on the cutouts
    cards = pf[~solid]+nv; cu = np.vstack(Q.UV)[pf[~solid]]; cu = np.stack([cu[:,:,0], 1-cu[:,:,1]], 2)
    B3 = A((1,-1,1)); np.savez(out, V=(AV*B3).astype(np.float32), F=np.vstack([AF, cards])[:, ::-1].astype(np.int32), UV=np.concatenate([U, cu])[:, ::-1].astype(np.float32), N=(AN*B3).astype(np.float32), WP=(AWP*B3).astype(np.float32), mat=np.r_[np.zeros(len(AF),int), np.ones(len(cards),int)], skin=nf)
    print("triangles: skin", nf, "roots and grave goods", int(solid.sum()), "cards", len(cards), "all", nf+len(pf))

def far(near, out, n=1700):
    """The same troll for a long way off: his own skin thinned (the roots are painted on it) and the sapling's stem, no cards, the atlas at half size and no bump picture."""
    import bpy; from PIL import Image
    z = np.load(near); k = z["mat"] == 0; w = z["WP"][z["F"]]; st = (w == w[:,:1]).all((1,2)) & (w[:,0,2] > 2.15) & (w[:,0,0] < -.38) & k; k = np.arange(len(k)) < int(z["skin"]); F, UV = z["F"][k], z["UV"][k]; V = z["V"]; bpy.ops.wm.read_factory_settings(use_empty=True)
    me = bpy.data.meshes.new("f"); me.from_pydata(V.tolist(), [], F.tolist()); me.uv_layers.new(name="u").data.foreach_set("uv", UV.astype(np.float32).ravel()); me.update(); o = bpy.data.objects.new("f", me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True)
    m = o.modifiers.new("d", "DECIMATE"); m.ratio = n/len(F); bpy.ops.object.modifier_apply(modifier="d"); me = o.data; me.calc_loop_triangles()
    P = A([v.co[:] for v in me.vertices]); t = A([q.vertices[:] for q in me.loop_triangles]); lp = A([q.loops[:] for q in me.loop_triangles]); u = np.zeros(len(me.loops)*2, np.float32); me.uv_layers[0].data.foreach_get("uv", u); u = u.reshape(-1,2)[lp]
    us = np.unique(F); d, i = cKDTree(V[us]).query(P); i = us[i]; np.savez(out, V=np.vstack([P, V]).astype(np.float32), F=np.vstack([t, z["F"][st]+len(P)]).astype(np.int32), UV=np.concatenate([u, z["UV"][st]]), N=np.vstack([z["N"][i], z["N"]]), WP=np.vstack([z["WP"][i], z["WP"]]), mat=np.zeros(len(t)+st.sum(), int), skin=len(t))
    Image.open(near[:-4]+"_colour.png").resize((512,512), Image.LANCZOS).save(out[:-4]+"_colour.png"); print("far off:", len(t)+st.sum(), "triangles")

if __name__ == "__main__":
    if sys.argv[1] == "grow": grow(*sys.argv[2:4])
    elif sys.argv[1] == "far": far(*sys.argv[2:4])
    else: paint(*sys.argv[2:5], *(int(a) for a in sys.argv[5:6]))
