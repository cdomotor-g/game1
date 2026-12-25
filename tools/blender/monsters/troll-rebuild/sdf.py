import numpy as np, time, sys
from skimage import measure
L=np.load("/tmp/rb/live.npz"); D=np.load("/tmp/rb/weld.npz")
bones=list(L["bones"]); bh=L["bh"]; bt=L["bt"]
P=D["P"];T=D["T"];C=D["C"];body=D["body"]
H=lambda n:bh[bones.index(n)].astype(np.float64)
rng=np.random.default_rng(1)
# ---- dense surface samples of the main body with a class per face
TB=T[body[T].all(1)]
fc=[]
for t in TB:
    cs=list(C[t]); fc.append(max(set(cs),key=cs.count))
fc=np.array(fc)
a,b,c=P[TB[:,0]],P[TB[:,1]],P[TB[:,2]]
area=0.5*np.linalg.norm(np.cross(b-a,c-a),axis=1)
N=300000
pick=rng.choice(len(TB),N,p=area/area.sum())
r1=np.sqrt(rng.random(N));r2=rng.random(N)
S=(1-r1)[:,None]*a[pick]+(r1*(1-r2))[:,None]*b[pick]+(r1*r2)[:,None]*c[pick]
SC=fc[pick]
def perp(ax):
    ref=np.array([0,-1,0.]) if abs(ax[1])<0.9 else np.array([1,0,0.])
    u=ref-ax*ref.dot(ax); u/=np.linalg.norm(u); v=np.cross(ax,u); return u,v
NT,NA=24,32
def fill(R):
    R=R.copy()
    for i in range(R.shape[0]):
        row=R[i]; ok=~np.isnan(row)
        if ok.sum()>=3:
            idx=np.arange(len(row)); x=idx[ok]
            R[i]=np.interp(idx,np.r_[x-len(row),x,x+len(row)],np.r_[row[ok],row[ok],row[ok]])
    for j in range(R.shape[1]):
        col=R[:,j]; ok=~np.isnan(col)
        if ok.any(): R[:,j]=np.interp(np.arange(len(col)),np.where(ok)[0],col[ok])
    # smooth
    for _ in range(2):
        R=0.5*R+0.25*(np.roll(R,1,1)+np.roll(R,-1,1))
        R[1:-1]=0.5*R[1:-1]+0.25*(R[:-2]+R[2:])
    return R
class Seg:
    def __init__(s,name,h,t,pts,t0=-0.1,t1=1.1,cap=1.2,shrink=0.0):
        s.name=name;s.h=h;s.ax=t-h;s.L=np.linalg.norm(s.ax);s.ax/=s.L;s.u,s.v=perp(s.ax);s.t0,s.t1=t0,t1
        d=pts-h; tt=d@s.ax/s.L; rad=d-np.outer(d@s.ax,s.ax); r=np.linalg.norm(rad,axis=1)
        ang=np.arctan2(rad@s.v,rad@s.u)
        ti=np.floor((tt-t0)/(t1-t0)*NT).astype(int); ai=np.floor((ang+np.pi)/(2*np.pi)*NA).astype(int)%NA
        R=np.full((NT,NA),np.nan)
        m=(ti>=0)&(ti<NT)
        for i in range(NT):
            mi=m&(ti==i)
            if mi.sum()<4: continue
            med=np.median(r[mi])
            for j in range(NA):
                mj=mi&(ai==j)
                if mj.sum()>=3: R[i,j]=min(np.percentile(r[mj],90),med*cap)
        s.R=fill(R)-shrink; s.n=m.sum()
    def bins(s,p):
        q=p-s.h; tt=q@s.ax/s.L; ttc=np.clip(tt,s.t0,s.t1)
        rad=q-np.outer(ttc*s.L,s.ax); ang=np.arctan2(rad@s.v,rad@s.u)
        ti=np.clip(((ttc-s.t0)/(s.t1-s.t0)*NT).astype(int),0,NT-1); ai=((ang+np.pi)/(2*np.pi)*NA).astype(int)%NA
        return ti,ai,tt
    def d(s,p):
        q=p-s.h; tt=q@s.ax/s.L; ttc=np.clip(tt,s.t0,s.t1)
        rad=q-np.outer(ttc*s.L,s.ax); r=np.linalg.norm(rad,axis=1)
        ang=np.arctan2(rad@s.v,rad@s.u)
        x=(ttc-s.t0)/(s.t1-s.t0)*NT-0.5; y=(ang+np.pi)/(2*np.pi)*NA-0.5
        x0=np.clip(np.floor(x),0,NT-1).astype(int);x1=np.clip(x0+1,0,NT-1);fx=np.clip(x-x0,0,1)
        y0=np.floor(y).astype(int);fy=y-y0;y1=(y0+1)%NA;y0%=NA
        R=(s.R[x0,y0]*(1-fx)*(1-fy)+s.R[x1,y0]*fx*(1-fy)+s.R[x0,y1]*(1-fx)*fy+s.R[x1,y1]*fx*fy)
        return r-R
