"""The barrow troll's body, step 1 of the fresh start: one closed skin, no paint.

Every part is a solid melted into its neighbours (a distance field, metres), so
the skin has no seams and no holes. The villager's own head and hands were tried first; at a
troll's proportions the face lost its lids and lips, so face, hands and feet are
sculpted here feature by feature, on the villager's own skeleton.

Coordinates here are (x, f, z): x the troll's left, f FORWARD, z up; Blender's
y is -f. Everything is read off docs/art/sheets/monster-barrow-troll.png, whose
figure is 683 px tall for 2.6 m.

  python tools/blender/monsters/build_barrow_troll_body.py - <out.npz>
"""
import sys, numpy as np
from skimage import measure

H = 0.004
LO = np.array([-0.03, -0.72, -0.03]); HI = np.array([1.02, 0.56, 2.70])
N = np.ceil((HI - LO) / H).astype(int) + 1
AX = [(LO[i] + H * np.arange(N[i])).astype(np.float32) for i in range(3)]
A = np.array

class Field:
    def __init__(s): s.d = np.full(N, 1.0, np.float32)
    def box(s, lo, hi):
        a = np.clip(np.floor((A(lo) - LO) / H).astype(int), 0, N); b = np.clip(np.ceil((A(hi) - LO) / H).astype(int) + 1, 0, N)
        sl = tuple(slice(i, j) for i, j in zip(a, b))
        return sl, np.meshgrid(*[AX[i][sl[i]] for i in range(3)], indexing="ij", sparse=True)
    def add(s, prim, k=0.0):
        fn, lo, hi = prim; pad = k + 0.03
        sl, P = s.box(A(lo) - pad, A(hi) + pad)
        if 0 in s.d[sl].shape: return
        s.d[sl] = smin(s.d[sl], fn(P).astype(np.float32), k)
    def cut(s, prim, k=0.0):
        fn, lo, hi = prim; pad = k + 0.02
        sl, P = s.box(A(lo) - pad, A(hi) + pad)
        s.d[sl] = -smin(-s.d[sl], fn(P).astype(np.float32), k)
    def soften(s, v):                        # melt the joins, v voxels
        from scipy.ndimage import gaussian_filter
        # the mirror plane must not be dragged: pad by reflection across x = 0
        i0 = int(round((0-LO[0])/H)); h = s.d[i0:]; h = np.concatenate([h[24:0:-1], h], 0)
        s.d[i0:] = gaussian_filter(h, v, mode="nearest")[24:]; return s
    def join(s, o, k): s.d = smin(s.d, o.d, k)

def smin(a, b, k):
    if k <= 0: return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * h * k / 6

def cone(a, b, ra, rb):                      # a round-ended taper
    a, b = A(a, float), A(b, float); ab = b - a; L2 = ab @ ab
    def fn(P):
        t = np.clip(((P[0]-a[0])*ab[0] + (P[1]-a[1])*ab[1] + (P[2]-a[2])*ab[2]) / L2, 0, 1)
        return np.sqrt((P[0]-a[0]-t*ab[0])**2 + (P[1]-a[1]-t*ab[1])**2 + (P[2]-a[2]-t*ab[2])**2) - (ra + (rb-ra)*t)
    r = max(ra, rb); return fn, np.minimum(a, b) - r, np.maximum(a, b) + r

def ell(c, r, R=None):                       # an ellipsoid, R's rows its axes
    c, r = A(c, float), A(r, float); R = np.eye(3) if R is None else A(R, float)
    def fn(P):
        q = [(P[0]-c[0])*R[i][0] + (P[1]-c[1])*R[i][1] + (P[2]-c[2])*R[i][2] for i in range(3)]
        k0 = np.sqrt(sum((q[i]/r[i])**2 for i in range(3))); k1 = np.sqrt(sum((q[i]/r[i]**2)**2 for i in range(3)))
        return np.where(k0 < .4, (k0 - 1) * r.min(), k0 * (k0 - 1) / np.maximum(k1, 1e-6))   # solid to the middle
    e = np.sqrt((R**2 * (r[:, None]**2)).sum(0)); return fn, c - e, c + e

