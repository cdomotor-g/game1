"""Poses a person from what the body is doing (feet, hips, chest, hands, blade) and bakes it to bone turns.
Written for a 1.82 m pirate; sizes itself to anyone on the shared 65-bone skeleton."""
from glb import *
from bisect import bisect_right
def rx(a):c,s=np.cos(np.radians(a)),np.sin(np.radians(a));return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def ry(a):c,s=np.cos(np.radians(a)),np.sin(np.radians(a));return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def rz(a):c,s=np.cos(np.radians(a)),np.sin(np.radians(a));return np.array([[c,-s,0],[s,c,0],[0,0,1]])
def ypr(y,p,r):return ry(y)@rx(p)@rz(r)      # yaw + = to his left; pitch + = forward; roll + = to his right... seen from behind
def unit(v):v=np.asarray(v,float);return v/(np.linalg.norm(v)+1e-12)
def orth(a,b):                                 # frame with Z along a, Y nearest b
    z=unit(a);y=unit(b-z*(b@z));return np.stack([np.cross(y,z),y,z],1)
def slerpm(A,B,f):
    a,b=m2q(A),m2q(B)
    if a@b<0:b=-b
    d=min(a@b,1.);t=np.arccos(d)
    q=a*(1-f)+b*f if t<1e-4 else (np.sin((1-f)*t)*a+np.sin(f*t)*b)/np.sin(t);return q2m(q/np.linalg.norm(q))
def pchip(ts,vs,t):
    ts=np.asarray(ts,float);vs=np.asarray(vs,float)
    if t<=ts[0]:return vs[0]
    if t>=ts[-1]:return vs[-1]
    h=np.diff(ts);d=np.diff(vs,axis=0)/h[:,None];m=np.zeros_like(vs)
    for i in range(1,len(ts)-1):
        a,b=d[i-1],d[i];w1=2*h[i]+h[i-1];w2=h[i]+2*h[i-1]
        with np.errstate(divide='ignore',invalid='ignore'):x=(w1+w2)/(w1/a+w2/b)
        m[i]=np.where(a*b>0,x,0)
    i=bisect_right(ts.tolist(),t)-1;s=(t-ts[i])/h[i]
    return (1+2*s)*(1-s)**2*vs[i]+s*(1-s)**2*h[i]*m[i]+s*s*(3-2*s)*vs[i+1]+s*s*(s-1)*h[i]*m[i+1]
GRIP=np.radians(38)                            # the blade lies across the palm, not square to it
def handframe(blade,edge):
    """hand axes: Z thumb side, Y knuckles, X back of the hand"""
    b=unit(blade);e=unit(edge-b*(edge@b));z=np.cos(GRIP)*b-np.sin(GRIP)*e;y=np.sin(GRIP)*b+np.cos(GRIP)*e
    return np.stack([np.cross(y,z),y,z],1)
KEYS=dict(hip=[0,-.1,0],hipr=[0,0,0],chest=[0,0,0],head=[0,0,0],fl=[.12,0,.1],flr=[0,0],fr=[-.12,0,-.1],frr=[0,0],kl=[.2,0,1],kr=[-.2,0,1],
          hr=[-.35,1.1,.3],blade=[0,1,0],edge=[0,0,1],er=[-.6,-1,-.3],hl=[.4,1.1,.1],lfing=[0,0,1],lback=[0,1,0],el=[.6,-1,-.3],fist=[.35])
