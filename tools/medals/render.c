/* Path tracer for a height field seen from above with a slight tilt: metal, cloth and board.
   gcc -O3 -march=native -ffast-math -fopenmp -shared -fPIC render.c -o render.so -lm */
#include <math.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
typedef struct{float x,y,z;}V;
static inline V v(float x,float y,float z){V a={x,y,z};return a;}
static inline V add(V a,V b){return v(a.x+b.x,a.y+b.y,a.z+b.z);}
static inline V mul(V a,float s){return v(a.x*s,a.y*s,a.z*s);}
static inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline V nor(V a){return mul(a,1/sqrtf(dot(a,a)+1e-20f));}
static inline V cross(V a,V b){return v(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);}
static inline uint32_t rn(uint32_t*s){uint32_t x=*s;x^=x<<13;x^=x>>17;x^=x<<5;return *s=x;}
static inline float rf(uint32_t*s){return (rn(s)>>8)*(1.f/16777216.f);}
/* exact squared distance transform */
static void dt1(const float*f,float*d,int*w,float*z,int n){int k=0;w[0]=0;z[0]=-1e20f;z[1]=1e20f;
 for(int q=1;q<n;q++){float s;for(;;){int r=w[k];s=((f[q]+(float)q*q)-(f[r]+(float)r*r))/(2.f*(q-r));if(s<=z[k]&&k>0)k--;else break;}
  if(s<=z[k]){k=0;w[0]=q;z[0]=-1e20f;z[1]=1e20f;}else{k++;w[k]=q;z[k]=s;z[k+1]=1e20f;}}
 k=0;for(int q=0;q<n;q++){while(z[k+1]<q)k++;int r=w[k];d[q]=(float)(q-r)*(q-r)+f[r];}}
void edt(const uint8_t*m,float*o,int W,int H){
 #pragma omp parallel
 {int N=W>H?W:H;float*f=malloc(4*(N+2)),*d=malloc(4*(N+2)),*z=malloc(4*(N+2));int*w=malloc(4*(N+2));
 #pragma omp for
 for(int x=0;x<W;x++){for(int y=0;y<H;y++)f[y]=m[y*W+x]?1e10f:0;dt1(f,d,w,z,H);for(int y=0;y<H;y++)o[y*W+x]=d[y];}
 #pragma omp for
 for(int y=0;y<H;y++){memcpy(f,o+y*W,4*W);dt1(f,d,w,z,W);for(int x=0;x<W;x++)o[y*W+x]=sqrtf(d[x]);}
 free(f);free(d);free(z);free(w);}}
static int W,H;static const float*hf;static float zmax;static float*mip;static int mw,mh;
#define B 16
static inline float hh(float x,float y){if(x<0)x=0;if(y<0)y=0;if(x>W-1.001f)x=W-1.001f;if(y>H-1.001f)y=H-1.001f;int i=x,j=y;float a=x-i,b=y-j;const float*p=hf+j*W+i;
 return (p[0]*(1-a)+p[1]*a)*(1-b)+(p[W]*(1-a)+p[W+1]*a)*b;}
