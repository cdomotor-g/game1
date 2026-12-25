import bpy, numpy as np, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
from scipy import ndimage
from PIL import Image
bpy.ops.wm.open_mainfile(filepath="/tmp/rb/stage_body.blend")
bo=bpy.data.objects["body"]; live=bpy.data.objects["barrow_troll"]
L=np.load("/tmp/rb/live.npz"); D=np.load("/tmp/rb/weld.npz")
co=L["co"].astype(np.float64); tris=L["tris"]; tuv=L["tuv"]
C=D["C"]; T=D["T"]; body=D["body"]
hb=body[T[:,0]]
cnt={c:(C[T]==c).sum(1) for c in ("head","torso","arm_l","arm_r","leg_l","leg_r")}
tcls=np.array(list(cnt))[np.array([cnt[c] for c in cnt]).argmax(0)]
reg=np.load("/tmp/rb/body_reg.npy")
# UVs
import xatlas
me=bo.data
Vb=np.array([v.co[:] for v in me.vertices],np.float32); Fb=np.array([p.vertices[:] for p in me.polygons],np.uint32)
atl=xatlas.Atlas(); atl.add_mesh(Vb,Fb)
po=xatlas.PackOptions(); po.resolution=1024; po.padding=4; po.bilinear=True; po.bruteForce=False
co_=xatlas.ChartOptions(); co_.max_iterations=2
atl.generate(co_,po)
vm,ind,uvs=atl[0]
if not me.uv_layers: me.uv_layers.new(name="UVMap")
ul=me.uv_layers.active.data
for p in me.polygons:
    for j,li in enumerate(p.loop_indices):
        nv=ind[p.index]
        cand=[n for n in nv if vm[n]==me.loops[li].vertex_index][0]
        ul[li].uv=uvs[cand]
print("charts",atl.chart_count,"util",atl.utilization)
me=bo.data; me.calc_loop_triangles()
V=np.array([v.co[:] for v in me.vertices]); FT=np.array([t.vertices[:] for t in me.loop_triangles]); FL=np.array([t.loops[:] for t in me.loop_triangles])
UV=np.array([d.uv[:] for d in me.uv_layers.active.data])[FL]
N=1024
fi=[];bb=[]
for k in range(len(FT)):
    p=UV[k]*N
    x0,y0=np.floor(p.min(0)).astype(int); x1,y1=np.ceil(p.max(0)).astype(int)
    xs,ys=np.meshgrid(np.arange(max(x0,0),min(x1,N-1)+1)+0.5,np.arange(max(y0,0),min(y1,N-1)+1)+0.5)
    q=np.c_[xs.ravel(),ys.ravel()]
    a,b,c=p; v0=b-a; v1=c-a; den=v0[0]*v1[1]-v1[0]*v0[1]
    if abs(den)<1e-12: continue
    w1=((q[:,0]-a[0])*v1[1]-v1[0]*(q[:,1]-a[1]))/den; w2=(v0[0]*(q[:,1]-a[1])-(q[:,0]-a[0])*v0[1])/den; w0=1-w1-w2
    e=-0.6/np.sqrt(abs(den))
    ok=(w0>=e)&(w1>=e)&(w2>=e)
    if ok.any(): fi.append(np.c_[np.full(ok.sum(),k),q[ok],w0[ok],w1[ok],w2[ok]])
A=np.concatenate(fi); k=A[:,0].astype(int); px=A[:,1:3]; bw=A[:,3:6]
P=(V[FT[k]]*bw[:,:,None]).sum(1)
treg=np.array([max(set(r),key=list(r).count) for r in reg[FT]])
treg_k=treg[k]
atlas=np.asarray(Image.open("/tmp/rb/troll_atlas.png").convert("RGB")).astype(np.float32)/255
H,Wd=atlas.shape[:2]
col=np.zeros((len(P),3)); DIST=np.zeros(len(P)); TI=np.zeros(len(P),int)

use={"torso":("torso","head"),"arm_l":("arm_l",),"arm_r":("arm_r",),"leg_l":("leg_l",),"leg_r":("leg_r",)}
for r,cl in use.items():
    sel=np.where(treg_k==r)[0]
    lt=np.where(hb&np.isin(tcls,cl))[0]
    bvh=BVHTree.FromPolygons([tuple(x) for x in co],[tuple(t) for t in tris[lt]])
    loc=np.zeros((len(sel),3)); ti=np.zeros(len(sel),int)
    for j,i in enumerate(sel):
        l,n_,idx,d=bvh.find_nearest(Vector(P[i])); loc[j]=l; ti[j]=lt[idx]
    a=co[tris[ti,0]];b=co[tris[ti,1]];c=co[tris[ti,2]]
    v0=b-a;v1=c-a;v2=loc-a
    d00=(v0*v0).sum(1);d01=(v0*v1).sum(1);d11=(v1*v1).sum(1);d20=(v2*v0).sum(1);d21=(v2*v1).sum(1)
    den=np.maximum(d00*d11-d01*d01,1e-14); w1=(d11*d20-d01*d21)/den; w2=(d00*d21-d01*d20)/den; w0=1-w1-w2
    uv=(tuv[ti]*np.c_[w0,w1,w2][:,:,None]).sum(1)
    x=np.clip(uv[:,0]*Wd,0,Wd-1.001); y=np.clip((1-uv[:,1])*H,0,H-1.001)
    x0=x.astype(int);y0=y.astype(int);fx=(x-x0)[:,None];fy=(y-y0)[:,None]
    col[sel]=(atlas[y0,x0]*(1-fx)*(1-fy)+atlas[y0,x0+1]*fx*(1-fy)+atlas[y0+1,x0]*(1-fx)*fy+atlas[y0+1,x0+1]*fx*fy)
    DIST[sel]=np.linalg.norm(loc-P[sel],axis=1); TI[sel]=ti
    print(r,len(sel),len(lt))