def loft(rows, p=2.3):                       # z, cx, half width, f front, f back
    R = A(sorted(rows), float); z = R[:, 0]
    from scipy.interpolate import PchipInterpolator as S
    c = [S(z, R[:, i]) for i in range(1, 5)]
    def fn(P):
        zz = np.clip(P[2], z[0], z[-1]); cx, hw, ff, fb = [g(zz).astype(np.float32) for g in c]
        cf = (ff+fb)/2; hd = (ff-fb)/2; m = np.minimum(hw, hd)
        d = ((np.abs((P[0]-cx)/hw)**p + np.abs((P[1]-cf)/hd)**p)**(1/p) - 1) * m
        o = np.maximum(np.abs(P[2] - (z[0]+z[-1])/2) - (z[-1]-z[0])/2, 0)
        return np.where(o > 0, np.sqrt(np.maximum(d, 0)**2 + o*o), d)
    w = R[:, 1] + R[:, 2]
    return fn, (min(R[:,1]-R[:,2]), R[:,4].min(), z[0]), (w.max(), R[:,3].max(), z[-1])

def frame(n, u):                             # axes: across, along u, out n
    u = A(u, float); u /= np.linalg.norm(u); n = A(n, float); n -= u*(n@u); n /= np.linalg.norm(n)
    return A([np.cross(u, n), u, n])

# ---------------------------------------------------------------- the bones
J = dict(
    pelvis=(0,-.08,1.12), spine_01=(0,-.08,1.28), spine_02=(0,-.07,1.54), spine_03=(0,-.07,1.80), neck_01=(0,-.05,2.12),
    Head=(0,.06,2.22), head_leaf=(0,.10,2.56),
    clavicle_l=(.07,-.10,2.08), upperarm_l=(.53,-.17,1.98), lowerarm_l=(.70,-.27,1.48), hand_l=(.725,-.03,.98),
    thigh_l=(.25,-.07,1.06), calf_l=(.325,-.04,.62), foot_l=(.33,-.15,.17), ball_l=(.40,.17,.06), ball_leaf_l=(.45,.34,.04))
FING = {
 "index": [(.750,.146,.80),(.768,.170,.675),(.752,.178,.585),(.722,.178,.518)],
 "middle":[(.768,.032,.79),(.788,.038,.655),(.770,.042,.552),(.734,.042,.480)],
 "ring":  [(.765,-.080,.79),(.784,-.090,.665),(.766,-.092,.566),(.730,-.090,.496)],
 "pinky": [(.745,-.186,.82),(.760,-.208,.712),(.742,-.214,.630),(.710,-.210,.568)],
 "thumb": [(.672,.105,.955),(.612,.205,.860),(.588,.228,.765),(.570,.226,.690)]}
FR = {"index":(.054,.050,.048,.043),"middle":(.055,.051,.049,.044),"ring":(.054,.050,.048,.043),"pinky":(.048,.045,.043,.038),"thumb":(.072,.062,.056,.048)}
TOES = [((.325,.17,.085),(.375,.335,.058),.068,.060),((.40,.17,.075),(.468,.325,.045),.050,.041),((.455,.15,.068),(.532,.290,.041),.045,.037),
        ((.495,.12,.060),(.582,.240,.038),.042,.034),((.525,.08,.055),(.615,.175,.035),.040,.031)]

NAILS = []
def nail(F, tip, u, n, w, l, r):
    """A plate let into the end of a digit, standing a few millimetres proud."""
    R = frame(n, u); c = A(tip) + R[2]*(r*.80); NAILS.append(np.r_[c, R.ravel(), w, l, r*.30])
    F.add(ell(c, (w, l, r*.30), R), .002)