def assign(chain,cl):
    m=SC==cl; pts=S[m]; dd=[]
    for (h,t) in chain:
        ab=t-h; tt=np.clip((pts-h)@ab/ab.dot(ab),0,1); dd.append(np.linalg.norm(pts-(h+np.outer(tt,ab)),axis=1))
    k=np.argmin(np.array(dd),0); return [pts[k==i] for i in range(len(chain))]
segs={}
for s in "lr":
    ua,la,ha=H("upperarm_"+s),H("lowerarm_"+s),H("hand_"+s)
    hm=S[SC=="arm_"+s]; dirh=(ha-la)/np.linalg.norm(ha-la)
    hl=np.percentile((hm-ha)@dirh,99.5)
    he=ha+dirh*max(hl,0.15)
    parts=assign([(ua,la),(la,ha),(ha,he)],"arm_"+s)
    segs["upperarm_"+s]=Seg("upperarm_"+s,ua,la,parts[0],-0.2,1.05)
    segs["lowerarm_"+s]=Seg("lowerarm_"+s,la,ha,parts[1],-0.05,1.05)
    segs["hand_"+s]=Seg("hand_"+s,ha,he,parts[2],-0.05,1.0); hR=segs["hand_"+s].R; hR[:]=np.maximum(hR,0.72*hR.max(0,keepdims=True)*np.linspace(1,0.85,NT)[:,None])
    th,ca,fo,ba=H("thigh_"+s),H("calf_"+s),H("foot_"+s),H("ball_"+s)
    bl=bt[bones.index("ball_"+s)].astype(float)
    parts=assign([(th,ca),(ca,fo),(fo,ba),(ba,bl)],"leg_"+s)
    segs["thigh_"+s]=Seg("thigh_"+s,th,ca,parts[0],-0.15,1.05)
    segs["calf_"+s]=Seg("calf_"+s,ca,fo,parts[1],-0.05,1.05)
    segs["foot_"+s]=Seg("foot_"+s,fo,ba,parts[2],-0.2,1.05)
    segs["ball_"+s]=Seg("ball_"+s,ba,bl,parts[3],-0.05,1.1)
