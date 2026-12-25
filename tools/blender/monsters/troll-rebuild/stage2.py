import numpy as np, sys
sys.argv=["x"]
import sdf
from scipy.spatial import cKDTree
M=np.load("/tmp/rb/mc.npz"); v=M["v"].astype(np.float64); f=M["f"]
def regions(p):
    d,o,arm,leg,tor=sdf.body_sdf(p,True)
    R={"torso":tor}
    for s_ in "lr": R["arm_"+s_]=arm[s_]; R["leg_"+s_]=leg[s_]
    names=list(R); A=np.array([R[k] for k in names])
    return names,A,o
names,A,o=regions(v)
reg=np.array(names)[A.argmin(0)]
# normals
fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
vn=np.zeros_like(v); [np.add.at(vn,f[:,k],fn) for k in range(3)]
vn/=np.linalg.norm(vn,axis=1,keepdims=True)+1e-12
S=sdf.S; SC=sdf.SC
cmap={"head":"torso"}
SCr=np.array([cmap.get(c,c) for c in SC])
off=np.zeros(len(v))
for r in names:
    m=reg==r; ms=SCr==r
    if not m.any() or not ms.any(): continue
    tree=cKDTree(S[ms]); d,i=tree.query(v[m],k=6)
    tgt=S[ms][i]                       # 6 nearest, project offsets on the normal
    dl=((tgt-v[m][:,None,:])*vn[m][:,None,:]).sum(2)
    lat=np.linalg.norm((tgt-v[m][:,None,:])-dl[...,None]*vn[m][:,None,:],axis=2)
    w=np.exp(-(lat/0.012)**2)*(np.abs(dl)<0.045)
    o_=(w*dl).sum(1)/np.maximum(w.sum(1),1e-9); cover=np.clip(w.sum(1)/1.5,0,1)
    off[m]=np.clip(o_,-0.035,0.012)*cover
    if r=="torso":   # where the nearest of his surface is the head shell, sink under it instead
        hd=SC[ms][i[:,0]]=="head"; idx=np.where(m)[0][hd]; off[idx]=np.minimum(dl[hd].mean(1),0)-0.012
# smooth the offsets over the mesh, then move
ed=np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]
deg=np.bincount(ed.ravel(),minlength=len(v)).astype(float)
for _ in range(4):
    acc=np.zeros(len(v)); np.add.at(acc,ed[:,0],off[ed[:,1]]); np.add.at(acc,ed[:,1],off[ed[:,0]])
    off=0.5*off+0.5*acc/np.maximum(deg,1)
v2=v+vn*off[:,None]
print("snap offset mm: mean %.1f  p5 %.1f p95 %.1f"%(off.mean()*1000,np.percentile(off,5)*1000,np.percentile(off,95)*1000))
cols={"torso":(0.75,0.7,0.6),"arm_l":(0.8,0.4,0.4),"arm_r":(0.4,0.4,0.8),"leg_l":(0.4,0.75,0.4),"leg_r":(0.75,0.75,0.3)}
c=np.array([cols[r] for r in reg])
np.savez("/tmp/rb/mc_s.npz",v=v2,f=f,c=c,reg=reg)
