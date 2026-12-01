/* R2 structural sample. Local millimetres are scaled uniformly for rendering. */
(() => {
  "use strict";
  const snapshot = window.R2Snapshot;
  const objects = snapshot.objects;
  const layers = [
    {key:"beam", label:"梁", colors:{A:"#B8AD9D", B:"#A1B6C4", C:"#A1B2BC"}},
    {key:"slab", label:"板", colors:{A:"#E5DCCB", B:"#ADBFC9", C:"#CFD9DB"}},
    {key:"wall", label:"墙", colors:{A:"#CFC2AC", B:"#A3BBB7", C:"#B5C3C6"}},
    {key:"column", label:"柱", colors:{A:"#AF9B80", B:"#C6CEB5", C:"#92A4AE"}},
    {key:"foundation", label:"基础", colors:{A:"#B6A18A", B:"#81939D", C:"#9EAEB5"}},
    {key:"stair", label:"楼梯", colors:{A:"#C88E75", B:"#9FBBA9", C:"#A49481"}}
  ];
  const settings = {
    A:{select:"#C66134", edge:"#574333", edgeAlpha:.26, shade:.31},
    B:{select:"#D5F57A", edge:"#15242A", edgeAlpha:.47, shade:.39},
    C:{select:"#CB622F", edge:"#334954", edgeAlpha:.45, shade:.29}
  };
  const initial = {yaw:.51, pitch:.53};
  const scaleWorld = 60000;
  const dot = (a,b) => a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
  const cross = (a,b) => [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
  const delta = (a,b) => a.map((n,i)=>n-b[i]);
  const unit = v => {const s=Math.hypot(...v)||1; return v.map(x=>x/s)};
  const rgb = hex => [1,3,5].map(i=>parseInt(hex.slice(i,i+2),16)/255);
  const clamp = (x,lo,hi) => Math.max(lo,Math.min(hi,x));
  const axesFor = (yaw,pitch) => {
    const cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch);
    return {right:[cy,-sy,0],up:[sy*sp,cy*sp,cp],front:[-sy*cp,-cy*cp,sp]};
  };
  const corners = [];
  const scene = [];
  const byId = new Map();
  const packed = {triangles:[],edges:[]};
  // Keep creases and boundaries. The two triangles of a planar cap never get an artificial diagonal.
  for (const layer of layers) {
    layer.count=0;
    layer.ranges={};
    const starts = {triangles:packed.triangles.length/7, edges:packed.edges.length/7};
    for (const o of Object.values(objects).filter(o=>o.layer===layer.key)) {
      const index=scene.length+1, firstTriangle=packed.triangles.length/7;
      const verts=o.vertices.map(p=>[(p[0]-29100)/scaleWorld,(p[1]-13500)/scaleWorld,p[2]/scaleWorld]);
      const faces=[], edges=new Map();
      for (const poly of o.polys) {
        const face=poly.map(i=>verts[i]);
        const normal=unit(cross(delta(face[1],face[0]),delta(face[2],face[0])));
        faces.push({points:face, normal});
        for (let i=1;i<face.length-1;i++)
          for (const p of [face[0],face[i],face[i+1]]) packed.triangles.push(...p,...normal,index);
        for (let i=0;i<poly.length;i++) {
          const a=poly[i],b=poly[(i+1)%poly.length];
          const k=a<b ? a+":"+b : b+":"+a;
          if (!edges.has(k)) edges.set(k,{a,b,normals:[]});
          edges.get(k).normals.push(normal);
        }
      }
      const creases=[];
      for (const {a,b,normals} of edges.values()) {
        if(normals.length===2 && Math.abs(dot(normals[0],normals[1]))>.998) continue;
        creases.push([verts[a],verts[b]]);
        for (const p of [verts[a],verts[b]]) packed.edges.push(...p,...normals[0],index);
      }
      scene.push({o,index,verts,faces,creases,firstTriangle,triangleCount:packed.triangles.length/7-firstTriangle});
      byId.set(o.id,scene[scene.length-1]);
      corners.push(...verts);layer.count++;
    }
    for (const kind of ["triangles","edges"])
      layer.ranges[kind]=[starts[kind],packed[kind].length/7-starts[kind]];
  }
  const floorZ = -6950/scaleWorld;
  const ground=[];
  for (const p of [[-1,-1],[1,-1],[1,1],[-1,-1],[1,1],[-1,1]]) ground.push(...p,floorZ,0,0,1,-1);

  const worldVertex = `
    attribute vec3 position, normal;
    attribute float objectId;
    uniform vec3 right, up, front;
    uniform vec2 scaleXY, offsetXY;
    uniform float edgeBias;
    varying vec3 world, n;
    varying float id;
    void main() {
      world=position; n=normal; id=objectId;
      vec2 screen=vec2(dot(position,right),dot(position,up))*scaleXY + offsetXY;
      gl_Position=vec4(screen,-1.35*dot(position,front)+edgeBias,1.0);
    }`;
  const shadowPosition = `
    vec3 lightCoord(vec3 p) {
      return vec3((p.xy+p.z*vec2(.43,.36))*vec2(1.66,2.73),-4.0*p.z);
    }`;
  const shadowVertex = `attribute vec3 position;
    ${shadowPosition}
    void main(){ gl_Position=vec4(lightCoord(position),1.0); }`;
  const shadowFrag = `precision highp float;
    void main(){ float d=gl_FragCoord.z; gl_FragColor=vec4(floor(d*255.)/255.,fract(d*255.),0.,1.); }`;
  const worldFrag = `precision highp float;
    varying vec3 world, n;
    varying float id;
    uniform vec3 base, ink, accent;
    uniform float selected, hoverId, shade, edgeAlpha, shadowTexel;
    uniform int pass;
    uniform sampler2D shadowMap;
    ${shadowPosition}
    float shadowSample(vec2 uv, float z, vec2 offset, float r) {
      vec2 rg=texture2D(shadowMap,uv+offset*r*shadowTexel).rg;
      return step(rg.x+rg.y/255., z);
    }
    float occlusion(float radius) {
      vec3 coord=lightCoord(world)*.5+.5;
      if(shadowTexel<=0. || min(coord.x,coord.y)<0. || max(coord.x,coord.y)>1.)return 0.;
      float z=coord.z-.00052-(1.-abs(n.z))*.00155;
      float t=shadowSample(coord.xy,z,vec2(0.,0.),radius)*2.;
      t+=shadowSample(coord.xy,z,vec2(.71,.71),radius);
      t+=shadowSample(coord.xy,z,vec2(-.71,.71),radius);
      t+=shadowSample(coord.xy,z,vec2(-.71,-.71),radius);
      t+=shadowSample(coord.xy,z,vec2(.71,-.71),radius);
      t+=shadowSample(coord.xy,z,vec2(1.25,0.),radius);
      t+=shadowSample(coord.xy,z,vec2(-1.25,0.),radius);
      t+=shadowSample(coord.xy,z,vec2(0.,1.25),radius);
      t+=shadowSample(coord.xy,z,vec2(0.,-1.25),radius);
      return t*.1;
    }
    void main() {
      if(pass==2){
        float a=.19*occlusion(7.5);
        if(a<.005)discard;
        gl_FragColor=vec4(ink,a); return;
      }
      float active=1.-step(.45,abs(id-selected));
      if(pass==1) {
        gl_FragColor=vec4(mix(ink,accent*.55,active),mix(edgeAlpha,.88,active));return;
      }
      vec3 material=mix(base,accent,active);
      float hovered=(1.-step(.45,abs(id-hoverId)))*(1.-active);
      material=mix(material,accent,.26*hovered);
      float diffuse=max(0.,dot(normalize(n),normalize(vec3(-.57,-.34,.97))));
      float ambient=.738+.075*n.z+.025*n.x-.035*n.y;
      float light=ambient+.265*diffuse;
      float shadowAmount=occlusion(2.4);
      float variation=1.+(fract(id*.381966)-.5)*.045;
      gl_FragColor=vec4(material*light*variation*(1.-shade*shadowAmount),1.);
    }`;

  function graphics(canvas) {
    const gl=canvas.getContext("webgl",{alpha:true,antialias:true,premultipliedAlpha:true,depth:true,stencil:false});
    if(!gl) return null;
    const buffers=[],programs=[];
    function program(vsrc,fsrc) {
      const prog=gl.createProgram();
      for (const [type,src] of [[gl.VERTEX_SHADER,vsrc],[gl.FRAGMENT_SHADER,fsrc]]) {
        const shader=gl.createShader(type);
        gl.shaderSource(shader,src);gl.compileShader(shader);
        if(!gl.getShaderParameter(shader,gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(shader));
        gl.attachShader(prog,shader);gl.deleteShader(shader);
      }
      for(const [i,name] of ["position","normal","objectId"].entries())gl.bindAttribLocation(prog,i,name);
      gl.linkProgram(prog);
      if(!gl.getProgramParameter(prog,gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(prog));
      const uniforms={}, attributes={};
      for(let i=0;i<gl.getProgramParameter(prog,gl.ACTIVE_UNIFORMS);i++){
        const name=gl.getActiveUniform(prog,i).name; uniforms[name]=gl.getUniformLocation(prog,name);
      }
      for (const a of ["position","normal","objectId"]) attributes[a]=gl.getAttribLocation(prog,a);
      programs.push(prog);
      return {prog,u:uniforms,a:attributes};
    }
    const render=program(worldVertex,worldFrag),shadow=program(shadowVertex,shadowFrag);
    function upload(data) {
      const buf=gl.createBuffer();buffers.push(buf);
      gl.bindBuffer(gl.ARRAY_BUFFER,buf);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(data),gl.STATIC_DRAW);
      return buf;
    }
    const tri=upload(packed.triangles),lines=upload(packed.edges),plane=upload(ground);
    const size=Math.min(2048,gl.getParameter(gl.MAX_TEXTURE_SIZE),gl.getParameter(gl.MAX_RENDERBUFFER_SIZE));
    const tex=gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D,tex);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,size,size,0,gl.RGBA,gl.UNSIGNED_BYTE,null);
    for(const [key,value] of [[gl.TEXTURE_MIN_FILTER,gl.NEAREST],[gl.TEXTURE_MAG_FILTER,gl.NEAREST],[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE]])
      gl.texParameteri(gl.TEXTURE_2D,key,value);
    const depth=gl.createRenderbuffer(),fbo=gl.createFramebuffer();
    gl.bindRenderbuffer(gl.RENDERBUFFER,depth);gl.renderbufferStorage(gl.RENDERBUFFER,gl.DEPTH_COMPONENT16,size,size);
    gl.bindFramebuffer(gl.FRAMEBUFFER,fbo);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,tex,0);
    gl.framebufferRenderbuffer(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.RENDERBUFFER,depth);
    const shadowReady=gl.checkFramebufferStatus(gl.FRAMEBUFFER)===gl.FRAMEBUFFER_COMPLETE;
    gl.bindFramebuffer(gl.FRAMEBUFFER,null);
    function bind(p,buffer) {
      gl.bindBuffer(gl.ARRAY_BUFFER,buffer);
      for(const [attr,components,offset] of [["position",3,0],["normal",3,12],["objectId",1,24]]) {
        const loc=p.a[attr];if(loc<0)continue;
        gl.enableVertexAttribArray(loc);gl.vertexAttribPointer(loc,components,gl.FLOAT,false,28,offset);
      }
    }
    function drawLayers(visible,kind,mode) {
      for(const l of layers) if(visible.has(l.key)) gl.drawArrays(mode,...l.ranges[kind]);
    }
    function shadowPass(visible) {
      gl.disableVertexAttribArray(1);gl.disableVertexAttribArray(2);
      gl.useProgram(shadow.prog);bind(shadow,tri);
      gl.bindTexture(gl.TEXTURE_2D,null);
      gl.bindFramebuffer(gl.FRAMEBUFFER,fbo);gl.viewport(0,0,size,size);
      gl.disable(gl.BLEND);gl.disable(gl.DITHER);gl.enable(gl.DEPTH_TEST);gl.depthMask(true);
      gl.clearColor(1,1,1,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
      drawLayers(visible,"triangles",gl.TRIANGLES);
      gl.bindFramebuffer(gl.FRAMEBUFFER,null);
    }
    return {
      paint(v,visible,theme,selected,hover,dirty,materials) {
        if(dirty && shadowReady) shadowPass(visible);
        const t=settings[theme],u=render.u;
        gl.viewport(0,0,canvas.width,canvas.height);gl.clearColor(0,0,0,0);gl.depthMask(true);
        gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
        gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LEQUAL);
        gl.useProgram(render.prog);gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,tex);
        gl.uniform1i(u.shadowMap,0);gl.uniform1f(u.shadowTexel,shadowReady?1/size:0);
        gl.uniform3fv(u.right,v.axes.right);gl.uniform3fv(u.up,v.axes.up);gl.uniform3fv(u.front,v.axes.front);
        gl.uniform2f(u.scaleXY,2*v.s/v.w,2*v.s/v.h);
        gl.uniform2f(u.offsetXY,2*v.x/v.w-1,1-2*v.y/v.h);
        gl.uniform1f(u.selected,selected);gl.uniform1f(u.hoverId,hover);
        gl.uniform1f(u.shade,t.shade);gl.uniform1f(u.edgeAlpha,t.edgeAlpha);
        gl.uniform3fv(u.ink,rgb(t.edge));gl.uniform3fv(u.accent,rgb(t.select));
        gl.uniform1f(u.edgeBias,0);
        gl.enable(gl.BLEND);gl.blendFuncSeparate(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA,gl.ONE,gl.ONE_MINUS_SRC_ALPHA);
        gl.uniform1i(u.pass,2);bind(render,plane);gl.depthMask(false);gl.drawArrays(gl.TRIANGLES,0,6);
        gl.depthMask(true);gl.disable(gl.BLEND);
        bind(render,tri);gl.uniform1i(u.pass,0);
        for(const l of layers) if(visible.has(l.key)) {
          const ranges=materials.ranges.get(l.key);
          if (ranges) {
            for (const range of ranges) {
              gl.uniform3fv(u.base,range.color || rgb(l.colors[theme]));
              gl.drawArrays(gl.TRIANGLES,range.start,range.count);
            }
          } else {
            gl.uniform3fv(u.base,rgb(l.colors[theme]));
            gl.drawArrays(gl.TRIANGLES,...l.ranges.triangles);
          }
        }
        bind(render,lines);gl.uniform1i(u.pass,1);gl.uniform1f(u.edgeBias,-.00009);
        gl.enable(gl.BLEND);gl.depthMask(false);
        drawLayers(visible,"edges",gl.LINES);gl.depthMask(true);
      },
      dispose(){
        for(const i of [0,1,2])gl.disableVertexAttribArray(i);
        buffers.forEach(x=>gl.deleteBuffer(x));programs.forEach(x=>gl.deleteProgram(x));
        gl.deleteTexture(tex);gl.deleteFramebuffer(fbo);gl.deleteRenderbuffer(depth);
      }
    };
  }

  function projectPoint(p,v) {
    return [v.x+v.s*dot(p,v.axes.right),v.y-v.s*dot(p,v.axes.up),dot(p,v.axes.front)];
  }
  function softwareGraphics(canvas) {
    const ctx=canvas.getContext("2d");
    function path(points) {
      ctx.beginPath();ctx.moveTo(points[0][0],points[0][1]);
      for(const p of points.slice(1))ctx.lineTo(p[0],p[1]);
      ctx.closePath();
    }
    return {
      paint(v,visible,theme,selected,hover,dirty,materials) {
        const t=settings[theme];
        ctx.setTransform(canvas.width/v.w,0,0,canvas.height/v.h,0,0);
        ctx.clearRect(0,0,v.w,v.h);
        const polys=[];
        for(const item of scene) if(visible.has(item.o.layer)) {
          const layer=layers.find(l=>l.key===item.o.layer);
          const color=rgb(item.index===selected || item.index===hover ? t.select : materials.colors[item.o.id] || layer.colors[theme]);
          for(const face of item.faces) {
            const projected=face.points.map(p=>projectPoint(p,v));
            const light=.72+.08*face.normal[2]+.27*Math.max(0,dot(face.normal,[-.48,-.29,.82]));
            const depth=projected.reduce((q,p)=>q+p[2],0)/projected.length;
            polys.push({projected,depth,color:"rgb("+color.map(x=>Math.round(255*clamp(x*light,0,1))).join(",")+")"});
          }
        }
        polys.sort((a,b)=>a.depth-b.depth);ctx.lineWidth=.55;
        for(const p of polys) {
          path(p.projected);ctx.fillStyle=p.color;ctx.fill();
          ctx.globalAlpha=t.edgeAlpha*.75;ctx.strokeStyle=t.edge;ctx.stroke();ctx.globalAlpha=1;
        }
      },
      dispose(){}
    };
  }
  // A depth-tested triangle hit also works with WebGL disabled. Returned coordinates are canvas CSS pixels.
  function objectAt(point,v,visible) {
    let hit=null,best=-Infinity;
    const [x,y]=point;
    for(const item of scene) {
      if(!visible.has(item.o.layer))continue;
      const points=item.verts.map(p=>projectPoint(p,v));
      let minX=Infinity,maxX=-Infinity,minY=Infinity,maxY=-Infinity;
      for (const p of points) {
        minX=Math.min(minX,p[0]);maxX=Math.max(maxX,p[0]);
        minY=Math.min(minY,p[1]);maxY=Math.max(maxY,p[1]);
      }
      if(x<minX || x>maxX || y<minY || y>maxY)continue;
      for(const poly of item.o.polys) {
        const a=points[poly[0]];
        for(let i=1;i<poly.length-1;i++){
          const b=points[poly[i]],c=points[poly[i+1]];
          const bx=b[0]-a[0],by=b[1]-a[1],cx=c[0]-a[0],cy=c[1]-a[1];
          const det=bx*cy-by*cx;
          if(Math.abs(det)<1e-7)continue;
          const dx=x-a[0],dy=y-a[1],s=(dx*cy-dy*cx)/det,t=(bx*dy-by*dx)/det;
          if(s<0 || t<0 || s+t>1)continue;
          const z=a[2]+s*(b[2]-a[2])+t*(c[2]-a[2]);
          if(z>=best){best=z;hit=item.o}
        }
      }
    }
    return hit;
  }
  function extent(axes) {
    let x0=Infinity,x1=-Infinity,y0=Infinity,y1=-Infinity;
    for(const p of corners) {
      const u=dot(p,axes.right),v=dot(p,axes.up);
      x0=Math.min(x0,u);x1=Math.max(x1,u);y0=Math.min(y0,v);y1=Math.max(y1,v);
    }
    return {w:x1-x0,h:y1-y0,cx:(x0+x1)/2,cy:(y0+y1)/2};
  }
  function create(canvas,options={}) {
    const glRenderer=graphics(canvas);
    let renderer=glRenderer||softwareGraphics(canvas);
    let theme=String(options.theme||"A").toUpperCase(),mode="orbit",angle="iso";
    let yaw=initial.yaw,pitch=initial.pitch,zoom=1,panX=0,panY=0;
    let fit=extent(axesFor(yaw,pitch)),selected=null,hover=null,shadowDirty=true;
    let frame=0,hoverFrame=0,pendingPoint=null,disposed=false,contextLost=false;
    let visible=new Set(layers.map(l=>l.key));
    let materials={colors:{},ranges:new Map()};
    const listeners=[],pointers=new Map();
    canvas.style.touchAction="none";
    if(!canvas.hasAttribute("tabindex"))canvas.tabIndex=0;
    if(!canvas.hasAttribute("aria-label"))canvas.setAttribute("aria-label","一层结构三维模型，方向键旋转，Shift 加方向键平移，加减号缩放，Home 复位");
    if (!settings[theme]) theme="A";
    // Pan is retained in projected model units, so opening a second pane keeps the same centre.
    function metrics(){
      const w=canvas.clientWidth||1,h=canvas.clientHeight||1;
      const s=Math.min(w*.921/fit.w,h*.832/fit.h)*zoom;
      return {w,h,s,x:w/2+(panX-fit.cx)*s,y:h/2+(fit.cy+panY)*s,axes:axesFor(yaw,pitch)};
    }
    function getCamera(){
      const a=axesFor(yaw,pitch);
      const scale=metrics().s;
      return {yaw,pitch,zoom,pan:[panX*scale,panY*scale],view:angle,
        axes:{x:[a.right[0],-a.up[0]],y:[a.right[1],-a.up[1]],z:[a.right[2],-a.up[2]]}};
    }
    function paint(){
      frame=0;if(disposed || contextLost || !canvas.clientWidth || !canvas.clientHeight)return;
      const v=metrics(),dpr=Math.min(2.5,window.devicePixelRatio||1);
      const w=Math.round(v.w*dpr),h=Math.round(v.h*dpr);
      if(canvas.width!==w)canvas.width=w;
      if(canvas.height!==h)canvas.height=h;
      renderer.paint(v,visible,theme,byId.get(selected)?.index||0,byId.get(hover)?.index||0,shadowDirty,materials);
      shadowDirty=false;
    }
    const invalidate=()=>{if(!frame && !disposed)frame=requestAnimationFrame(paint)};
    function resetView(next) {
      angle=next==="plan"||next==="front"?next:"iso";
      yaw=angle==="iso"?initial.yaw:0;
      pitch=angle==="iso"?initial.pitch:angle==="plan"?Math.PI/2:0;
      fit=extent(axesFor(yaw,pitch));zoom=1;panX=0;panY=0;
      changed();
    }
    function changed(){hover=null;invalidate();options.onCamera?.(getCamera())}
    function setSelection(id) {
      const item=byId.get(id);
      selected=item && visible.has(item.o.layer)?item.o.id:null;
      invalidate();options.onSelect?.(selected?objects[selected]:null);
    }
    function zoomBy(factor,point) {
      if(!(factor>0) || !Number.isFinite(factor))return;
      const old=zoom;zoom=clamp(old*factor,.25,20);
      const v=metrics(),r=zoom/old;
      const dx=point?point[0]-v.w/2:0,dy=point?point[1]-v.h/2:0;
      panX+=dx*(1-r)/v.s;panY+=dy*(1-r)/v.s;
      changed();
    }
    function rotate(dx,dy) {
      yaw+=dx*.006;pitch=clamp(pitch+dy*.006,-Math.PI/2+.003,Math.PI/2-.003);
      angle="free";changed();
    }
    function pan(dx,dy){const scale=metrics().s;panX+=dx/scale;panY+=dy/scale;changed()}
    function pointerPos(e){const r=canvas.getBoundingClientRect();return [e.clientX-r.left,e.clientY-r.top]}
    function listen(target,event,fn,opt) {
      target.addEventListener(event,fn,opt);listeners.push(()=>target.removeEventListener(event,fn,opt));
    }
    function updateCursor(){canvas.style.cursor=pointers.size?"grabbing":hover?"pointer":mode==="pan"?"move":"grab"}
    function pairState(){
      const [a,b]=[...pointers.values()].map(p=>p.last);
      return {distance:Math.hypot(a[0]-b[0],a[1]-b[1]),mid:[(a[0]+b[0])/2,(a[1]+b[1])/2]};
    }
    function hovered(e) {
      pendingPoint=pointerPos(e);
      if(hoverFrame)return;
      hoverFrame=requestAnimationFrame(()=>{
        hoverFrame=0;if(!pendingPoint||pointers.size)return;
        const under=objectAt(pendingPoint,metrics(),visible)?.id||null;
        if(under!==hover) {hover=under;updateCursor();invalidate()}
      });
    }
    listen(canvas,"pointerdown",e=>{
      if(e.button>2 || pointers.size>=2)return;
      const p=pointerPos(e);
      pointers.set(e.pointerId,{first:p,last:p,moved:false,pan:e.shiftKey||e.button===1||e.button===2||mode==="pan"});
      if(pointers.size===2)for(const touch of pointers.values())touch.moved=true;
      canvas.setPointerCapture(e.pointerId);canvas.focus({preventScroll:true});hover=null;updateCursor();invalidate();
    });
    listen(canvas,"pointermove",e=>{
      const pointer=pointers.get(e.pointerId);
      if(!pointer){if(e.pointerType!=="touch")hovered(e);return}
      const p=pointerPos(e),prev=pointer.last;
      if(pointers.size===2) {
        const before=pairState();pointer.last=p;
        const after=pairState();
        if(before.distance>2 && after.distance>2)zoomBy(after.distance/before.distance,before.mid);
        pan(after.mid[0]-before.mid[0],after.mid[1]-before.mid[1]);return;
      }
      if(!pointer.moved && Math.hypot(p[0]-pointer.first[0],p[1]-pointer.first[1])<3)return;
      pointer.moved=true;pointer.last=p;
      const dx=p[0]-prev[0],dy=p[1]-prev[1];
      if(pointer.pan || e.shiftKey)pan(dx,dy);else rotate(dx,dy);
    });
    listen(canvas,"pointerup",e=>{
      const p=pointers.get(e.pointerId);
      if(p && !p.moved && e.button===0){
        const pos=pointerPos(e);
        if(!options.onOverlayPick?.(...pos))setSelection(objectAt(pos,metrics(),visible)?.id);
      }
      pointers.delete(e.pointerId);updateCursor();
    });
    for(const event of ["pointercancel","lostpointercapture"])listen(canvas,event,e=>{pointers.delete(e.pointerId);updateCursor()});
    listen(canvas,"pointerleave",()=>{pendingPoint=null;hover=null;updateCursor();invalidate()});
    listen(canvas,"contextmenu",e=>e.preventDefault());
    listen(canvas,"wheel",e=>{
      e.preventDefault();const pixels=e.deltaMode===1?e.deltaY*16:e.deltaMode===2?e.deltaY*100:e.deltaY;
      zoomBy(Math.exp(-clamp(pixels,-400,400)*.0015),pointerPos(e));
    },{passive:false});
    listen(canvas,"keydown",e=>{
      if(e.key==="Home")resetView("iso");
      else if(e.key==="+" || e.key==="=")zoomBy(1.2);
      else if(e.key==="-")zoomBy(1/1.2);
      else if(e.key==="Escape")setSelection(null);
      else {
        const d={ArrowLeft:[-20,0],ArrowRight:[20,0],ArrowUp:[0,-20],ArrowDown:[0,20]}[e.key];
        if(!d)return;if(e.shiftKey||mode==="pan")pan(...d);else rotate(...d);
      }
      e.preventDefault();
    });
    listen(canvas,"webglcontextlost",e=>{e.preventDefault();contextLost=true});
    listen(canvas,"webglcontextrestored",()=>{renderer=graphics(canvas);contextLost=false;shadowDirty=true;invalidate()});
    const resize=new ResizeObserver(invalidate);resize.observe(canvas);
    function toScene(p){return [(p[0]-29100)/scaleWorld,(p[1]-13500)/scaleWorld,p[2]/scaleWorld]}
    function frameVertices(verts){
      if(!verts.length)return;
      const v=metrics();
      const xs=verts.map(p=>dot(p,v.axes.right)),ys=verts.map(p=>dot(p,v.axes.up));
      const x0=Math.min(...xs),x1=Math.max(...xs),y0=Math.min(...ys),y1=Math.max(...ys);
      zoom=clamp(Math.min(.48*v.w/Math.max(1e-6,x1-x0),.48*v.h/Math.max(1e-6,y1-y0))/(v.s/zoom),1.25,6);
      panX=fit.cx-(x0+x1)/2;panY=(y0+y1)/2-fit.cy;
      changed();
    }
    const api={
      getCamera,reset:()=>resetView("iso"),view:resetView,zoom:zoomBy,select:setSelection,
      setObjectColors(colors={}) {
        const ranges=new Map();
        if(Object.keys(colors).length) {
          for(const item of scene) {
            const key=item.o.layer,hex=colors[item.o.id] || null;
            if(!ranges.has(key))ranges.set(key,[]);
            const runs=ranges.get(key),last=runs[runs.length-1];
            if(last && last.hex===hex) last.count+=item.triangleCount;
            else runs.push({start:item.firstTriangle,count:item.triangleCount,hex,color:hex?rgb(hex):null});
          }
        }
        materials={colors,ranges};invalidate();
      },
      frameObject(id) {
        const obj=byId.get(id);if(!obj || !visible.has(obj.o.layer))return;
        frameVertices(obj.verts);
      },
      projectPath(points){const v=metrics();return points.map(p=>projectPoint(toScene(p),v).slice(0,2))},
      framePath(points){frameVertices(points.map(toScene))},
      fitScene(){fit=extent(axesFor(yaw,pitch));zoom=1;panX=0;panY=0;changed()},
      setLayer(key,show){
        if(!layers.some(l=>l.key===key))return;
        if(show)visible.add(key);else visible.delete(key);
        if(!show && objects[selected]?.layer===key)setSelection(null);
        hover=null;shadowDirty=true;invalidate();
      },
      setTheme(next){next=String(next).toUpperCase();if(settings[next]){theme=next;invalidate()}},
      setMode(next){mode=next==="pan"?"pan":"orbit";updateCursor()},
      objectAt(x,y){return objectAt([x,y],metrics(),visible)},
      destroy(){disposed=true;cancelAnimationFrame(frame);cancelAnimationFrame(hoverFrame);resize.disconnect();
        listeners.forEach(remove=>remove());renderer.dispose()}
    };
    updateCursor();invalidate();options.onCamera?.(getCamera());
    return api;
  }
  window.R2Model={objects,layers,create,hash:snapshot.hash};
})();