def hand():
    F = Field()
    for n, P in FING.items():
        g = Field(); R = FR[n]; out = A((1,0,0)) if n != "thumb" else A((.55,.8,0))
        for i in range(3): g.add(cone(P[i], P[i+1], R[i], R[i+1]), .02)
        for i in (0, 1, 2):                 # knuckles stand up on the back
            if n == "thumb" and i == 0: continue
            g.add(ell(A(P[i]) + out*R[i]*(.22 if i else .26), A((.90,.93,.72))*R[i]), .02)
        g.add(ell(A(P[3]) - out*R[3]*.10, A((1.04,1.05,1.05))*R[3]), .015)   # the pad
        u = A(P[3]) - A(P[2]); u /= np.linalg.norm(u); o = out - u*(out@u); o /= np.linalg.norm(o)
        g.soften(1.6); nail(g, A(P[3]) + u*R[3]*.12, u, o, R[3]*.74, R[3]*.80, R[3])
        F.join(g, .005)
    p = Field()
    p.add(ell((.748,-.02,.875), (.080,.205,.140)), .0)
    p.add(cone((.750,.090,.88),(.750,-.14,.88),.070,.064), .05)
    p.add(ell((.665,.105,.90), (.070,.090,.115)), .05)   # ball of the thumb
    p.add(ell((.705,-.12,.875), (.060,.070,.100)), .05)  # heel of the hand
    p.add(cone(J["hand_l"], (.745,-.01,.90), .140, .10), .08)
    for n in ("index","middle","ring","pinky"):          # the bones on the back
        p.add(cone((.795, .02+.55*(FING[n][0][1]-.02), .94), A(FING[n][0])+A((.024,0,.01)), .024, .034), .05)
    p.soften(2); F.join(p, .026)
    return F

def arm():
    F = Field(); s, e, w = J["upperarm_l"], J["lowerarm_l"], J["hand_l"]
    F.add(ell((.47,-.17,1.92), (.225,.255,.250)))                       # shoulder, sloping
    F.add(cone((.51,-.18,1.86), e, .195, .165), .10)
    F.add(ell((.57,-.09,1.74), (.135,.150,.20)), .10)                   # upper arm front
    F.add(ell((.60,-.30,1.70), (.140,.145,.22)), .10)                   # and back
    F.add(ell((.71,-.395,1.49), (.085,.090,.090)), .05)                 # the elbow
    F.add(cone(e, (.715,-.14,1.22), .185, .185), .10)
    F.add(ell((.725,-.19,1.32), (.185,.215,.24)), .10)                  # the great forearm
    F.add(cone((.715,-.14,1.22), w, .185, .155), .10)
    F.add(ell((.815,-.10,1.06), (.055,.060,.055)), .06)                 # wrist bone
    return F

def leg():
    F = Field(); h, k, a = J["thigh_l"], J["calf_l"], J["foot_l"]
    F.add(cone((.275,-.08,1.02), k, .245, .180))
    F.add(ell((.32,.03,.88), (.185,.175,.22)), .08)                     # front of the thigh
    F.add(ell((.340,.105,.610), (.125,.095,.125)), .06)                 # kneecap
    F.add(ell((.340,-.16,.42), (.172,.165,.19)), .06)                   # calf
    F.add(cone(k, a, .170, .142), .08)
    F.add(ell((.33,-.10,.27), (.160,.175,.12)), .07)
    return F

def foot():
    F = Field()
    F.add(ell((.325,-.235,.10), (.128,.135,.125)))                      # heel
    F.add(cone((.33,-.11,.19), (.395,.10,.105), .150, .105), .07)
    F.add(ell((.415,.09,.055), (.185,.155,.085), frame((0,0,1),(.22,1,0))), .06)   # the broad ball
    F.add(ell((.44,-.07,.06), (.115,.20,.075)), .06)                    # outer edge
    F.add(ell((.33,-.02,.07), (.115,.20,.085)), .06)
    F.add(ell((.200,-.15,.175), (.040,.055,.05)), .06); F.add(ell((.446,-.17,.17), (.036,.050,.045)), .07)   # ankles
    F.soften(4)
    for a, b, ra, rb in TOES:
        g = Field(); a, b = A(a), A(b); u = (b-a)/np.linalg.norm(b-a); m = a + (b-a)*.60 + A((0,0,rb*.45))
        g.add(cone(a, m, ra*.85, rb*.92)); g.add(cone(m, b, rb*.95, rb), .015)
        g.add(ell(b, (rb*1.08, rb*1.12, rb*1.0), frame((0,0,1), (u[0],u[1],0))), .012)
        g.soften(1.2); uf = A((u[0],u[1],-.35)); nail(g, b + A((0,0,-.004)) + u*rb*.25, uf, (u[0]*.45,u[1]*.45,1), rb*.76, rb*.66, rb)
        F.join(g, .007 if ra < .06 else .009)
    F.d = np.maximum(F.d, -(AX[2][None,None,:] - .002))                 # flat to the ground
    return F

