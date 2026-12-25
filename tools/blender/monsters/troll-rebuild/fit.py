import numpy as np, time
from skimage import measure
D=np.load("/tmp/rb/live.npz")
co=D["co"]; W=D["W"]; G=list(D["G"]); tris=D["tris"]; mat=D["mat"]
bones=list(D["bones"]); bh=D["bh"]; bt=D["bt"]
B=lambda n:(bh[bones.index(n)],bt[bones.index(n)])
# weld
key=np.round(co/1e-5).astype(np.int64)
_,inv,first=np.unique(key,axis=0,return_inverse=True,return_index=True)[0:0] or (None,None,None)
u,first,inv=np.unique(key,axis=0,return_index=True,return_inverse=True)
inv=inv.ravel(); P=co[first]; WW=W[first]; T=inv[tris]
dom=np.array(G)[WW.argmax(1)]
# components
n=len(P); par=np.arange(n)
def f(i):
    while par[i]!=i: par[i]=par[par[i]]; i=par[i]
    return i
for a,b,c in T:
    for x,y in((a,b),(b,c)):
        rx,ry=f(x),f(y)
        if rx!=ry: par[rx]=ry
lab=np.array([f(i) for i in range(n)])
ids,cnt=np.unique(lab,return_counts=True); main=ids[cnt.argmax()]
body=(lab==main)
def cls(name):
    if name in("Head",): return "head"
    if name.endswith("_l") and (name.startswith(("upperarm","lowerarm","hand","index","middle","ring","pinky","thumb"))): return "arm_l"
    if name.endswith("_r") and (name.startswith(("upperarm","lowerarm","hand","index","middle","ring","pinky","thumb"))): return "arm_r"
    if name.startswith(("thigh","calf","foot","ball")): return "leg_"+name[-1]
    return "torso"
C=np.array([cls(d) for d in dom])
np.savez("/tmp/rb/weld.npz",P=P,WW=WW,T=T,lab=lab,body=body,C=C,dom=dom,mat=mat,inv=inv)
for c in np.unique(C[body]): 
    m=body&(C==c); print(c,m.sum(),P[m].min(0).round(2),P[m].max(0).round(2))