/* march in pixel units; o above the surface. returns t or -1 */
static float hit(V o,V d){float hz=sqrtf(d.x*d.x+d.y*d.y);float t=0;
 if(o.z>zmax){if(d.z>=0)return -1;t=(zmax-o.z)/d.z;}
 if(hz<1e-4f){return d.z<0?t+(o.z+d.z*t-hh(o.x,o.y))/-d.z:-1;}
 float st=0.7f/hz;if(st>4)st=4;float pt=t;
 for(int k=0;k<4000;k++){float x=o.x+d.x*t,y=o.y+d.y*t,z=o.z+d.z*t;
  if(z>zmax&&d.z>=0)return -1;if(x<-40||y<-40||x>W+40||y>H+40)return -1;
  int bx=(int)x/B,by=(int)y/B;
  if(x>=0&&y>=0&&x<W&&y<H){float mz=mip[by*mw+bx];float zl=z;
   if(zl>mz){ /* skip to the edge of the block, or down to its top */
    float tx=d.x>0?((bx+1)*B-x)/d.x:d.x<0?(bx*B-x)/d.x:1e9f,ty=d.y>0?((by+1)*B-y)/d.y:d.y<0?(by*B-y)/d.y:1e9f;float s=tx<ty?tx:ty;
    if(d.z<0){float tz=(mz-z)/d.z;if(tz<s)s=tz;}
    pt=t;t+=s+0.01f;continue;}}
  if(z<hh(x,y)){float a=pt,b=t;for(int i=0;i<12;i++){float m=.5f*(a+b);if(o.z+d.z*m<hh(o.x+d.x*m,o.y+d.y*m))b=m;else a=m;}return a;}
  pt=t;t+=st;}
 return -1;}
static V env(V d){ /* a dim room with a tall window upper left, a small warm lamp right, a bright card overhead */
 float up=d.z;V c=v(.10f+.10f*up,.105f+.105f*up,.12f+.12f*up);
 V w=nor(v(-.62f,-.55f,.62f));V r=nor(v(.55f,.62f,0));float a=dot(d,w);
 if(a>.0f){V u=nor(cross(v(0,0,1),w)),q=cross(w,u);float x=dot(d,u)/a,y=dot(d,q)/a;
  float ex=fabsf(x)-.42f,ey=fabsf(y)-.55f,e=fmaxf(ex,ey);float s=1/(1+expf(e*28));
  float bar=1-.55f*(fabsf(x)<.022f||fabsf(y-.05f)<.022f);c=add(c,mul(v(7.6f,7.3f,6.9f),s*bar));}
 V l=nor(v(.85f,-.12f,.46f));float b=dot(d,l);if(b>0)c=add(c,mul(v(3.4f,2.35f,1.35f),expf((b-1)*30)));
 V l2=nor(v(.1f,.86f,.42f));b=dot(d,l2);if(b>0)c=add(c,mul(v(.62f,.72f,.9f),expf((b-1)*9)));
 if(up>.93f)c=add(c,mul(v(.5f,.5f,.52f),(up-.93f)*8));
 return c;}
