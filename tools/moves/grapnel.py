"""The pirates' grapnel and the coil of line it is thrown on, in metres, as vertex colours only: bake.py puts them in the moves' file.

Age: established. Thrown at ships for ten years. The iron is dull and dark, rust sits in the crown and round the ring where
the wet stays, and only the points are bright, from biting rails. The line is sun-bleached hemp, dark with tar at the splice.
The wear is in the colours, not the shape (the weathering guide).

The hook's own axes: the crown, where the four flukes meet, is at 0, and the ring the line is spliced to is up +z."""
import numpy as np
SHANK,REACH,RING=.30,.135,.026   # crown to ring; how far a point stands out from the shank; the ring's own size
IRON,RUST,BRIGHT=np.array([.150,.140,.135]),np.array([.300,.135,.055]),np.array([.560,.560,.545])
HEMP,DARK,TAR=np.array([.520,.420,.270]),np.array([.330,.250,.150]),np.array([.085,.060,.042])
def unit(v): return v/(np.linalg.norm(v)+1e-12)
class Tri:
    def __init__(s): s.p=[]; s.n=[]; s.c=[]
    def tube(s,pts,r,tint,m=8,flat=None,closed=False,seed=0):
        """a round bar along pts; `flat` thins it across one direction, `tint(a, k)` is the colour at a of its length, k of its girth"""
        pts=np.asarray(pts,float); n=len(pts); r=np.broadcast_to(r,(n,)); rg=np.random.default_rng(seed); u=None; ring=[]; nor=[]; col=[]
        for a in range(n):
            b,e=(pts[a-1],pts[(a+1)%n]) if closed else (pts[max(a-1,0)],pts[min(a+1,n-1)]); d=unit(e-b)
            u=unit(np.cross(d,[.31,.93,.17])) if u is None else unit(u-d*(u@d)); v=np.cross(d,u); t=np.linspace(0,2*np.pi,m,endpoint=False); o=np.cos(t)[:,None]*u+np.sin(t)[:,None]*v
            q=o*r[a]
            if flat is not None: w=np.asarray(flat[0],float); q=q-np.outer(q@w,w)*(1-flat[1][a])
            ring.append(pts[a]+q); nor.append(o); col.append([np.clip(tint(a/max(1,n-1),k/m)*(1+rg.uniform(-.13,.13)),0,1) for k in range(m)])
        for a in range(n if closed else n-1):
            b=(a+1)%n
            for k in range(m):
                l=(k+1)%m
                for x in((a,k),(b,k),(b,l),(a,k),(b,l),(a,l)): s.p.append(ring[x[0]][x[1]]); s.n.append(nor[x[0]][x[1]]); s.c.append(col[x[0]][x[1]])
    def out(s): return np.array(s.p),np.array(s.n),np.array(s.c)
def hook():
    T=Tri(); mixc=lambda a,b,f:a+(b-a)*np.clip(f,0,1)
    T.tube([(0,0,z) for z in np.linspace(-.02,SHANK,9)],np.interp(np.linspace(0,1,9),[0,.12,.9,1],[.019,.0145,.012,.015]),lambda a,k:mixc(mixc(RUST,IRON,a/.22),RUST,(a-.86)/.14*.8),m=8,seed=1)
    for q in range(4):
        c,s=np.cos(np.pi/2*q),np.sin(np.pi/2*q); f=np.linspace(0,1,12); th=np.radians(-90+178*f); R=REACH*.52
        x=R+R*np.sin(th)*1.0; z=-R*np.cos(th)*1.05+.055*np.clip((f-.8)/.2,0,1)**1.3; x=x*REACH/x[-1]
        r=np.interp(f,[0,.7,.84,.93,1],[.0135,.0105,.020,.013,.0012]); w=np.interp(f,[0,.7,.84,1],[1,1,.38,.38])
        T.tube(np.stack([c*x,s*x,z],1),r,lambda a,k:mixc(mixc(RUST,IRON,a/.3),BRIGHT,(a-.80)/.13),m=8,flat=((c,s,0),w),seed=2+q)
    t=np.linspace(0,2*np.pi,16,endpoint=False); T.tube(np.stack([RING*np.cos(t),0*t,SHANK+.018+RING*np.sin(t)],1),.0062,lambda a,k:mixc(IRON,RUST,.55),m=6,closed=True,seed=9)
    # the eye splice: the line's end round the ring and laid back into itself, tarred, with a whipping
    T.tube([(0,0,SHANK+.036),(0,0,SHANK+.06),(0,0,SHANK+.10),(0,0,SHANK+.15)],[.015,.021,.020,.0165],lambda a,k:mixc(TAR,DARK,a),m=8,seed=11)
    return T.out()
def coil():
    """four turns of the line held in the left hand, hanging from the top of the ring they make (0, down is -y)"""
    T=Tri()
    for q in range(5):
        r=.135+.008*((q*7)%3); t=np.linspace(0,2*np.pi,22,endpoint=False); off=(q-2)*.019
        T.tube(np.stack([off+.006*np.sin(3*t+q),-r*1.18+r*1.18*np.cos(t)-.006*q,r*np.sin(t)+.004*np.cos(2*t+q)],1),.0135,lambda a,k,q=q:HEMP*(1-.38*((int(a*44)+int(k*6))%3==0)),m=6,closed=True,seed=20+q)
    return T.out()
