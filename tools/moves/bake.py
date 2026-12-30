#!/usr/bin/env python3
"""Bakes the fighting moves (moves.py, posed by rig.py) into the one file the game plays them from:
docs/world/models/moves/boarding.glb. No body is in it, only the shared 65-bone skeleton, the moves, the two swords
and the grapnel with its coil of line (grapnel.py). Needs numpy and Pillow, no Blender:

    python3 tools/moves/bake.py

Every person in docs/world/models/people/ is on that skeleton, so one set of turns fits all of them. There are two
sets, because the legs hang differently in the hips of the people we mixed (tools/blender/extras/) and the ones we were
given: a clip is called `mixed|cut` or `given|cut`. extras: `hipY` is how high the hips of the person baked from stand
(the game scales the hips' own path by it), `hilts` the triangles of each pirate's sheathed cutlass's hilt, which the
game leaves out while the cutlass is in the hand. docs/js/boarding.js reads it."""
import sys
from rig import *
from moves import MOVES,THROWN,HEWN
import grapnel
FPS=30; OUT=os.path.join(PEOPLE,'..','moves','boarding.glb'); SETS={'mixed':'extra-pirate-captain','given':'ranger-man'}
PIRATES=['lookout','powder','gunner','cutthroat','old','boarder','mate','captain']
def pieces(p):
    """which joined-up piece each triangle belongs to"""
    u,inv=np.unique(np.round(p['P'],4),axis=0,return_inverse=True); T=inv.ravel()[p['I']]; lab=np.arange(len(u))
    while 1:
        m=lab[T].min(1); new=lab.copy()
        for k in range(3): np.minimum.at(new,T[:,k],m)
        new=new[new]
        if(new==lab).all(): return lab[T[:,0]]
        lab=new
def hilt(who):
    """the runs of triangles that are the hilt and its bow: small pieces hung on the pelvis above and before a sheath's mouth"""
    sk=Skin(PEOPLE+'extra-pirate-%s.glb'%who); out=[]; g=sk.g
    for p in sk.parts:
        lab=pieces(p); pel=[k for k,j in enumerate(p['joints']) if g.nodes[j]['name'] in('pelvis','thigh_l')]; sheath=None; cand=[]
        for c in np.unique(lab):
            tri=np.where(lab==c)[0]; v=np.unique(p['I'][tri]); q=p['P'][v]; w=np.where(np.isin(p['J'][v],pel),p['W'][v],0).sum(1)
            if w.min()<.98 or q[:,0].min()<.15: continue
            lo,hi=q.min(0),q.max(0)
            if hi[1]-lo[1]>.45 and len(tri)>100: sheath=(lo,hi)
            else: cand.append((tri,lo,hi))
        if sheath is None: continue
        lo,hi=sheath; k=np.sort(np.concatenate([t for t,a,b in cand if a[1]>hi[1]-.06 and b[1]<hi[1]+.16 and a[2]>-.06 and b[2]<.2]))
        cut=np.where(np.diff(k)>1)[0]+1; out=[[int(r[0]),len(r)] for r in np.split(k,cut)]
    return out
class Out:
    def __init__(s): s.b=bytearray(); s.v=[]; s.a=[]
    def add(s,x,ct,ty,norm=False,mm=False):
        x=np.asarray(x); 
        while len(s.b)%4: s.b.append(0)
        s.v.append(dict(buffer=0,byteOffset=len(s.b),byteLength=x.nbytes)); s.b+=x.tobytes(); a=dict(bufferView=len(s.v)-1,componentType=ct,count=len(x),type=ty)
        if norm: a['normalized']=True
        if mm: a['min']=np.atleast_1d(x.min(0)).tolist(); a['max']=np.atleast_1d(x.max(0)).tolist()
        s.a.append(a); return len(s.a)-1
