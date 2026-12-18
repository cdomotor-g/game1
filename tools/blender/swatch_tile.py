"""Make a painted swatch tile seamlessly (docs/art/swatches/README.md).

Usage: python3 tools/blender/swatch_tile.py <drawn.png> <out.png>

Offset by half, then patch the cross-shaped seam with the image's own
continuous middle along the cheapest cut lines (image-quilting style), feathered a few pixels."""
import sys, numpy as np
from PIL import Image

def gaussian_filter(a,sigma,mode='wrap'):
    # separable gaussian blur with wrap-around, via FFT (numpy only)
    h,w=a.shape
    fy=np.fft.fftfreq(h)[:,None]; fx=np.fft.fftfreq(w)[None,:]
    k=np.exp(-2*(np.pi**2)*(sigma**2)*(fx**2+fy**2))
    return np.real(np.fft.ifft2(np.fft.fft2(a)*k))

def cut(E):
    """min-cost top-to-bottom path through E (h x n); returns col index per row"""
    h,n=E.shape; C=E.copy(); B=np.zeros((h,n),int)
    for y in range(1,h):
        p=C[y-1]; l=np.r_[np.inf,p[:-1]]; r=np.r_[p[1:],np.inf]
        st=np.stack([l,p,r]); k=st.argmin(0); C[y]+=st.min(0); B[y]=k-1
    x=np.empty(h,int); x[-1]=C[-1].argmin()
    for y in range(h-1,0,-1): x[y-1]=x[y]+B[y,x[y]]
    return x

def colmask(P,Q,b,feather):
    """mask (h x w): 1 = take Q, inside a band around the middle column, between two cuts"""
    h,w,_=P.shape; c=w//2
    E=((P.astype(float)-Q.astype(float))**2).sum(2)
    E=gaussian_filter(E,2,mode='wrap')
    xl=cut(E[:,c-b:c])+c-b; xr=cut(E[:,c:c+b])+c
    m=np.zeros((h,w))
    cols=np.arange(w)
    for y in range(h): m[y,(cols>=xl[y])&(cols<=xr[y])]=1
    return gaussian_filter(m,feather,mode='wrap')

def fix(A,b=None,feather=3):
    h,w,_=A.shape; b=b or w//8
    A=A.astype(float)
    Sh=np.roll(A,w//2,1)                 # seam at middle column, rows whole
    mv=colmask(Sh,A,b,feather)[...,None]  # patch middle column band with A
    G=Sh*(1-mv)+A*mv                      # tiles left-right
    R1=np.roll(G,h//2,0)                  # seam at middle row
    mh=colmask(R1.transpose(1,0,2),G.transpose(1,0,2),b,feather).T[...,None]
    return np.clip(R1*(1-mh)+G*mh,0,255).astype(np.uint8)

if __name__=='__main__':
    src,dst=sys.argv[1],sys.argv[2]
    A=np.asarray(Image.open(src).convert('RGB'))
    Image.fromarray(fix(A)).save(dst)