TWC=dict(r=0,l=0)
class Rig:
    dbg={}
    def __init__(s,sk,finger='Sword_Attack'):
        s.g=g=sk.g;s.sk=sk;s.T0,s.R0,s.S0=g.rest();s.W0=g.world(s.T0,s.R0,s.S0);i=g.idx;s.i=i
        p=lambda n:s.W0[i[n]][:3,3];s.p0=p
        s.hipY=p('thigh_l')[1];s.k=s.hipY/1.02;s.kk=s.k
        s.leg=(np.linalg.norm(p('calf_r')-p('thigh_r')),np.linalg.norm(p('foot_r')-p('calf_r')))
        s.arm=(np.linalg.norm(p('lowerarm_r')-p('upperarm_r')),np.linalg.norm(p('hand_r')-p('lowerarm_r')))
        s.ank=p('foot_r')[1]-.0;s.top=p('upperarm_r')[1];s.ka=(sum(s.arm))/(.290+.287)
        c=g.clip(finger);_,s.RF,_=g.pose(c,.5);_,s.RI,_=g.pose(g.clip('Idle_Loop'),0)
    def solve(s,P):
        g,i=s.g,s.i;T=s.T0.copy();R={}   # R: world rotations
        k=s.k;G0=lambda n:s.W0[i[n]][:3,:3]
        H=ypr(*P['hipr']);CH=ypr(*P['chest']);HD=ypr(*P['head'])
        pel=s.p0('pelvis')+np.asarray(P['hip'])*k
        wr={};wp={}
        def fk(n,rot,parent=None):
            wr[n]=rot@G0(n)
            pn=g.nodes[g.par[i[n]]]['name']
            wp[n]=wp[pn]+wr[pn]@(s.T0[i[n]]) if pn in wp else pel
        wr['root']=G0('root');wp['root']=np.zeros(3)
        wr['pelvis']=H@G0('pelvis');wp['pelvis']=pel
        fk('spine_01',slerpm(H,CH,.33));fk('spine_02',slerpm(H,CH,.7));fk('spine_03',CH);fk('neck_01',slerpm(CH,HD,.45));fk('Head',HD)
        # arms
        def sh(q):return np.array([q[0]*s.ka,q[1]*k+(s.top-1.567*k)*np.clip((q[1]-.9)/.6,0,1),q[2]*s.ka])
        for sd,sg in(('r',-1),('l',1)):
            tgt=sh(np.asarray(P['h'+sd]))
            if sd=='r':HF=handframe(np.asarray(P['blade'],float),np.asarray(P['edge'],float))
            else:
                y=unit(P['lfing']);x=np.asarray(P['lback'],float);x=unit(x-y*(x@y))*-1;HF=np.stack([x,y,np.cross(x,y)],1)
            cl='clavicle_'+sd;fk(cl,CH)
            a=CH@np.array([sg,0,0.]);sp=wp[cl]+wr[cl]@s.T0[i['upperarm_'+sd]];d=unit(tgt-sp)
            lift=np.clip(d[1],-.3,1)*16;fwd=np.clip(d@(CH@np.array([0,0,1.])),-.6,1)*14
            C=CH@ry(-sg*fwd)@rz(sg*lift);fk(cl,C)
            sp=wp[cl]+wr[cl]@s.T0[i['upperarm_'+sd]]
            L1,L2=s.arm;v=tgt-sp;D=min(np.linalg.norm(v),(L1+L2)*.995);v=unit(v);tgt=sp+v*D
            pole=np.asarray(P['e'+sd],float);pole=unit(pole-v*(pole@v));ca=(L1*L1+D*D-L2*L2)/(2*L1*D);ca=np.clip(ca,-1,1)
            el=sp+v*L1*ca+pole*L1*np.sqrt(1-ca*ca);u=unit(el-sp);l=unit(tgt-el);n=np.cross(u,l);n=unit(n) if np.linalg.norm(n)>1e-3 else unit(np.cross(u,pole)*-1)
            U=np.stack([n,u,np.cross(n,u)],1);Lw=np.stack([n,l,np.cross(n,l)],1)
            # twist of the hand about the forearm: half is carried by the forearm, as an arm does it
            rel=Lw.T@HF;q=m2q(rel);tw=2*np.arctan2(q[1],q[3]);tw=(tw-TWC[sd]+np.pi)%(2*np.pi)-np.pi+TWC[sd];s.dbg[sd]=(v,D,HF,np.degrees(tw))
            c,ss=np.cos(tw*.6),np.sin(tw*.6);Lw2=Lw@np.array([[c,0,ss],[0,1,0],[-ss,0,c]])
            c,ss=np.cos(tw*.12),np.sin(tw*.12);U2=U@np.array([[c,0,ss],[0,1,0],[-ss,0,c]])
            for n_,M in(('upperarm_'+sd,U2),('lowerarm_'+sd,Lw2),('hand_'+sd,HF)):
                wr[n_]=M;pn=g.nodes[g.par[i[n_]]]['name'];wp[n_]=wp[pn]+wr[pn]@s.T0[i[n_]]
        for sd,sg in(('r',-1),('l',1)):
            th='thigh_'+sd;hp=pel+wr['pelvis']@s.T0[i[th]];f=np.asarray(P['f'+sd],float);yaw,pit=P['f'+sd+'r']
            F=ry(yaw)@rx(pit)
            # f is where the ball of the foot stands (heel lifts about it); lift is f.y
            ball0=s.p0('ball_'+sd);foot0=s.p0('foot_'+sd);b=np.array([f[0]*k,f[1]*k+ball0[1],f[2]*k]);tgt=b+F@(foot0-ball0)
            L1,L2=s.leg;v=tgt-hp;D=min(np.linalg.norm(v),(L1+L2)*.998);v=unit(v);tgt=hp+v*D
            pole=np.asarray(P['k'+sd],float);pole=unit(pole-v*(pole@v));ca=np.clip((L1*L1+D*D-L2*L2)/(2*L1*D),-1,1)
            kn=hp+v*L1*ca+pole*L1*np.sqrt(1-ca*ca);u=unit(kn-hp);l=unit(tgt-kn);n=np.cross(u,l);n=unit(n) if np.linalg.norm(n)>1e-3 else unit(np.cross(pole,v))
            wr[th]=np.stack([n,u,np.cross(n,u)],1);wr['calf_'+sd]=np.stack([n,l,np.cross(n,l)],1);wr['foot_'+sd]=F@G0('foot_'+sd)
            wr['ball_'+sd]=(ry(yaw)@rx(min(pit,0) if pit<0 else max(0,pit-60)))@G0('ball_'+sd)
        # to local turns
        Rl=s.R0.copy()
        for nm,j in i.items():
            for key in('index','middle','ring','pinky','thumb'):
                if nm.startswith(key):
                    a,b=s.RI[j],s.RF[j]
                    Rl[j]=b if nm.endswith('_r') else m2q(slerpm(q2m(a),q2m(s.RF[i[nm]]) if False else q2m(a)@np.eye(3),0))
                    if nm.endswith('_l') and 'leaf' not in nm and key!='thumb':
                        ref=s.RF[i[nm[:-1]+'r']];mir=np.array([ref[0],-ref[1],-ref[2],ref[3]]);Rl[j]=m2q(slerpm(q2m(a),q2m(mir),float(P['fist'][0])))
        for n,w in wr.items():
            if n=='root':continue
            pn=g.nodes[g.par[i[n]]]['name'];Rl[i[n]]=m2q(wr[pn].T@w)
        T[i['pelvis']]=s.W0[i['root']][:3,:3].T@pel
        return T,Rl
