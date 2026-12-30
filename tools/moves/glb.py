import json,struct,io,os
import numpy as np
from PIL import Image
PEOPLE=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','docs','world','models','people','')
CT={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32}
NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
MX={5120:127.,5121:255.,5122:32767.,5123:65535.}
class Glb:
    def __init__(s,f):
        b=open(f,'rb').read(); n=struct.unpack('<I',b[12:16])[0]
        s.j=json.loads(b[20:20+n]); s.b=b[20+n+8:]; s.nodes=s.j['nodes']; s.f=f
        s.idx={n.get('name',str(i)):i for i,n in enumerate(s.nodes)}
        s.par=[-1]*len(s.nodes)
        for i,n in enumerate(s.nodes):
            for c in n.get('children',[]): s.par[c]=i
        s.order=[]; st=[i for i,p in enumerate(s.par) if p<0]
        while st:
            i=st.pop(); s.order.append(i); st+=s.nodes[i].get('children',[])
    def acc(s,i):
        a=s.j['accessors'][i]; v=s.j['bufferViews'][a['bufferView']]; t=np.dtype(CT[a['componentType']]); nc=NC[a['type']]
        off=v.get('byteOffset',0)+a.get('byteOffset',0); st=v.get('byteStride') or t.itemsize*nc; c=a['count']
        raw=np.frombuffer(s.b,np.uint8,(c-1)*st+t.itemsize*nc,off)
        ix=np.arange(c)[:,None]*st+np.arange(t.itemsize*nc)
        r=np.frombuffer(raw[ix].tobytes(),t).reshape(c,nc)
        if a.get('normalized'): r=np.maximum(r/MX[a['componentType']],-1)
        return r
    def tex(s,mat):
        m=s.j['materials'][mat]['pbrMetallicRoughness'].get('baseColorTexture')
        if m is None: return None
        im=s.j['images'][s.j['textures'][m['index']]['source']]; v=s.j['bufferViews'][im['bufferView']]; o=v.get('byteOffset',0)
        return Image.open(io.BytesIO(s.b[o:o+v['byteLength']])).convert('RGBA')
    def rest(s):
        N=s.nodes; return (np.array([n.get('translation',[0,0,0]) for n in N],float),np.array([n.get('rotation',[0,0,0,1]) for n in N],float),np.array([n.get('scale',[1,1,1]) for n in N],float))
    def clip(s,name):
        a=next(a for a in s.j['animations'] if a['name']==name); out=[]
        for c in a['channels']:
            sm=a['samplers'][c['sampler']]; out.append((c['target']['node'],c['target']['path'],s.acc(sm['input'])[:,0].astype(float),s.acc(sm['output']).astype(float)))
        return out
    def pose(s,clip,t):
        T,R,S=s.rest()
        for n,p,k,v in clip:
            i=min(max(np.searchsorted(k,t,side='right')-1,0),len(k)-1); j=min(i+1,len(k)-1); f=0 if k[j]==k[i] else (t-k[i])/(k[j]-k[i]); f=min(max(f,0),1)
            a,b=v[i],v[j]
            if p=='rotation':
                if a@b<0:b=-b
                q=a*(1-f)+b*f; R[n]=q/np.linalg.norm(q)
            elif p=='translation': T[n]=a*(1-f)+b*f
        return T,R,S
    def world(s,T,R,S):
        W=np.zeros((len(s.nodes),4,4))
        for i in s.order:
            M=np.eye(4); M[:3,:3]=q2m(R[i])*S[i]; M[:3,3]=T[i]
            W[i]=M if s.par[i]<0 else W[s.par[i]]@M
        return W
def q2m(q):
    x,y,z,w=q; return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def m2q(m):
    t=np.trace(m)
    if t>0: s=np.sqrt(t+1)*2; q=[(m[2,1]-m[1,2])/s,(m[0,2]-m[2,0])/s,(m[1,0]-m[0,1])/s,s/4]
    else:
        i=int(np.argmax(np.diag(m))); j=(i+1)%3; k=(i+2)%3; s=np.sqrt(max(1+m[i,i]-m[j,j]-m[k,k],1e-12))*2; q=[0]*4
        q[i]=s/4; q[j]=(m[j,i]+m[i,j])/s; q[k]=(m[k,i]+m[i,k])/s; q[3]=(m[k,j]-m[j,k])/s
    q=np.array(q); return q/np.linalg.norm(q)
class Skin:
    """every skinned triangle of a person, in one soup"""
    def __init__(s,f):
        s.g=g=Glb(f); s.parts=[]
        for n in g.nodes:
            if 'mesh' not in n: continue
            sk=g.j['skins'][n['skin']] if 'skin' in n else None
            for p in g.j['meshes'][n['mesh']]['primitives']:
                A=p['attributes']; ib=g.acc(sk['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1).astype(float)
                s.parts.append(dict(name=n.get('name'),P=g.acc(A['POSITION']).astype(float),N=g.acc(A['NORMAL']).astype(float),UV=g.acc(A['TEXCOORD_0']).astype(float),J=g.acc(A['JOINTS_0']).astype(int),W=g.acc(A['WEIGHTS_0']).astype(float),I=g.acc(p['indices']).reshape(-1,3).astype(int),ib=ib,joints=sk['joints'],mat=p.get('material',0)))
    def draw(s,W):
        out=[]
        for p in s.parts:
            M=W[p['joints']]@p['ib']; w=p['W']/p['W'].sum(1,keepdims=True)
            m=np.einsum('vk,vkij->vij',w,M[p['J']])
            P=np.einsum('vij,vj->vi',m[:,:3,:3],p['P'])+m[:,:3,3]; N=np.einsum('vij,vj->vi',m[:,:3,:3],p['N']); N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-9
            out.append((P,N,p['UV'],p['I'],p['mat']))
        return out
