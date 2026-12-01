"use strict";
const byId=id=>document.getElementById(id);
const objects=window.ARCH_MODEL, props=window.ARCH_PROPS;
const model=byId("model"),ink=byId("ink"),mc=ink.getContext("2d");
const groups=new Map([
  ["walls",{label:"建筑墙体",color:"#78c4b0",main:true}],
  ["structure",{label:"结构 R3 实体",color:"#a5b6c0",main:true}],
  ["stairs",{label:"首层以下楼梯",color:"#d1a980",main:true}],
  ["doors",{label:"门框与门扇示意",color:"#e5c788",main:true}],
  ["openings",{label:"门窗洞口定位",color:"#f1bc7d"}],
  ["roof",{label:"顶界梁板",color:"#849da9"}],
  ["rooms",{label:"空间审查体",color:"#a9a2ca"}],
  ["finish",{label:"楼地面审查面",color:"#aab197"}],
  ["xy",{label:"二维与待核定位",color:"#e39781"}]
]);
const roleGroup={FULL_ARCH_WALL:"walls",ACCEPTED_SAMPLE:"walls",STRUCTURE:"structure",LOWER_STAIR:"stairs",SYMBOL_DOOR:"doors",OPENING_REFERENCE:"openings",UPPER_BOUNDARY:"roof",ROOM_VOLUME:"rooms",FINISH_SURFACE_REVIEW:"finish",FORCED_XY_ONLY:"xy",UNBUILT_XY:"xy",UPPER_XY_ONLY:"xy",LOCATOR_ONLY:"xy",locator_only:"xy",ROOM_PLAN:"xy"};
const groupOf=o=>roleGroup[o.role];
const mainGroups=[...groups].filter(([,g])=>g.main).map(([k])=>k);
const enabled=new Set(mainGroups);
const roleText={FULL_ARCH_WALL:"建筑墙",ACCEPTED_SAMPLE:"R3 局部样本墙",STRUCTURE:"结构 R3 参照",LOWER_STAIR:"首层以下楼梯 / 平台",SYMBOL_DOOR:"门框 / 门扇示意",OPENING_REFERENCE:"门窗洞口定位",UPPER_BOUNDARY:"一层顶界梁板",ROOM_VOLUME:"空间审查体",FINISH_SURFACE_REVIEW:"完成面",FORCED_XY_ONLY:"指定仅交二维的墙域",UNBUILT_XY:"未建墙域",UPPER_XY_ONLY:"顶界二维候选",LOCATOR_ONLY:"定位线 / 点",locator_only:"结构 R3 定位对象",ROOM_PLAN:"房间二维边界"};
const fmt=n=>Number(n.toFixed(2)).toLocaleString("zh-CN");
const hex=c=>[1,3,5].map(i=>parseInt(c.slice(i,i+2),16)/255);
function stroke(ctx,points){if(!points.length)return;ctx.beginPath();points.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));ctx.stroke()}
function el(tag,text,cls){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e}
function action(text,fn){const b=el("button",text);b.addEventListener("click",fn);return b}
let selected=null,isolated=null,focused=null;
function layerControls(){
  const div=byId("layerList");div.replaceChildren();
  for(const [k,g] of groups){
    const row=el("label",undefined,"layer"),chk=el("input");chk.type="checkbox";chk.checked=enabled.has(k);chk.dataset.group=k;
    chk.onchange=()=>{if(chk.checked)enabled.add(k);else enabled.delete(k);isolated=null;focused=null;if(selected&&!enabled.has(groupOf(selected)))selected=null;refreshScene();renderInfo()};
    const chip=el("i");chip.style.backgroundColor=g.color;row.append(chk,chip,el("span",g.label),el("span",String(objects.filter(o=>groupOf(o)===k).length),"count"));div.append(row);
  }
}
function preset(keys){enabled.clear();keys.forEach(k=>enabled.add(k));isolated=null;focused=null;selected=null;regularPose(0);modelMag=1;panX=panY=0;layerControls();refreshScene();renderInfo()}
function choose(o,focus=false){
  if(!o)return;
  selected=o;enabled.add(groupOf(o));if(isolated)isolated=o.guid;
  if(focus){focused=o;modelMag=1;panX=panY=0}
  layerControls();refreshScene();renderInfo();
  if(document.body.classList.contains("comparing"))window.openArchitecturePaper(props[o.guid].sheet);
}
function details(root,entries){
  const list=el("dl",undefined,"data");for(const [label,value,cls] of entries){if(value===null||value===undefined||value==="")continue;list.append(el("dt",label),el("dd",String(value),cls));}root.append(list);
}
function findObject(q){const term=String(q).toLowerCase();return objects.find(o=>o.guid.toLowerCase()===term||o.id.toLowerCase()===term||props[o.guid].opening?.toLowerCase()===term)||objects.find(o=>[...o.refs,...(props[o.guid].r||[])].some(v=>v.toLowerCase()===term||v.toLowerCase().endsWith("/"+term)))}
function renderInfo(){
  const pane=byId("properties");pane.replaceChildren();
  if(!selected){
    pane.append(el("div","全范围审查模型","section-name"),el("h2","1# 楼 · 一层","object-title"),el("p","点选模型或搜索编号，可核对属性、原图来源和待核事项。","summary"));
    for(const [name,count] of [["建筑墙体","373"],["结构 R3 实体 / 定位","368 / 43"],["登记开口","124"],["洞内、两侧和顶界检查通过","92"]]){
      const stat=el("div",undefined,"stat");stat.append(el("span",name),el("strong",count,"mono"));pane.append(stat);
    }
    pane.append(el("p","3 个开口的门垛待核，29 个开口保留二维关系或宿主待核。","summary"));
    const quick=el("div",undefined,"quick");quick.append(action("已改切的窗旁墙",()=>choose(findObject("R3-W2-031"),true)),action("仅二维 · 2BAD",()=>choose(findObject("XY-FW-0054"),true)));pane.append(quick);return;
  }
  const o=selected,m=props[o.guid],type=roleText[o.role],isLine=!!o.line,geom=isLine?(o.line.length===1?"定位点":"定位线 / 轮廓"):o.role==="FINISH_SURFACE_REVIEW"?"审查面域":"实体展示网格";
  pane.append(el("div",type,"section-name"),el("h2",o.id,"object-title mono"),el("div",m.s,"state-text"));
  if(m.d)pane.append(el("p",m.d,"summary"));
  const acts=el("div",undefined,"inspect-actions");
  acts.append(action(isolated?"取消隔离":"隔离对象",()=>{isolated=isolated?null:o.guid;focused=isolated?o:null;modelMag=1;panX=panY=0;refreshScene();renderInfo()}),action("查看关联图纸",()=>window.openArchitecturePaper(m.sheet)));
  pane.append(acts);
  const zLabel=isLine?"定位坐标 Z · mm":"模型范围 Z · mm";
  details(pane,[["构件类别",m.t],["分区",m.z],["几何表达",geom],[zLabel,fmt(o.box[2])+" 至 "+fmt(o.box[5]),"code"],...Object.entries(m.f||{}),["Rhino 图层",o.layer],["Rhino GUID",o.guid,"code"],["图纸来源",window.ARCH_PAPERS[m.sheet].code+" · "+window.ARCH_PAPERS[m.sheet].title],["来源句柄 / 块路径",(m.r||[]).join(" · ")||"已关联至图纸，未取得逐对象句柄。","code"]]);
}
function renderMatches(){
  const q=byId("search").value.trim().toLowerCase(),root=byId("results");root.replaceChildren();byId("searchStatus").textContent="";if(!q)return;
  const matches=objects.filter(o=>{const m=props[o.guid];return [o.id,o.guid,m.t,m.opening,...(m.r||[])].some(v=>typeof v==="string"&&v.toLowerCase().includes(q))});
  byId("searchStatus").textContent=matches.length>24?"显示前 24 项，共 "+matches.length+" 项":matches.length+" 个对象";
  for(const o of matches.slice(0,24)){
    const b=action(o.id,()=>choose(o,true));b.title=roleText[o.role]+" · "+o.guid;
    const ref=o.refs.find(v=>v.toLowerCase().includes(q));
    if(ref)b.append(el("small",ref));
    root.append(b);
  }
}
const gl=model.getContext("webgl",{antialias:true,alpha:false});
let gpu=null;
if(gl){
  const fragment="precision mediump float;varying vec3 color;void main(){gl_FragColor=vec4(color,1.);}";
  const vertex="attribute vec3 pos; attribute vec3 col; uniform vec3 origin; uniform vec3 right; uniform vec3 up; uniform vec3 eye; uniform vec3 scales; uniform vec2 offset; varying vec3 color; void main(){vec3 p=pos-origin;gl_Position=vec4(dot(p,right)*scales.x+offset.x,dot(p,up)*scales.y+offset.y,-dot(p,eye)*scales.z,1.);color=col;}";
  function compile(type,source){const s=gl.createShader(type);gl.shaderSource(s,source);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));return s;}
  const prog=gl.createProgram();gl.attachShader(prog,compile(gl.VERTEX_SHADER,vertex));gl.attachShader(prog,compile(gl.FRAGMENT_SHADER,fragment));gl.linkProgram(prog);
  if(!gl.getProgramParameter(prog,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(prog));
  const u={};for(const k of ["origin","right","up","eye","scales","offset"])u[k]=gl.getUniformLocation(prog,k);
  gpu={prog,u,buffer:gl.createBuffer(),pos:gl.getAttribLocation(prog,"pos"),col:gl.getAttribLocation(prog,"col"),count:0};
}
let yaw=-.52,pitch=.48,modelMag=1,panX=0,panY=0,pose=0;
let scene=[],triangles=[],edgeObjects=[],frame=null,modelView=null;
function worldView(){
  const cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch);
  return {right:[cy,-sy,0],up:[sy*sp,cy*sp,cp],eye:[-sy*cp,-cy*cp,sp]};
}
const dot=(p,v)=>p[0]*v[0]+p[1]*v[1]+p[2]*v[2];
function refreshScene(){
  scene=objects.filter(o=>enabled.has(groupOf(o))&&(!isolated || o.guid===isolated));
  const use=isolated?scene:focused?[focused]:objects.filter(o=>o.role==="STRUCTURE"||o.role==="FULL_ARCH_WALL");
  const boxes=use.map(o=>o.box);
  if(boxes.length){
    const lo=[0,1,2].map(i=>Math.min(...boxes.map(b=>b[i])));
    const hi=[3,4,5].map(i=>Math.max(...boxes.map(b=>b[i])));
    const pad=Math.max(300,Math.max(hi[0]-lo[0],hi[1]-lo[1])*.05);
    frame=[lo[0]-pad,lo[1]-pad,hi[0]+pad,hi[1]+pad,lo[2]-pad*.25,hi[2]+pad*.25];
  }
  triangles=[];edgeObjects=[];const arr=[];
  for(const o of scene){
    const color=hex(selected===o?"#ffa862":groups.get(groupOf(o)).color);
    if(o.line){edgeObjects.push(o);continue;}
    for(const f of o.f){
      for(let j=1;j<f.length-1;j++){
        const a=o.v[f[0]],b=o.v[f[j]],c=o.v[f[j+1]];
        const ux=b[0]-a[0],uy=b[1]-a[1],uz=b[2]-a[2],vx=c[0]-a[0],vy=c[1]-a[1],vz=c[2]-a[2];
        const nx=uy*vz-uz*vy,ny=uz*vx-ux*vz,nz=ux*vy-uy*vx;
        const light=.71+.28*Math.abs((nx*-.31+ny*-.43+nz*.84)/(Math.hypot(nx,ny,nz)||1));
        const rgb=color.map(v=>v*light);
        triangles.push({a,b,c,o,rgb});
        if(gpu)for(const p of [a,b,c])arr.push(...p,...rgb);
      }
    }
  }
  if(gpu){gl.bindBuffer(gl.ARRAY_BUFFER,gpu.buffer);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(arr),gl.STATIC_DRAW);gpu.count=arr.length/6;}
  byId("viewCount").textContent=scene.length.toLocaleString()+" 个对象";
  byId("noModel").hidden=!!scene.length;
  byId("noModel").textContent="当前没有可见对象";
  drawModel();
}
function modelCamera(w,h) {
  const v=worldView(),[x0,y0,x1,y1,z0,z1]=frame;
  const center=[(x0+x1)/2,(y0+y1)/2,(z0+z1)/2];
  const span=[x1-x0,y1-y0,z1-z0],len=dir=>span.reduce((s,x,i)=>s+x*Math.abs(dir[i]),0);
  const s=Math.min(Math.max(1,w-20)/Math.max(400,len(v.right)),Math.max(1,h-16)/Math.max(400,len(v.up)))*modelMag;
  return {...v,center,s,project(p){const t=p.map((q,i)=>q-center[i]);return [w/2+panX+dot(t,v.right)*s,h/2+panY-dot(t,v.up)*s,dot(t,v.eye)];}};
}
function drawModel(){
  if(!frame)return;
  const {w,h,dpr}=resizeCanvas(model);resizeCanvas(ink);if(!w||!h)return;
  mc.setTransform(dpr,0,0,dpr,0,0);mc.clearRect(0,0,w,h);modelView=modelCamera(w,h);
  const v=modelView;
  if(gpu){
    gl.viewport(0,0,model.width,model.height);gl.clearColor(32/255,42/255,46/255,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
    gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LEQUAL);gl.useProgram(gpu.prog);
    for(const k of ["right","up","eye"])gl.uniform3fv(gpu.u[k],v[k]);gl.uniform3fv(gpu.u.origin,v.center);
    gl.uniform3f(gpu.u.scales,2*v.s/w,2*v.s/h,1/125000);gl.uniform2f(gpu.u.offset,2*panX/w,-2*panY/h);
    gl.bindBuffer(gl.ARRAY_BUFFER,gpu.buffer);
    gl.enableVertexAttribArray(gpu.pos);gl.enableVertexAttribArray(gpu.col);
    gl.vertexAttribPointer(gpu.pos,3,gl.FLOAT,false,24,0);gl.vertexAttribPointer(gpu.col,3,gl.FLOAT,false,24,12);gl.drawArrays(gl.TRIANGLES,0,gpu.count);
  }else{
    mc.fillStyle="#202a2e";mc.fillRect(0,0,w,h);
    const projected=triangles.map(t=>({p:[t.a,t.b,t.c].map(v.project),rgb:t.rgb}));
    projected.sort((a,b)=>(a.p[0][2]+a.p[1][2]+a.p[2][2])-(b.p[0][2]+b.p[1][2]+b.p[2][2]));
    for(const t of projected){
      const p=t.p;mc.beginPath();mc.moveTo(p[0][0],p[0][1]);mc.lineTo(p[1][0],p[1][1]);mc.lineTo(p[2][0],p[2][1]);mc.closePath();
      mc.fillStyle="rgb("+t.rgb.map(v=>Math.round(v*255)).join(",")+")";mc.fill();
    }
  }
  for(const o of edgeObjects){
    mc.strokeStyle=selected===o?"#ffad5b":groups.get(groupOf(o)).color;mc.lineWidth=selected===o?3:1.3;
    mc.setLineDash([5,3]);const line=o.line.map(v.project);
    if(line.length===1){const [x,y]=line[0];mc.strokeRect(x-3,y-3,6,6);}else stroke(mc,line);
  }
  mc.setLineDash([]);
}
function distanceToLine(p,a,b) {
  const dx=b[0]-a[0],dy=b[1]-a[1],t=Math.max(0,Math.min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy||1)));
  return Math.hypot(a[0]+dx*t-p[0],a[1]+dy*t-p[1]);
}
function modelPick(point){
  if(!modelView)return;
  const hits=[];
  for(const line of edgeObjects){const pts=line.line.map(modelView.project);if(pts.some((p,i)=>distanceToLine(point,p,pts[Math.min(i+1,pts.length-1)])<4))hits.push({o:line,z:Math.max(...pts.map(p=>p[2]))});}
  for(const t of triangles){
    const a=modelView.project(t.a),b=modelView.project(t.b),c=modelView.project(t.c);
    const dx=b[0]-a[0],dy=b[1]-a[1],ex=c[0]-a[0],ey=c[1]-a[1],det=dx*ey-dy*ex;
    if(Math.abs(det)<.01)continue;
    const x=point[0]-a[0],y=point[1]-a[1],s=(x*ey-y*ex)/det,u=(dx*y-dy*x)/det;
    if(s>=0&&u>=0&&s+u<=1)hits.push({o:t.o,z:a[2]+s*(b[2]-a[2])+u*(c[2]-a[2])});
  }
  hits.sort((a,b)=>b.z-a.z);
  if(hits.length){const o=hits[0].o;choose(o);}
}
function regularPose(i){
  pose=i;[yaw,pitch]=[[-.52,.48],[0,Math.PI/2],[0,0]][i];byId("angle").textContent=["轴测视图","俯视图","立面图"][i];
}
function resetModel(){modelMag=1;panX=panY=0;drawModel();}
bindCamera(model,{
  drag(dx,dy,pan){if(pan){panX+=dx;panY+=dy;}else{yaw+=dx*.009;pitch=Math.max(-Math.PI/2,Math.min(Math.PI/2,pitch+dy*.009));pose=-1;byId("angle").textContent="自由视角";}drawModel();},
  zoom(f,p){const old=modelMag;modelMag=Math.max(.05,Math.min(120,modelMag*f));const g=modelMag/old,w=model.clientWidth/2,h=model.clientHeight/2;p=p||[w,h];panX=(panX-p[0]+w)*g+p[0]-w;panY=(panY-p[1]+h)*g+p[1]-h;drawModel();},
  fit:resetModel,pick:modelPick
});
byId("modelFit").onclick=()=>{focused=null;isolated=null;regularPose(0);modelMag=1;panX=panY=0;refreshScene();renderInfo();};
byId("angle").onclick=()=>{regularPose((pose+1)%3);resetModel();};
byId("mainLayers").onclick=()=>preset(mainGroups);
byId("allLayers").onclick=()=>preset([...groups.keys()]);
byId("search").addEventListener("input",renderMatches);
byId("total").textContent=objects.length.toLocaleString()+" 对象";
layerControls();refreshScene();renderInfo();
new ResizeObserver(drawModel).observe(byId("stage"));
const requested=new URLSearchParams(location.search).get("id");if(requested)choose(findObject(requested),true);