class Move:
    """keys: [(t, {changes})]; a key holds what the one before it said"""
    def __init__(s,name,keys,base,loop=False):
        s.name=name;s.loop=loop;s.ts=[k[0] for k in keys];cur={**KEYS,**base};s.v={k:[] for k in KEYS}
        for _,c in keys:
            cur={**cur,**c}
            for k in KEYS:s.v[k].append(np.asarray(cur[k],float))
        s.len=s.ts[-1]
        s.q=[]
        for b,e in zip(s.v['blade'],s.v['edge']):
            q=m2q(orth(b,e));q=-q if s.q and q@s.q[-1]<0 else q;s.q.append(q)
        s.ql=[]
        for b,e in zip(s.v['lfing'],s.v['lback']):
            q=m2q(orth(b,e));q=-q if s.ql and q@s.ql[-1]<0 else q;s.ql.append(q)
    def at(s,t):
        if s.loop:t%=s.len
        P={k:pchip(s.ts,v,t) for k,v in s.v.items()}
        if hasattr(s,'elb'):
            for k,(tt,E) in s.elb.items():P[k]=np.array([np.interp(t,tt,E[:,a]) for a in range(3)])
        q=pchip(s.ts,s.q,t);M=q2m(q/np.linalg.norm(q));P['blade'],P['edge']=M[:,2],M[:,1];q=pchip(s.ts,s.ql,t);M=q2m(q/np.linalg.norm(q));P['lfing'],P['lback']=M[:,2],M[:,1];return P