def torso():
    F = Field()
    F.add(loft([(.92,0,.30,.12,-.34),(1.02,0,.42,.24,-.39),(1.18,0,.470,.33,-.42),(1.36,0,.475,.36,-.41),(1.52,0,.44,.375,-.41),
                (1.70,0,.42,.345,-.44),(1.88,0,.43,.305,-.49),(2.04,0,.42,.24,-.51),(2.18,0,.36,.18,-.47),(2.32,0,.25,.13,-.36)]))
    F.add(ell((0,.080,1.265), (.425,.360,.290)), .05)                   # belly, hanging over
    F.add(ell((0,.12,1.13), (.32,.260,.165)), .08)
    F.add(ell((.20,.165,1.80), (.215,.145,.150)), .045)                 # chest, sagging
    F.add(ell((.30,.02,1.46), (.185,.30,.11)), .07)                     # a roll round the side
    F.add(ell((.20,-.25,1.06), (.240,.20,.225)), .07)                   # rump
    F.add(cone((.05,-.20,2.22), (.40,-.18,2.00), .215, .195), .12)      # shoulders sloping from the neck
    F.add(cone((0,-.29,2.13), (0,-.075,2.37), .235, .200), .12)            # the hump up to the skull
    F.add(cone((0,-.05,2.18), (0,.12,2.20), .215, .175), .10)           # neck
    F.add(cone((.10,.0,2.10), (.10,.17,2.10), .14, .11), .08)
    return F

def cap(c, r, zcut, up, tilt=0.0):           # half a ball: an eyelid
    fn0, lo, hi = ell(c, r)
    def fn(P):
        pl = (zcut + tilt*(P[0]-c[0])) - P[2]
        return np.maximum(fn0(P), pl if up else -pl)
    return fn, lo, hi

def path(F, pts, r, k, cut=False):
    for i in range(len(pts)-1): (F.cut if cut else F.add)(cone(pts[i], pts[i+1], r[i], r[i+1]), k)

def head():
    F = Field()
    F.add(ell((0,.085,2.365), (.200,.240,.240)))                        # skull
    F.add(loft([(2.045,0,.110,.275,.0),(2.10,0,.165,.300,-.05),(2.20,0,.195,.310,-.08),(2.30,0,.198,.300,-.08),(2.40,0,.190,.300,-.08),(2.47,0,.16,.27,-.05)]), .06)
    F.add(ell((.125,.190,2.120), (.080,.125,.085)), .06)                # jowls
    F.add(ell((.115,.235,2.275), (.070,.075,.055)), .05)                # cheeks
    F.add(ell((0,.283,2.180), (.128,.075,.064)), .05)                   # muzzle
    F.add(ell((0,.300,2.085), (.090,.058,.050)), .035)                  # chin
    F.add(cone((.028,.322,2.402), (.112,.296,2.424), .040, .046), .038)  # brow, low and heavy
    F.add(cone((.112,.292,2.424), (.172,.215,2.384), .038, .027), .045)
    F.add(ell((.060,.318,2.446), (.030,.022,.018)), .02); F.add(ell((.118,.284,2.462), (.032,.024,.018)), .02)  # its lumps
    F.cut(ell((.086,.332,2.366), (.052,.046,.024)), .022)               # sockets
    F.add(cone((0,.294,2.420), (0,.330,2.312), .029, .037), .026)        # nose
    F.soften(2.2)
    F.add(ell((0,.342,2.276), (.047,.047,.054)), .020)
    F.add(ell((.043,.314,2.270), (.026,.034,.028)), .010)
    F.cut(ell((.026,.343,2.232), (.013,.016,.012)), .008)
    F.cut(cone((.012,.362,2.440), (.018,.362,2.396), .006, .006), .014) # frown
    path(F, [(.064,.352,2.300),(.106,.336,2.240),(.156,.288,2.150)], (.009,.011,.007), .022, True)  # from nose to jowl
    path(F, [(0,.346,2.203),(.055,.336,2.204),(.100,.304,2.194),(.130,.272,2.166)], (.013,.014,.012,.008), .020)   # lips
    path(F, [(0,.348,2.169),(.055,.338,2.169),(.100,.304,2.160),(.126,.272,2.142)], (.017,.018,.014,.008), .020)
    F.soften(1.0)
    path(F, [(0,.370,2.187),(.055,.360,2.188),(.103,.324,2.174),(.142,.280,2.126)], (.008,.008,.008,.006), .010, True)
    path(F, [(.052,.322,2.342),(.088,.312,2.330),(.128,.280,2.336)], (.006,.009,.006), .024)   # bags
    path(F, [(.050,.336,2.322),(.090,.326,2.308),(.136,.290,2.314)], (.003,.004,.003), .016, True)
    F.soften(.8)
    c = (.086,.268,2.371)
    F.add(ell(c, (.037,.037,.037)), .003)                               # the eye
    F.cut(cone((.083,.304,2.371),(.083,.33,2.371),.011,.011), .003)     # where he is looking
    F.add(cap(c, (.0445,.0445,.043), 2.382, True, -.22), .004)          # lids
    F.add(cap(c, (.0435,.0435,.043), 2.357, False, -.04), .004)
    return F

