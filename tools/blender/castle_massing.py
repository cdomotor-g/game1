"""Massing of the middle castle: the one set of numbers the plan, the sheet and the model share. Metres: x east, y up, z towards the gate."""
import numpy as np, sys
from PIL import Image, ImageFilter
STONE=(214,200,168); SLATE=(112,124,138); RED=(160,64,44); WOOD=(128,104,78); GRASS=(170,166,120); DARK=(52,46,42); IRON=(70,68,66); GLASS=(70,84,104); EARTH=(190,172,132)
T=[]  # (3 verts, colour, id)
gid=[0]
def quad(a,b,c,d,col): T.append(((a,b,c),col,gid[0])); T.append(((a,c,d),col,gid[0]))
def box(x0,x1,y0,y1,z0,z1,col):
    gid[0]+=1
    P=lambda x,y,z:(x,y,z)
    quad(P(x0,y0,z1),P(x1,y0,z1),P(x1,y1,z1),P(x0,y1,z1),col); quad(P(x1,y0,z0),P(x0,y0,z0),P(x0,y1,z0),P(x1,y1,z0),col)
    quad(P(x1,y0,z1),P(x1,y0,z0),P(x1,y1,z0),P(x1,y1,z1),col); quad(P(x0,y0,z0),P(x0,y0,z1),P(x0,y1,z1),P(x0,y1,z0),col)
    quad(P(x0,y1,z1),P(x1,y1,z1),P(x1,y1,z0),P(x0,y1,z0),col); quad(P(x0,y0,z0),P(x1,y0,z0),P(x1,y0,z1),P(x0,y0,z1),col)
def cyl(cx,cz,r,y0,y1,col,r1=None,n=36,a0=0,a1=2*np.pi,cap=True):
    gid[0]+=1; r1=r if r1 is None else r1
    A=np.linspace(a0,a1,n+1)
    for a,b in zip(A[:-1],A[1:]):
        p=lambda t,rr,y:(cx+rr*np.cos(t),y,cz+rr*np.sin(t))
        quad(p(b,r,y0),p(a,r,y0),p(a,r1,y1),p(b,r1,y1),col)
        if cap and r1>0: T.append(((p(a,r1,y1),(cx,y1,cz),p(b,r1,y1)),col,gid[0]))