def main():
    o=Out(); anims=[]; hip={}; nodes=None
    for key,who in SETS.items():
        sk=Skin(PEOPLE+who+'.glb'); r=Rig(sk); g=sk.g; names=[n for n in Rig(Skin(PEOPLE+'extra-pirate-captain.glb')).i if 'pirate' not in n] if nodes is None else names
        if nodes is None:
            nodes=[dict(name=n,translation=np.round(r.T0[r.i[n]],5).tolist(),rotation=np.round(r.R0[r.i[n]],6).tolist()) for n in names]
            for n in names:
                ch=[names.index(g.nodes[c]['name']) for c in g.nodes[r.i[n]].get('children',[]) if g.nodes[c].get('name') in names]
                if ch: nodes[names.index(n)]['children']=ch
        hip[key]=round(float(r.hipY),5); ts={}
        for name,m in MOVES.items():
            n=int(round(m.len*FPS)); t=np.linspace(0,m.len,n+1); Q=[]; H=[]
            for x in t: T,R=r.solve(m.at(min(x,m.len-1e-6) if m.loop else x)); Q.append(R); H.append(T[r.i['pelvis']])
            Q=np.array(Q); H=np.array(H)
            if m.loop: Q[-1]=Q[0]; H[-1]=H[0]
            tk=o.add(t.astype('<f4'),5126,'SCALAR',mm=True); t0=o.add(np.zeros(1,'<f4'),5126,'SCALAR',mm=True); S=[]; C=[]
            def chan(node,path,inp,out): S.append(dict(input=inp,output=out,interpolation='LINEAR')); C.append(dict(sampler=len(S)-1,target=dict(node=node,path=path)))
            for b in names:
                if b=='root': continue
                q=Q[:,r.i[b]].copy()
                for k in range(1,len(q)):
                    if q[k]@q[k-1]<0: q[k]*=-1
                still=np.abs(q-q[0]).max()<2e-4; q=q[:1] if still else q
                chan(names.index(b),'rotation',t0 if still else tk,o.add(np.round(q*32767).astype('<i2'),5122,'VEC4',norm=True))
            chan(names.index('pelvis'),'translation',tk,o.add(H.astype('<f4'),5126,'VEC3')); anims.append(dict(name=key+'|'+name,samplers=S,channels=C))
    # the swords, in the hand bone's own frame
    meshes=[]
    W=np.eye(4)[:3,:3]
    M=np.eye(4); c,s=np.cos(GRIP),np.sin(GRIP); M[:3,:3]=np.array([[1,0,0],[0,c,s],[0,-s,c]]); M[:3,3]=PALM
    P,N,I,col=CUT; Q=P.copy(); f=np.clip((P[:,2]-.03)/.66,0,1); Q[:,1]+=.085*f*f*(P[:,2]>.03); Q[:,2]=np.where(P[:,2]>.05,.05+(P[:,2]-.05)*1.12,P[:,2])
    for nm,V in(('cutlass',P),('sword',Q)):
        T=V.reshape(-1,3,3); n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-12; n=np.repeat(n,3,0)
        p=(V@M[:3,:3].T+M[:3,3]).astype('<f4'); n=(n@M[:3,:3].T).astype('<f4'); k=np.round(np.asarray(col)*255).astype('u1'); k=np.concatenate([k,np.full((len(k),1),255,'u1')],1)
        meshes.append(dict(name=nm,primitives=[dict(attributes=dict(POSITION=o.add(p,5126,'VEC3',mm=True),NORMAL=o.add(n,5126,'VEC3'),COLOR_0=o.add(k,5121,'VEC4',norm=True)),material=0)])); nodes.append(dict(name=nm,mesh=len(meshes)-1))
    held=[]
    for nm,mat,(V,n,k) in(('hook',1,grapnel.hook()),('coil',2,grapnel.coil())):
        k=np.concatenate([np.round(k*255).astype('u1'),np.full((len(k),1),255,'u1')],1); key=np.concatenate([np.round(V,5),np.round(n,3),k],1); _,first,inv=np.unique(key,axis=0,return_index=True,return_inverse=True)
        meshes.append(dict(name=nm,primitives=[dict(attributes=dict(POSITION=o.add(V[first].astype('<f4'),5126,'VEC3',mm=True),NORMAL=o.add(n[first].astype('<f4'),5126,'VEC3'),COLOR_0=o.add(k[first],5121,'VEC4',norm=True)),indices=o.add(inv.ravel().astype('<u2'),5123,'SCALAR'),material=mat)])); held.append(len(nodes)); nodes.append(dict(name=nm,mesh=len(meshes)-1))
    hilts={'extra-pirate-'+w:h for w in PIRATES for h in[hilt(w)] if h}; print('hilts',{k:sum(n for _,n in v) for k,v in hilts.items()})
    nodes.append(dict(name='moves',children=[0]+[len(names),len(names)+1]+held,extras=dict(hipY=hip,hilts=hilts,thrown=THROWN,hewn=HEWN,shank=grapnel.SHANK)))
    j=dict(asset=dict(version='2.0',generator='game1 tools/moves/bake.py'),scene=0,scenes=[dict(nodes=[len(nodes)-1])],nodes=nodes,meshes=meshes,materials=[dict(name='Steel',doubleSided=True,pbrMetallicRoughness=dict(metallicFactor=.35,roughnessFactor=.42)),dict(name='Iron',pbrMetallicRoughness=dict(metallicFactor=.3,roughnessFactor=.78)),dict(name='Line',pbrMetallicRoughness=dict(metallicFactor=0,roughnessFactor=.96))],animations=anims,accessors=o.a,bufferViews=o.v,buffers=[dict(byteLength=len(o.b))])
    J=json.dumps(j,separators=(',',':')).encode(); J+=b' '*(-len(J)%4); B=bytes(o.b)+b'\0'*(-len(o.b)%4)
    open(OUT,'wb').write(struct.pack('<4sII',b'glTF',2,20+len(J)+8+len(B))+struct.pack('<I4s',len(J),b'JSON')+J+struct.pack('<I4s',len(B),b'BIN\0')+B); print(os.path.normpath(OUT),(20+len(J)+8+len(B))//1024,'kB',len(anims),'moves')
main()