# --- quality blend: smeared or far texels take low-freq colour x swatch detail
e1=tuv[:,1]-tuv[:,0]; e2=tuv[:,2]-tuv[:,0]; ua=np.abs(e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0])*1024*1024/2
wa=np.linalg.norm(np.cross(co[tris[:,1]]-co[tris[:,0]],co[tris[:,2]]-co[tris[:,0]]),axis=1)/2
dens=np.sqrt(ua/np.maximum(wa,1e-9))   # texels per metre
dn=dens[TI]
print("density p10 p50 p90",np.percentile(dn,[10,50,90]).round(0))
ON=np.cross(co[tris[:,1]]-co[tris[:,0]],co[tris[:,2]]-co[tris[:,0]]); ON/=np.linalg.norm(ON,axis=1,keepdims=True)+1e-12
FN0=np.cross(V[FT[:,1]]-V[FT[:,0]],V[FT[:,2]]-V[FT[:,0]]); FN0/=np.linalg.norm(FN0,axis=1,keepdims=True)+1e-12
dot=(ON[TI]*FN0[k]).sum(1)
print("dist p50 p90",np.percentile(DIST,[50,90]).round(3),"dot<0 share",(dot<0).mean().round(3))
q=np.clip(1-(DIST-0.012)/0.03,0,1)*np.clip((dot-0.1)/0.5,0,1)
print("quality mean",q.mean().round(3),"share<0.5",(q<0.5).mean().round(3))
vs=0.04; g0=P.min(0)-0.2; gi=((P-g0)/vs).astype(int); gs=gi.max(0)+3
acc=np.zeros(tuple(gs)+(3,)); wt=np.zeros(tuple(gs))
np.add.at(acc,tuple(gi.T),col*q[:,None]+1e-4*col); np.add.at(wt,tuple(gi.T),q+1e-4)
for c in range(3): acc[...,c]=ndimage.gaussian_filter(acc[...,c],2.0)
wt=ndimage.gaussian_filter(wt,2.0); low=acc[tuple(gi.T)]/wt[tuple(gi.T)][:,None]
sw=np.asarray(Image.open("/home/user/game1/docs/art/swatches/troll-skin.png").convert("RGB")).astype(np.float32)/255
det=sw/sw.reshape(-1,3).mean(0)
FN=np.cross(V[FT[:,1]]-V[FT[:,0]],V[FT[:,2]]-V[FT[:,0]]); FN/=np.linalg.norm(FN,axis=1,keepdims=True)+1e-12
n=np.abs(FN[k])**4; n/=n.sum(1,keepdims=True)
S=sw.shape[0]; tile=0.45
def samp(a,b): 
    x=((a/tile)%1*S).astype(int)%S; y=((b/tile)%1*S).astype(int)%S; return det[y,x]
D3=samp(P[:,1],P[:,2])*n[:,0:1]+samp(P[:,0],P[:,2])*n[:,1:2]+samp(P[:,0],P[:,1])*n[:,2:3]
# keep the live detail where good; elsewhere low x swatch detail
col=col*q[:,None]+np.clip(low*D3,0,1)*(1-q[:,None])

img=np.zeros((N,N,3)); got=np.zeros((N,N),bool)
ix=np.clip(px[:,0].astype(int),0,N-1); iy=np.clip(N-1-px[:,1].astype(int),0,N-1)
img[iy,ix]=col; got[iy,ix]=True
for _ in range(12):   # dilate the islands outwards
    if got.all(): break
    acc=np.zeros_like(img); n=np.zeros((N,N))
    for dy,dx in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,-1),(1,-1),(-1,1)):
        acc+=np.roll(np.roll(img*got[...,None],dy,0),dx,1); n+=np.roll(np.roll(got,dy,0),dx,1)
    new=(~got)&(n>0); img[new]=acc[new]/n[new][:,None]; got|=new
img[~got]=img[got].mean(0)
Image.fromarray((np.clip(img,0,1)*255).astype(np.uint8)).save("/tmp/rb/body_atlas.png")
Image.fromarray((np.clip(img,0,1)*255).astype(np.uint8)).save("/tmp/rb/body_atlas.jpg",quality=80)
bpy.ops.wm.save_as_mainfile(filepath="/tmp/rb/stage_uv.blend")
print("OK",got.mean())