def merlons(x0,x1,z0,z1,y,axis,col=STONE,h=1.2,w=1.1):
    L=(x1-x0) if axis=='x' else (z1-z0); n=max(1,int(L//(2*w))); s=L/n
    for i in range(n):
        c=(x0 if axis=='x' else z0)+(i+.5)*s
        if axis=='x': box(c-w/2,c+w/2,y,y+h,z0,z1,col)
        else: box(x0,x1,y,y+h,c-w/2,c+w/2,col)
def ringmerlons(cx,cz,r,y,n=10,h=1.1):
    for i in range(n):
        a=2*np.pi*(i+.5)/n; t=np.pi/n*.55; gid[0]+=1
        p=lambda t_,rr,yy:(cx+rr*np.cos(t_),yy,cz+rr*np.sin(t_))
        for rr in (r,r-.6): quad(p(a-t,rr,y),p(a+t,rr,y),p(a+t,rr,y+h),p(a-t,rr,y+h),STONE)
        quad(p(a-t,r,y+h),p(a+t,r,y+h),p(a+t,r-.6,y+h),p(a-t,r-.6,y+h),STONE)
        for s in (-t,t): quad(p(a+s,r,y),p(a+s,r-.6,y),p(a+s,r-.6,y+h),p(a+s,r,y+h),STONE)
def gable(x0,x1,z0,z1,y0,ye,yr,axis,wall=STONE,over=.4):
    box(x0,x1,y0,ye,z0,z1,wall); gid[0]+=1
    if axis=='x':
        m=(z0+z1)/2
        for x in (x0,x1): T.append((((x,ye,z0),(x,ye,z1),(x,yr,m)),wall,gid[0]))
        gid[0]+=1; o=over
        quad((x0-.1,ye-.2,z1+o),(x1+.1,ye-.2,z1+o),(x1+.1,yr+.15,m),(x0-.1,yr+.15,m),SLATE); gid[0]+=1
        quad((x1+.1,ye-.2,z0-o),(x0-.1,ye-.2,z0-o),(x0-.1,yr+.15,m),(x1+.1,yr+.15,m),SLATE)
        box(x0-.1,x1+.1,yr,yr+.35,m-.25,m+.25,RED)
    else:
        m=(x0+x1)/2
        for z in (z0,z1): T.append((((x0,ye,z),(x1,ye,z),(m,yr,z)),wall,gid[0]))
        gid[0]+=1; o=over
        quad((x1+o,ye-.2,z1+.1),(x1+o,ye-.2,z0-.1),(m,yr+.15,z0-.1),(m,yr+.15,z1+.1),SLATE); gid[0]+=1
        quad((x0-o,ye-.2,z0-.1),(x0-o,ye-.2,z1+.1),(m,yr+.15,z1+.1),(m,yr+.15,z0-.1),SLATE)
        box(m-.25,m+.25,yr,yr+.35,z0-.1,z1+.1,RED)
def flag(x,z,y):
    cyl(x,z,.1,y,y+2.4,IRON,n=6); gid[0]+=1
    T.append((((x,y+2.3,z),(x+2,y+1.8,z),(x,y+1.3,z)),RED,gid[0]))
S=18; H=8
# ground and ditch
cyl(0,0,33,-.6,-.5,GRASS,n=60)
box(-S-6,S+6,-.55,-.45,-S-6,S+6,(150,150,104)); box(-S-1.2,S+1.2,-.5,0,-S-1.2,S+1.2,EARTH)
# curtain walls (2 m thick)
for z0,z1 in ((-S,-S+2),): box(-S,S,0,H,z0,z1,STONE); merlons(-S+4,S-4.5,z0,z0+.6,H,'x')
for x0,x1,e in ((-S,-S+2,0),(S-2,S,1)): box(x0,x1,0,H,-S,S,STONE); merlons(x0 if not e else x1-.6,x0+.6 if not e else x1,-S+4.5,S-4,H,'z')
for x0,x1 in ((-S,-6),(6,S)): box(x0,x1,0,H,S-2,S,STONE); merlons(x0+(4 if x0<0 else 0),x1-(4 if x1>7 else 0),S-.6,S,H,'x')
# corner towers
for x,z in ((-17,17),(17,17),(-17,-17)):
    cyl(x,z,4,0,11,STONE); cyl(x,z,4.4,11,11.8,STONE); ringmerlons(x,z,4.4,11.8); cyl(x,z,3.5,11.8,13,STONE); cyl(x,z,4,13,20,SLATE,r1=0.02); flag(x,z,20)
cyl(17,-17,4.6,0,21,STONE); cyl(17,-17,5.1,21,22,STONE); ringmerlons(17,-17,5.1,22,n=12,h=1.3)
cyl(17,-17,1.0,22,23.6,IRON,r1=1.5,n=14); cyl(17,-17,1.3,23.5,24.6,(206,120,50),r1=.2,n=10)
# gatehouse
for s in (-1,1): cyl(s*5,18.6,3.2,0,11.5,STONE); cyl(s*5,18.6,3.6,11.5,12.2,STONE); ringmerlons(s*5,18.6,3.6,12.2,n=9)
box(-2.6,-1.9,0,10.5,13,20,STONE); box(1.9,2.6,0,10.5,13,20,STONE); box(-2.6,2.6,5.6,10.5,13,20,STONE)
merlons(-2.6,2.6,19.4,20,10.5,'x'); box(-1.9,1.9,0,5.6,15.5,15.7,DARK)
for i in range(-3,4): box(i*.5-.06,i*.5+.06,3.4,5.6,19,19.12,IRON)
for y in (3.6,4.3,5.0): box(-1.9,1.9,y,y+.12,19.13,19.2,IRON)
for s in (-1,1):   # leaves open, against the turrets
    gid[0]+=1; box(s*2.0-.1,s*2.0+.1,0,4.6,20,21.8,RED)
box(-1.9,1.9,-.05,.2,20,27.5,WOOD)
for i in range(9): box(-1.9,1.9,.2,.26,20.1+i*.82,20.1+i*.82+.7,(140,114,86))
# ranges: great hall across the back; chapel under the library (west); kitchen under the lord's chamber (east); armoury by the gate
gable(-12,12,-16,-6,0,9,15,'x'); gable(-16,-8,-6,7,0,8.5,12.5,'z'); gable(8,16,-6,7,0,8.5,12.5,'z')
box(8,16,0,4,9,16,STONE); gid[0]+=1; quad((7.7,4,16),(7.7,4,9),(16,6.6,9),(16,6.6,16),SLATE); 
box(-16,-9,0,3.2,9,16,WOOD); gid[0]+=1; quad((-8.6,3.1,9),(-8.6,3.1,16),(-16,5.6,16),(-16,5.6,9),(196,160,84))
box(13.2,15.2,0,16.5,-2.2,0,STONE); box(13.5,14.0,16.5,17.4,-1.6,-1,RED); box(14.4,14.9,16.5,17.4,-1.6,-1,RED)   # kitchen chimney
box(-12.9,-11.1,12,15.4,6.3,7.1,STONE); gid[0]+=1; T.append((((-13.1,15.4,6.7),(-10.9,15.4,6.7),(-12,16.8,6.7)),SLATE,gid[0]))
box(-12.4,-11.6,13.2,14.4,7.1,7.2,DARK)
# openings seen from outside
def win(x,z,y,w,h,face,col=GLASS):
    if face=='n': box(x-w/2,x+w/2,y,y+h,z-.12,z,col)
    if face=='s': box(x-w/2,x+w/2,y,y+h,z,z+.12,col)
    if face=='e': box(x,x+.12,y,y+h,z-w/2,z+w/2,col)
    if face=='w': box(x-.12,x,y,y+h,z-w/2,z+w/2,col)
for x in (-9,-3,3,9): win(x,-18,2.6,1.5,4,'n')
for z in (-9,0,9): win(18,z,3.4,.35,1.8,'e',DARK); win(-18,z,3.4,.35,1.8,'w',DARK)
for x in (-7,-2.4,2.4,7): win(x,-6,4.5,1.2,2.8,'s')
win(0,-6,0,2,3.2,'s',RED)
win(-12,7,0,1.6,2.8,'s',RED); win(-12,7,5,1.2,1.8,'s'); win(12,7,0,1.6,2.8,'s',RED); win(12,7,5,1.2,1.8,'s')
for z in (-3,3): win(-8,z,2,1,2.2,'e'); win(8,z,2,1,2.2,'w')
for x in (-11.5,11.5): win(x,18,3.4,.35,1.8,'s',DARK)
cyl(0,3,1.1,0,1,STONE,n=16); cyl(0,3,.85,1,1.02,DARK,n=16); box(-1.2,-1,0,2.7,2.9,3.1,WOOD); box(1,1.2,0,2.7,2.9,3.1,WOOD); gable(-1.4,1.4,2.2,3.8,2.7,2.72,3.6,'x',over=.2)

def render(W,Hh,views,bg=(244,230,200),ss=2):
    W*=ss;Hh*=ss; col=np.tile(np.array(bg,float),(Hh,W,1)); depth=np.full((Hh,W),-1e9); ids=np.zeros((Hh,W),int); nid=np.zeros((Hh,W),int)
    V=np.array([t[0] for t in T],float); C=np.array([t[1] for t in T],float); G=np.array([t[2] for t in T])
    N=np.cross(V[:,1]-V[:,0],V[:,2]-V[:,0]); N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9)
    for vi,(az,el,cx,cy,sc) in enumerate(views):
        a,e=np.radians(az),np.radians(el)   # az 0 looks at the gate, 90 at the east side, 180 at the back
        f=np.array([np.sin(a)*np.cos(e),np.sin(e),np.cos(a)*np.cos(e)]); r=np.array([np.cos(a),0,-np.sin(a)]); u=np.cross(f,r)
        X=V@r*sc*ss+cx*W; Y=-(V@u)*sc*ss+cy*Hh; Z=V@f
        L=(-.55*r+.65*u+.55*f); L/=np.linalg.norm(L); flip=np.sign(N@f)[:,None]; flip[flip==0]=1
        sh=.62+.42*np.clip((N*flip)@L,0,1)
        for k in range(len(T)):
            x,y,z=X[k],Y[k],Z[k]; x0,x1=int(max(0,x.min())),int(min(W-1,x.max()+1)); y0,y1=int(max(0,y.min())),int(min(Hh-1,y.max()+1))
            if x1<x0 or y1<y0: continue
            D=(y[1]-y[2])*(x[0]-x[2])+(x[2]-x[1])*(y[0]-y[2])
            if abs(D)<1e-6: continue
            gx,gy=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5)
            A=((y[1]-y[2])*(gx-x[2])+(x[2]-x[1])*(gy-y[2]))/D; B=((y[2]-y[0])*(gx-x[2])+(x[0]-x[2])*(gy-y[2]))/D; Cc=1-A-B
            zz=A*z[0]+B*z[1]+Cc*z[2]; m=(A>=-1e-4)&(B>=-1e-4)&(Cc>=-1e-4)&(zz>depth[y0:y1+1,x0:x1+1])
            depth[y0:y1+1,x0:x1+1][m]=zz[m]; col[y0:y1+1,x0:x1+1][m]=np.clip(C[k]*sh[k],0,255); ids[y0:y1+1,x0:x1+1][m]=G[k]+vi*100000
            nid[y0:y1+1,x0:x1+1][m]=int((N[k]*flip[k]*6).round()@[1,20,400])
    E=np.zeros((Hh,W),bool)
    for ax in (0,1):
        d=(np.diff(ids,axis=ax)!=0)|((np.abs(np.diff(depth,axis=ax))>.6))
        if ax==0: E[1:]|=d
        else: E[:,1:]|=d
    col[E]=col[E]*.35+np.array((50,42,36))*.65
    return Image.fromarray(col.astype('uint8')).resize((W//ss,Hh//ss),Image.LANCZOS)
if __name__=='__main__':
    o=sys.argv[1]
    render(1552,656,[(0,12,.17,.80,9.6),(90,12,.5,.80,9.6),(180,12,.83,.80,9.6)]).save(o+'/castle-massing.png')
    render(1360,768,[(-32,30,.5,.68,15.0)]).save(o+'/castle-massing-air.png')