/* mat: per pixel r,g,b,rough,metal ; nrm: extra bump height added for normals only */
void render(const float*h,const float*bump,const float*mat,int w,int hh_,float*out,int ow,int oh,float ox,float oy,float sc,float tilt,int spp,int depth,int seed){
 W=w;H=hh_;hf=h;zmax=0;for(long i=0;i<(long)W*H;i++)if(h[i]>zmax)zmax=h[i];zmax+=.5f;
 mw=(W+B-1)/B;mh=(H+B-1)/B;mip=malloc(4*mw*mh);
 for(int j=0;j<mh;j++)for(int i=0;i<mw;i++){float m=0;for(int y=j*B-1;y<=(j+1)*B;y++)for(int x=i*B-1;x<=(i+1)*B;x++)if(x>=0&&y>=0&&x<W&&y<H&&h[y*W+x]>m)m=h[y*W+x];mip[j*mw+i]=m+.01f;}
 V dir=nor(v(0,-tilt,-1));
 #pragma omp parallel for schedule(dynamic,8)
 for(int py=0;py<oh;py++)for(int px=0;px<ow;px++){uint32_t s=(py*73856093u)^(px*19349663u)^(seed*83492791u)^0x9e3779b9u;if(!s)s=1;for(int i=0;i<4;i++)rn(&s);
  V acc=v(0,0,0);
  for(int k=0;k<spp;k++){float x=ox+(px+rf(&s))*sc,y=oy+(py+rf(&s))*sc;V d=dir;V o=v(x,y-d.y*(zmax+1)/-d.z,zmax+1);
   V thr=v(1,1,1),L=v(0,0,0);
   for(int b=0;b<=depth;b++){float t=hit(o,d);if(t<0){V e=env(d);float cl=b?9.f:20.f;L=add(L,v(thr.x*fminf(e.x,cl),thr.y*fminf(e.y,cl),thr.z*fminf(e.z,cl)));break;}
    if(b==depth){break;}
    V p=add(o,mul(d,t));float X=p.x<1?1:p.x>W-3?W-3:p.x,Y=p.y<1?1:p.y>H-3?H-3:p.y;
    int ix=X,iy=Y;float fx=X-ix,fy=Y-iy;
    #define G(a) (((a)[iy*W+ix]*(1-fx)+(a)[iy*W+ix+1]*fx)*(1-fy)+((a)[(iy+1)*W+ix]*(1-fx)+(a)[(iy+1)*W+ix+1]*fx)*fy)
    float g[4]={0};{int q[4][2]={{1,0},{-1,0},{0,1},{0,-1}};for(int c=0;c<4;c++){int jx=ix+q[c][0],jy=iy+q[c][1];long a=(long)jy*W+jx;
      float u=(h[a]+bump[a])*(1-fx)+(h[a+1]+bump[a+1])*fx,w2=(h[a+W]+bump[a+W])*(1-fx)+(h[a+W+1]+bump[a+W+1])*fx;g[c]=u*(1-fy)+w2*fy;}}
    V n=nor(v((g[1]-g[0])*.5f,(g[3]-g[2])*.5f,1));
    const float*m=mat+5*((long)iy*W+ix);V col=v(m[0],m[1],m[2]);float ro=m[3],me=m[4];
    V wo=mul(d,-1);float nv=dot(n,wo);if(nv<.02f){n=nor(add(n,mul(wo,.03f-nv)));nv=dot(n,wo);}
    V T=nor(fabsf(n.z)<.9f?cross(n,v(0,0,1)):cross(n,v(1,0,0))),Bt=cross(n,T);
    float u1=rf(&s),u2=6.2831853f*rf(&s);
    me=rf(&s)<me?1.f:0.f;float ps=me>.5f?1.f:.12f;
    if(rf(&s)<ps){float a=ro*ro;float ct=sqrtf((1-u1)/(1+(a*a-1)*u1)),st=sqrtf(fmaxf(0,1-ct*ct));
     V hv=add(add(mul(T,st*cosf(u2)),mul(Bt,st*sinf(u2))),mul(n,ct));float vh=dot(wo,hv);if(vh<=0)break;
     V wi=add(mul(hv,2*vh),mul(wo,-1));float nl=dot(n,wi);if(nl<=0){break;}
     float kk=a*.5f,gg=(nl/(nl*(1-kk)+kk))*(nv/(nv*(1-kk)+kk));float wgt=gg*vh/(nv*ct+1e-5f);if(wgt>2)wgt=2;
     float f5=powf(1-vh,5);V F=me>.5f?v(col.x+(1-col.x)*f5,col.y+(1-col.y)*f5,col.z+(1-col.z)*f5):mul(v(1,1,1),(.035f+.4f*f5)/ps);
     thr=v(thr.x*F.x*wgt,thr.y*F.y*wgt,thr.z*F.z*wgt);d=wi;
    }else{float r=sqrtf(u1),z=sqrtf(1-u1);d=add(add(mul(T,r*cosf(u2)),mul(Bt,r*sinf(u2))),mul(n,z));thr=v(thr.x*col.x,thr.y*col.y,thr.z*col.z);}
    if(d.z<=0&&0)break;
    o=add(p,mul(v(0,0,1),.12f));o=add(o,mul(n,.25f));if(o.z<hh(o.x,o.y)+.05f)o.z=hh(o.x,o.y)+.05f;}
   acc=add(acc,L);}
  float*q=out+3*((long)py*ow+px);q[0]=acc.x/spp;q[1]=acc.y/spp;q[2]=acc.z/spp;}
 free(mip);}
