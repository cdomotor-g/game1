/*
 * The game's own 3D page run in Node, for a machine with no browser: jsdom for the page,
 * headless-gl for WebGL, @napi-rs/canvas for 2D. The page's own scripts run unchanged, so a
 * picture is what the game draws. It is not a browser: no layout, no sound, no phone.
 * README.md beside this says how to set it up.
 */
const fs=require('fs'),path=require('path'),{JSDOM,VirtualConsole}=require('jsdom'),C=require('@napi-rs/canvas'),createGL=require('gl');
/* GL2=<folder of a `gl` of version 10 or later> gives the page WebGL 2, as a phone or a desk has; without it the page falls back to WebGL 1. */
const createGL2=process.env.GL2?require(path.resolve(process.env.GL2)):null;
const DOCS=path.join(__dirname,'../../docs');
for(const f of fs.readdirSync(DOCS+'/book/fonts')) if(/ttf|otf|woff2?$/.test(f)) try{C.GlobalFonts.registerFromPath(DOCS+'/book/fonts/'+f)}catch(e){}
async function open(query,{w=1280,h=800,dpr=1,touch=false,store={},page='world/index.html'}={}){
  const vc=new VirtualConsole(); const errs=[]; vc.on('jsdomError',e=>errs.push(String(e.detail&&e.detail.stack||e.message).slice(0,600))); vc.on('error',(...a)=>errs.push(a.map(x=>x&&x.stack||String(x)).join(' ').slice(0,600))); vc.on('warn',()=>{});
  const html=fs.readFileSync(path.join(DOCS,page),'utf8');
  const scripts=[]; const bare=html.replace(/<script([^>]*)>([\s\S]*?)<\/script>/g,(m,a,b)=>{const s=/src="([^"]+)"/.exec(a);scripts.push(s?{src:s[1]}:{code:b});return '';});
  const dom=new JSDOM(bare,{url:`http://localhost/${page}${query}`,runScripts:'outside-only',pretendToBeVisual:false,virtualConsole:vc});
  const W=dom.window,D=W.document,dir=path.join(DOCS,path.dirname(page));
  for(const T of ['ArrayBuffer','DataView','Float32Array','Float64Array','Uint8Array','Uint8ClampedArray','Uint16Array','Uint32Array','Int8Array','Int16Array','Int32Array'])W[T]=globalThis[T];
  if(createGL2)W.WebGL2RenderingContext=createGL2.WebGL2RenderingContext;
  W.Path2D=C.Path2D;W.innerWidth=w;W.innerHeight=h;W.devicePixelRatio=dpr;
  const raf=[];let id=0;W.requestAnimationFrame=f=>{raf.push({id:++id,f});return id};W.cancelAnimationFrame=i=>{const k=raf.findIndex(x=>x.id===i);if(k>=0)raf.splice(k,1)};
  W.matchMedia=q=>({matches:touch&&/coarse|hover: none/.test(q),media:q,addListener(){},removeListener(){},addEventListener(){},removeEventListener(){}});
  W.ResizeObserver=class{observe(){}unobserve(){}disconnect(){}};W.IntersectionObserver=class{observe(){}unobserve(){}disconnect(){}};
  W.scrollTo=()=>{};if(!W.HTMLElement.prototype.scrollIntoView)W.HTMLElement.prototype.scrollIntoView=()=>{};
  if(touch)W.ontouchstart=null;
  for(const [k,v] of [['clientWidth',w],['clientHeight',h],['offsetWidth',w],['offsetHeight',h]])Object.defineProperty(W.HTMLCanvasElement.prototype,k,{configurable:true,get(){return v}});
  for(const [k,v] of [['clientWidth',w],['clientHeight',h]])Object.defineProperty(W.Element.prototype,k,{configurable:true,get(){return this===W.document.documentElement||this===W.document.body||(this.querySelector&&this.querySelector('canvas'))?v:0}});
  const gbr=W.Element.prototype.getBoundingClientRect;W.Element.prototype.getBoundingClientRect=function(){return this.tagName==='CANVAS'?{left:0,top:0,right:w,bottom:h,width:w,height:h,x:0,y:0}:gbr.call(this)};
  for(const[k,v]of Object.entries(store))W.localStorage.setItem(k,v);
  const file=u=>{const p=new URL(u,`http://localhost/${page}`);return path.join(DOCS,decodeURIComponent(p.pathname))};
  const blobs=new Map();let bn=0;W.URL.createObjectURL=b=>{const u='blob:x/'+(++bn);blobs.set(u,b);return u};W.URL.revokeObjectURL=()=>{};
  const bytes=async u=>{if(blobs.has(u)){const b=blobs.get(u);return Buffer.from(b.__buf||await new Response(b).arrayBuffer())}if(/^data:/.test(u))return Buffer.from(u.split(',')[1],/base64/.test(u.slice(0,60))?'base64':'utf8');return fs.promises.readFile(file(u))};
  W.Blob=class extends Blob{};W.fetch=async u=>{u=typeof u==='string'?u:u.url;let b;try{b=await bytes(u)}catch(e){return new Response('',{status:404})}return new Response(b)};
  W.Request=function(u){this.url=String(u)};W.Headers=Headers;W.Response=Response;W.TextDecoder=TextDecoder;W.TextEncoder=TextEncoder;W.ReadableStream=undefined;
  const px=im=>{const c=C.createCanvas(im.width,im.height);c.getContext('2d').drawImage(im,0,0);return c};
  W.createImageBitmap=async(b,o)=>{const im=b.__cv?b:await C.loadImage(Buffer.from(await new Response(b).arrayBuffer()));const c=im.__cv||px(im);let r=c;if(o&&o.imageOrientation==='flipY'){r=C.createCanvas(c.width,c.height);const x=r.getContext('2d');x.translate(0,c.height);x.scale(1,-1);x.drawImage(c,0,0)}return{width:r.width,height:r.height,__cv:r,close(){}}};
  Object.defineProperty(W.HTMLImageElement.prototype,'src',{configurable:true,get(){return this.__src||''},set(u){this.__src=String(u);bytes(this.__src).then(b=>C.loadImage(b)).then(im=>{this.__cv=px(im);this.__w=im.width;this.__h=im.height;this.dispatchEvent(new W.Event('load'))}).catch(()=>this.dispatchEvent(new W.Event('error')))}});
  for(const[k,p]of[['naturalWidth','__w'],['naturalHeight','__h'],['width','__w'],['height','__h']])Object.defineProperty(W.HTMLImageElement.prototype,k,{configurable:true,get(){return this[p]||0},set(){}});
  Object.defineProperty(W.HTMLImageElement.prototype,'complete',{configurable:true,get(){return!!this.__cv}});
  const back=el=>{if(!el)return el;if(el.__cv){if(el instanceof W.HTMLCanvasElement&&(el.__cv.width!==el.width||el.__cv.height!==el.height)){el.__cv.width=el.width;el.__cv.height=el.height}return el.__cv}return el};
  let glc=null;
  W.HTMLCanvasElement.prototype.getContext=function(kind,opt){
    if(kind==='2d'){if(!this.__cv){this.__cv=C.createCanvas(this.width,this.height);const cx=this.__cv.getContext('2d');const di=cx.drawImage.bind(cx);cx.drawImage=(i,...a)=>di(back(i),...a);const cp=cx.createPattern.bind(cx);cx.createPattern=(i,r)=>cp(back(i),r);this.__cx=cx;try{Object.defineProperty(cx,'canvas',{value:this})}catch(e){}
        let cw=this.width,ch=this.height;const self=this;for(const[k]of[['width'],['height']]){const d=Object.getOwnPropertyDescriptor(W.HTMLCanvasElement.prototype,k);Object.defineProperty(self,k,{configurable:true,get(){return d.get.call(self)},set(v){d.set.call(self,v);self.__cv[k]=v}})}}return this.__cx}
    if(kind!=='webgl'&&!(kind==='webgl2'&&createGL2))return null;
    if(this.__gl)return this.__gl;
    const A={preserveDrawingBuffer:true,antialias:true,stencil:true},two=kind==='webgl2',g=two?createGL2(this.width||w,this.height||h,A,{contextType:'webgl2'}):createGL(this.width||w,this.height||h,A);this.__gl=g;glc={el:this,g};
    const conv=i=>{if(!i)return i;if(ArrayBuffer.isView(i))return i;const c=back(i);const d=c.getContext('2d').getImageData(0,0,c.width,c.height);return{width:c.width,height:c.height,data:new Uint8Array(d.data.buffer.slice(0))}};
    const ti=g.texImage2D.bind(g),ts=g.texSubImage2D.bind(g);
    let flip=false,prem=false;const ps=g.pixelStorei.bind(g);g.pixelStorei=(p,v)=>{try{ps(p,v)}catch(e){}};
    g.texImage2D=(...a)=>{if(a.length===6){const s=conv(a[5]);return ti(a[0],a[1],a[2],s.width,s.height,0,a[3],a[4],a[4]===g.UNSIGNED_BYTE&&a[3]===g.RGBA?s.data:rgb(s,a[3],g))}return ti(...a)};
    g.texSubImage2D=(...a)=>{if(a.length===7){const s=conv(a[6]);return ts(a[0],a[1],a[2],a[3],s.width,s.height,a[4],a[5],rgb(s,a[4],g))}return ts(...a)};
    g.canvas=this;return g};
  const rgb=(s,f,g)=>{const n=f===g.RED?1:f===g.RG?2:0;if(n){const o=new Uint8Array(s.width*s.height*n);for(let i=0,j=0;i<s.data.length;i+=4)for(let k=0;k<n;k++)o[j++]=s.data[i+k];return o}if(f!==g.RGB)return s.data;const o=new Uint8Array(s.width*s.height*3);for(let i=0,j=0;i<s.data.length;i+=4){o[j++]=s.data[i];o[j++]=s.data[i+1];o[j++]=s.data[i+2]}return o};
  W.HTMLCanvasElement.prototype.toDataURL=function(t){return this.__cv?this.__cv.toDataURL(t):'data:,'};
  const isScript=n=>n&&n.tagName==='SCRIPT'&&n.getAttribute('src');
  const run=(n)=>{setTimeout(()=>{try{W.eval(fs.readFileSync(file(n.getAttribute('src')),'utf8')+'\n//# sourceURL='+n.getAttribute('src'));n.onload&&n.onload();n.dispatchEvent(new W.Event('load'))}catch(e){errs.push('script '+n.getAttribute('src')+' '+e.message);n.onerror&&n.onerror(e)}},0)};
  for(const m of['appendChild','insertBefore']){const o=W.Node.prototype[m];W.Node.prototype[m]=function(n,...r){const x=o.call(this,n,...r);if(isScript(n))run(n);return x}}
  /* XHR for loaders: three uses fetch through FileLoader */
  let now=0;
  /* A browser's WebGL 2 turns a texture's sRGB paint into light as it is read. This WebGL cannot, so three converts the picture
   * itself, but only a picture whose type it knows: a model file's pictures came through as they were, and everybody painted by a
   * file looked pale and misted over (Corin, the peasant and the ranger alike) while everything drawn in the page looked right.
   * Every picture is converted here, whatever it is, and its alpha is left alone, as a browser leaves it. */
  const LIN=Uint8ClampedArray.from({length:256},(_,i)=>{const v=i/255;return Math.round(255*(v<=0.04045?v/12.92:((v+0.055)/1.055)**2.4))});
  const linear=i=>{if(i.data&&i.data.length){const q=i.data.slice(0);for(let k=0;k<q.length;k++)if(k%4<3)q[k]=LIN[q[k]];return{data:q,width:i.width,height:i.height}}const c=back(i),r=C.createCanvas(c.width,c.height),x=r.getContext('2d');x.drawImage(c,0,0);const d=x.getImageData(0,0,c.width,c.height),q=d.data;for(let k=0;k<q.length;k+=4){q[k]=LIN[q[k]];q[k+1]=LIN[q[k+1]];q[k+2]=LIN[q[k+2]]}x.putImageData(d,0,0);return{width:c.width,height:c.height,__cv:r}};
  for(const s of scripts){if(s.src&&/fresh/.test(s.src))continue;const code=s.src?fs.readFileSync(path.join(dir,s.src.split('?')[0]),'utf8'):s.code;try{W.eval(code+`\n//# sourceURL=${s.src||'inline'}`)}catch(e){errs.push(`${s.src||'inline'}: ${e.stack.slice(0,500)}`)}
    if(s.src&&/three\.min/.test(s.src)&&W.THREE&&!createGL2)W.THREE.ImageUtils.sRGBToLinear=linear}
  const pump=async(n=1,ms=30)=>{for(let k=0;k<n;k++){const l=raf.splice(0);if(glc){const E=glc.g.getExtension('STACKGL_resize_drawingbuffer');if(glc.g.drawingBufferWidth!==glc.el.width||glc.g.drawingBufferHeight!==glc.el.height)E.resize(glc.el.width,glc.el.height)}const t=W.performance.now();for(const x of l)try{x.f(t)}catch(e){errs.push('raf '+e.stack.slice(0,500))}await new Promise(r=>setTimeout(r,ms))}};
  const png=(out)=>{const g=glc.g,ww=g.drawingBufferWidth,hh=g.drawingBufferHeight,b=new Uint8Array(ww*hh*4);g.readPixels(0,0,ww,hh,g.RGBA,g.UNSIGNED_BYTE,b);const c=C.createCanvas(ww,hh),x=c.getContext('2d'),d=x.createImageData(ww,hh);for(let y=0;y<hh;y++)d.data.set(b.subarray((hh-1-y)*ww*4,(hh-y)*ww*4),y*ww*4);for(let i=3;i<d.data.length;i+=4)d.data[i]=255;x.putImageData(d,0,0);if(out)fs.writeFileSync(out,c.toBuffer('image/png'));return c};
  return{W,D,errs,pump,png,raf,gl:()=>glc};
}
module.exports={open,C};