def mix(A,B,f):
    f=f*f*(3-2*f);P={k:A[k]*(1-f)+B[k]*f for k in A};M=slerpm(orth(A['blade'],A['edge']),orth(B['blade'],B['edge']),f);P['blade'],P['edge']=M[:,2],M[:,1];M=slerpm(orth(A['lfing'],A['lback']),orth(B['lfing'],B['lback']),f);P['lfing'],P['lback']=M[:,2],M[:,1];return P
def cutlass():
    """a cutlass in the hand's own axes, metres: broad curved blade, brass guard"""
    tri=[];col=[]
    def add(t,c):tri.extend(t);col.extend([c]*(len(t)//3))
    def quad(a,b,c,d,co):add([a,b,c,a,c,d],co)
    steel=[.62,.64,.66];brass=[.62,.40,.12];lea=[.05,.03,.02]
    n=16;L=.66;pr=None
    for k in range(n+1):
        f=k/n;z=.03+f*L;bow=-.085*f*f;w=.021+.007*np.sin(f*np.pi*.9) if f<.86 else (.021+.007*np.sin(.86*np.pi*.9))*max(0,(1-f)/.14)**.8
        sp=np.array([0,bow-w+(.022*max(0,(f-.8)/.2) if f>.8 else 0),z]);ed=np.array([0,bow+w,z]);md=sp*.7+ed*.3;h=.0035*(1-f*.5);a,b=md+[h,0,0],md-[h,0,0];cur=(sp,ed,a,b)
        if pr is not None:
            q=pr;quad(q[0],cur[0],cur[2],q[2],steel);quad(q[2],cur[2],cur[1],q[1],[.78,.8,.82]);quad(q[3],cur[3],cur[0],q[0],steel);quad(q[1],cur[1],cur[3],q[3],[.78,.8,.82])
        pr=cur
    def tube(pts,r,c,m=8):
        rings=[]
        for a in range(len(pts)):
            p=np.array(pts[a],float);d=unit(np.array(pts[min(a+1,len(pts)-1)],float)-np.array(pts[max(a-1,0)],float));u=unit(np.cross(d,[1,.01,0]));v=np.cross(d,u);rr=r[a] if hasattr(r,'__len__') else r
            rings.append([p+rr*(np.cos(t)*u+np.sin(t)*v) for t in np.linspace(0,2*np.pi,m,endpoint=False)])
        for A,B in zip(rings,rings[1:]):
            for t in range(m):quad(A[t],B[t],B[(t+1)%m],A[(t+1)%m],c)
    tube([(0,0,-.075),(0,.002,-.02),(0,0,.03)],[.014,.0165,.014],lea)
    tube([(0,0,-.10),(0,0,-.09),(0,0,-.075)],[.004,.019,.013],brass)
    tube([(0,-.045,.03),(0,-.02,.032),(0,.02,.032),(0,.05,.03)],[.006,.011,.011,.006],brass)
    tube([(0,.05,.03),(0,.072,0),(0,.07,-.04),(0,.045,-.08),(0,.012,-.095)],.0065,brass)
    for a in range(10):   # the shell over the knuckles
        t0,t1=np.pi*a/10,np.pi*(a+1)/10
        for z0,z1,w0,w1 in((.034,.012,.052,.062),(.012,-.03,.062,.05)):
            p=lambda t,w,z:np.array([w*np.cos(t)*.75,w*np.sin(t)*1.05,z]);quad(p(t0,w0,z0),p(t0,w1,z1),p(t1,w1,z1),p(t1,w0,z0),brass)
    P=np.array(tri).reshape(-1,3);T=P.reshape(-1,3,3);N=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-12
    return P,np.repeat(N,3,0),np.arange(len(P)).reshape(-1,3),np.repeat(np.array(col),3,0)
CUT=cutlass();PALM=np.array([-.030,.088,.006])
def gripM(Wh):
    """the held cutlass's place, from the world matrix of the hand bone"""
    M=np.eye(4);R=Wh[:3,:3]/np.linalg.norm(Wh[:3,:3],axis=0);c,s=np.cos(GRIP),np.sin(GRIP)
    G=np.array([[1,0,0],[0,c,s],[0,-s,c]]);M[:3,:3]=R@G;M[:3,3]=Wh[:3,3]+R@PALM;return M