# torso: star around vertical axis through pelvis..neck
pel,nek=H("pelvis"),H("neck_01")
m=SC=="torso"; TS=S[m]
class Star:
    def __init__(s,pts,z0,z1,NZ=40,NA2=48):
        s.z0,s.z1,s.NZ,s.NA=z0,z1,NZ,NA2
        cz=lambda z: pel[None,:]+(nek-pel)[None,:]*np.clip((z-pel[2])/(nek[2]-pel[2]),0,1.2)[:,None]
        s.cz=cz
        c=cz(pts[:,2]); d=pts[:,:2]-c[:,:2]; r=np.hypot(d[:,0],d[:,1]); ang=np.arctan2(d[:,1],d[:,0])
        zi=np.floor((pts[:,2]-z0)/(z1-z0)*NZ).astype(int); ai=np.floor((ang+np.pi)/(2*np.pi)*NA2).astype(int)%NA2
        R=np.full((NZ,NA2),np.nan)
        for i in range(NZ):
            mi=zi==i
            if mi.sum()<6: continue
            med=np.median(r[mi])
            for j in range(NA2):
                mj=mi&(ai==j)
                if mj.sum()>=3: R[i,j]=min(np.percentile(r[mj],90),med*1.35)
        s.R=fill(R)
        for i in range(NZ-1,NZ//2,-1):   # no row above the shoulders sticks out past the one under it
            s.R[i]=np.minimum(s.R[i],s.R[i-1]*1.04)
        for _ in range(3): s.R[NZ*2//3:]=0.5*s.R[NZ*2//3:]+0.25*(np.roll(s.R[NZ*2//3:],1,1)+np.roll(s.R[NZ*2//3:],-1,1))
    def bins(s,p):
        z=np.clip(p[:,2],s.z0,s.z1); c=s.cz(z); ang=np.arctan2(p[:,1]-c[:,1],p[:,0]-c[:,0])
        zi=np.clip(((z-s.z0)/(s.z1-s.z0)*s.NZ).astype(int),0,s.NZ-1); ai=((ang+np.pi)/(2*np.pi)*s.NA).astype(int)%s.NA
        return zi,ai
    def d(s,p):
        z=np.clip(p[:,2],s.z0,s.z1); c=s.cz(z); dx=p[:,0]-c[:,0];dy=p[:,1]-c[:,1]
        r=np.hypot(dx,dy); ang=np.arctan2(dy,dx)
        x=(z-s.z0)/(s.z1-s.z0)*s.NZ-0.5; y=(ang+np.pi)/(2*np.pi)*s.NA-0.5
        x0=np.clip(np.floor(x),0,s.NZ-1).astype(int);x1=np.clip(x0+1,0,s.NZ-1);fx=np.clip(x-x0,0,1)
        y0=np.floor(y).astype(int);fy=y-y0;y1=(y0+1)%s.NA;y0%=s.NA
        R=(s.R[x0,y0]*(1-fx)*(1-fy)+s.R[x1,y0]*fx*(1-fy)+s.R[x0,y1]*(1-fx)*fy+s.R[x1,y1]*fx*fy)
        dr=r-R; dz=np.maximum(s.z0-p[:,2],p[:,2]-s.z1)
        return np.where(dz>0,np.hypot(np.maximum(dr,0),dz)+np.minimum(np.maximum(dr,dz),0)*0,dr)
z0=np.percentile(TS[:,2],0.5); z1=np.percentile(TS[:,2],99.5)
star=Star(TS,z0,z1)
zc=z0+(np.arange(star.NZ)+0.5)/star.NZ*(z1-z0); ac=-np.pi+(np.arange(star.NA)+0.5)/star.NA*2*np.pi
wz=np.clip((zc-1.15)/0.15,0,1)*np.clip((1.85-zc)/0.25,0,1)
star.R*=1-0.13*np.outer(wz,np.abs(np.cos(ac))**2)
print("torso z",z0,z1)
# head filler: inside the kept head shell
hp=S[SC=="head"]; hd=H("Head")
segs["headfill"]=Seg("headfill",nek,hd+(hd-nek)*0.6,hp,0.0,1.0,cap=1.2,shrink=0.025)

# ---- keep the arms free of the legs everywhere and of the body below the armpit
GAP=0.04
g=0.02; gx,gy,gz=np.meshgrid(np.arange(-1.05,1.05,g),np.arange(-0.7,0.7,g),np.arange(0.0,2.4,g),indexing="ij")
GP=np.c_[gx.ravel(),gy.ravel(),gz.ravel()]
armpit_z={s_:H("upperarm_"+s_)[2]-0.17 for s_ in "lr"}
for it in range(10):
    tot=0
    for s_ in "lr":
        others=[segs[k] for k in ("thigh_l","calf_l","foot_l","ball_l","thigh_r","calf_r","foot_r","ball_r")]
        for an in ("upperarm_","lowerarm_","hand_"):
            A=segs[an+s_]; da=A.d(GP); m=da<GAP/2
            if not m.any(): continue
            P2=GP[m]; da2=da[m]; ti,ai,tt=A.bins(P2)
            cand=[(o,o.d(P2)) for o in others]
            # the body below the armpit (upperarm only past its first part)
            sd=star.d(P2); ok=(P2[:,2]<armpit_z[s_])
            if an=="upperarm_": ok&=tt>0.45
            sd=np.where(ok,sd,9.0)
            for o,do in cand+[(star,sd)]:
                gp=GAP*1.6 if o is star else GAP
                pen=(gp-(da2+do)); hit=(pen>0)&(do<gp)
                if not hit.any(): continue
                tot+=hit.sum()
                np.maximum.at(red:=np.zeros_like(A.R),(ti[hit],ai[hit]),pen[hit]*0.6)
                A.R-=red
                if o is star: zi,aj=star.bins(P2[hit]); red2=np.zeros_like(star.R); np.maximum.at(red2,(zi,aj),pen[hit]*0.4); star.R-=red2
                else:
                    tj,aj,_=o.bins(P2[hit]); red2=np.zeros_like(o.R); np.maximum.at(red2,(tj,aj),pen[hit]*0.4); o.R-=red2
    print("sep it",it,tot)
    if tot==0: break
for k,s_ in segs.items(): s_.R=np.maximum(s_.R,0.03)
for k,s in segs.items(): print(k,s.n,s.R.min().round(3),s.R.max().round(3))
np.savez("/tmp/rb/samples.npz",S=S,SC=SC)

def smin(a,b,k):
    h=np.maximum(k-np.abs(a-b),0)/k
    return np.minimum(a,b)-h*h*k*0.25
def parts(p):
    out={}
    for k,sg in segs.items(): out[k]=sg.d(p)
    out["star"]=star.d(p); return out
def body_sdf(p,ret=False):
    o=parts(p)
    tor=smin(o["star"],o["headfill"],0.06)
    arm={s:smin(smin(o["upperarm_"+s],o["lowerarm_"+s],0.05),o["hand_"+s],0.04) for s in "lr"}
    leg={s:smin(smin(smin(o["thigh_"+s],o["calf_"+s],0.05),o["foot_"+s],0.05),o["ball_"+s],0.03) for s in "lr"}
    for s in "lr": leg[s]=np.maximum(leg[s],-p[:,2]+0.003)   # flat sole
    lm=np.minimum(leg["l"],leg["r"])
    for s in "lr": arm[s]=np.maximum(arm[s],0.03-lm)   # never closer than 3 cm to a leg
    TA=smin(smin(tor,arm["l"],0.07),arm["r"],0.07)
    TL=smin(smin(tor,leg["l"],0.12),leg["r"],0.12)
    d=np.minimum(TA,TL)
    if ret: return d,o,arm,leg,tor
    return d
if __name__=='__main__':
    VX=float(sys.argv[1]) if len(sys.argv)>1 else 0.012
    xs=np.arange(-1.05,1.05,VX);ys=np.arange(-0.7,0.7,VX);zs=np.arange(-0.02,2.75,VX)
    vol=np.zeros((len(xs),len(ys),len(zs)),np.float32); over=0
    X,Y=np.meshgrid(xs,ys,indexing="ij")
    t0=time.time()
    for k,z in enumerate(zs):
        p=np.c_[X.ravel(),Y.ravel(),np.full(X.size,z)]
        d,o,arm,leg,tor=body_sdf(p,True)
        for s in "lr":
            for s2 in "lr": over+=int(((arm[s]<0)&(leg[s2]<0)).sum())
        vol[:,:,k]=d.reshape(X.shape)
    print("grid",vol.shape,"%.1fs"%(time.time()-t0),"arm-leg overlap voxels",over)
    v,f,nrm,_=measure.marching_cubes(vol,0.0,spacing=(VX,VX,VX))
    v+=np.array([xs[0],ys[0],zs[0]])
    print("mc",len(v),len(f))
    np.savez("/tmp/rb/mc.npz",v=v,f=f)