def ears():
    F = Field(); 
    n = A((.22,.85,.10)); u = A((.70,-.10,.72)); R = frame(n, u)
    c = A((.244,.060,2.352))
    F.add(ell(c, (.058,.084,.028), R)); F.add(cone(c + R[1]*.050, c + R[1]*.112, .030, .010), .022)
    F.add(ell(c - R[1]*.060 - A((.012,0,0)), (.034,.040,.024), R), .03)                    # lobe
    F.cut(ell(c + R[2]*.024 + R[1]*.010, (.041,.068,.026), R), .008)
    F.add(cone((.17,.045,2.35), (.215,.055,2.35), .04, .03), .03)
    return F

def build():
    from concurrent.futures import ThreadPoolExecutor as TP
    with TP(4) as ex:
        t, a, l, f, hn, hd, er = [r.result() for r in [ex.submit(torso), ex.submit(arm), ex.submit(leg), ex.submit(foot), ex.submit(hand), ex.submit(head), ex.submit(ears)]]
    t.soften(4); a.soften(4); l.soften(3); a.join(hn, .05); l.join(f, .05); hd.join(er, .02)
    B = Field(); B.d = t.d; B.join(l, .035); B.join(hd, .05)
    # the arm melts into the body at the shoulder and is free of it below the armpit
    z = AX[2][None,None,:]; k = np.clip((z-1.60)/.20, 0, 1)*.17 + .004
    h = np.maximum(k - np.abs(B.d - a.d), 0)/k; B.d = np.minimum(B.d, a.d) - h*h*h*k/6
    return dict(B=B.d, t=t.d, a=a.d, l=l.d, hd=hd.d)

def skin(d):
    i0 = int(round((0-LO[0])/H)); half = d[i0:]; full = np.concatenate([half[:0:-1], half], 0) + 1e-6
    V, F, _, _ = measure.marching_cubes(full, 0, spacing=(H,H,H))
    V += A((-H*(half.shape[0]-1), LO[1], LO[2]))
    import scipy.sparse as sp
    from scipy.sparse.csgraph import connected_components as cc
    n = len(V); e = np.vstack([F[:,[0,1]],F[:,[1,2]]]); k, lab = cc(sp.coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(n,n)), False)
    if k > 1:
        big = np.bincount(lab).argmax(); keep = lab == big; ix = np.cumsum(keep)-1; F = ix[F[keep[F[:,0]]]]; V = V[keep]
    e = np.unique(np.sort(np.vstack([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]), 1), axis=0); n = len(V)
    M = sp.coo_matrix((np.ones(2*len(e)), (np.r_[e[:,0],e[:,1]], np.r_[e[:,1],e[:,0]])), (n,n)).tocsr(); dg = np.asarray(M.sum(1))
    for _ in range(3): V = V*.5 + (M@V)/dg*.5                          # take the cutter's slivers out
    return V, F, k

if __name__ == "__main__":
    D = build(); V, F, k = skin(D["B"])
    for n in ("t","a","l","hd"): np.save(sys.argv[2][:-4]+"_"+n+".npy", D[n][::2,::2,::2].astype(np.float16))
    np.save(sys.argv[2][:-4]+"_f.npy", D["B"].astype(np.float16)); np.save(sys.argv[2][:-4]+"_nails.npy", A(NAILS))
    np.savez(sys.argv[2], V=np.c_[V[:,0], -V[:,1], V[:,2]].astype(np.float32), F=F.astype(np.int32))
    print("skin", len(V), "verts", len(F), "tris", k, "pieces", V.min(0).round(3), V.max(0).round(3))
