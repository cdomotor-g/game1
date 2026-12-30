"""Chooses where the elbows go through a move so that no arm snaps round: at each instant every swing of the elbow
about the line shoulder-to-hand is a candidate, and the cheapest path through them wins (near what was asked for, no
wrist past what a wrist does, no sudden jump)."""
from rig import *
from glb import PEOPLE
def settle(MOVES,who='extra-pirate-captain',D=PEOPLE):
    r=Rig(Skin(D+who+'.glb'));L1,L2=r.arm;N=72;ph=np.arange(N)*2*np.pi/N;cs=np.cos(ph)[:,None];sn=np.sin(ph)[:,None]
    for n,mv in MOVES.items():
        if n=='guard':continue
        tt=np.linspace(0,mv.len,int(round(mv.len*60))+1);F=[]
        for t in tt:P=mv.at(t);r.solve(P);F.append((P,dict(r.dbg)))
        out={}
        for sd in 'rl':
            C=[];X=[];TW=[]
            for P,d in F:
                v,D_,HF,_=d[sd];e=unit(P['e'+sd]);w=np.linalg.norm(e-v*(e@v));a=unit(e-v*(e@v));b=np.cross(v,a);p=a*cs+b*sn
                ca=np.clip((L1*L1+D_*D_-L2*L2)/(2*L1*D_),-1,1);sa=np.sqrt(1-ca*ca);el=v*L1*ca+p*L1*sa;l=v*D_-el;l/=np.linalg.norm(l,axis=1,keepdims=True)
                u=el/L1;nn=np.cross(u,l);nn/=np.linalg.norm(nn,axis=1,keepdims=True)+1e-9;M=np.stack([nn,l,np.cross(nn,l)],2)
                tw=np.array([2*np.arctan2(*m2q(m.T@HF)[[1,3]]) for m in M]);tw=(tw+np.pi)%(2*np.pi)-np.pi
                bend=np.arccos(np.clip(l@HF[:,1],-1,1))
                C.append(1.2*w*(1-np.cos(ph))+3*np.maximum(0,abs(tw)-1.2)**2+1.0*np.maximum(0,bend-1.2)**2);X.append(p);TW.append(tw)
            C[0]=C[0]+1e3*(ph!=0)
            if n not in('beaten',):C[-1]=C[-1]+1e3*(ph!=0)
            J=C[0];back=[]
            for k in range(1,len(tt)):
                step=np.arccos(np.clip(X[k-1]@X[k].T,-1,1));dt=abs(TW[k-1][:,None]-TW[k][None]);T=J[:,None]+14*step**2+6*dt**2;b=T.argmin(0);back.append(b);J=T[b,np.arange(N)]+C[k]
            k=int(J.argmin());path=[k]
            for b in back[::-1]:k=int(b[k]);path.append(k)
            path=path[::-1];E=np.array([X[a][k] for a,k in enumerate(path)]);g=np.exp(-.5*(np.arange(-5,6)/2.)**2);g/=g.sum();q=np.pad(E,((5,5),(0,0)),'edge');S=np.stack([np.convolve(q[:,a],g,'valid') for a in range(3)],1);S[0],S[-1]=E[0],E[-1];out['e'+sd]=(tt,S)
        mv.elb=out
