"use strict";
const papers=window.ARCH_PAPERS;
const paper=byId("paper"), pc=paper.getContext("2d"), paperPanel=byId("paperPanel");
const previews=new Map();
let paperKey="P02", paperBounds=null, paperZoom=1, paperPan=[0,0];

function pageExtent(sheet){
  if(sheet.native){
    const points=sheet.lines.flat();
    return [Math.min(...points.map(p=>p[0])),Math.min(...points.map(p=>p[1])),Math.max(...points.map(p=>p[0])),Math.max(...points.map(p=>p[1]))];
  }
  const [x,y]=sheet.origin,[l,b,r,t]=sheet.reg.window,[cl,ct,cr,cb]=sheet.reg.clip_pt,[w,h]=sheet.reg.page_pt;
  const sx=(cr-cl)/(r-l),sy=(cb-ct)/(t-b);
  return [l-x-cl/sx,b-y-(h-cb)/sy,l-x+(w-cl)/sx,b-y+cb/sy];
}
function hasLocation(sheet){return !!selected && props[selected.guid].sheet===paperKey && !sheet.section && !sheet.pdfOnly}
function getObjectPlanBox(){
  const b=selected.box;return [b[0],b[1],b[3],b[4]];
}
function fitPaper(full){
  const sheet=papers[paperKey];if(sheet.pdfOnly)return;
  paperBounds=pageExtent(sheet);
  if(!full && hasLocation(sheet)){
    const [x0,y0,x1,y1]=getObjectPlanBox(),margin=Math.max(2200,Math.max(x1-x0,y1-y0)*.6);
    paperBounds=[x0-margin,y0-margin,x1+margin,y1+margin];
  }
  paperZoom=1;paperPan=[0,0];drawPaper();
}
function drawPaper(){
  const sheet=papers[paperKey];if(paperPanel.hidden||sheet.pdfOnly||!paperBounds)return;
  const {w,h,dpr}=resizeCanvas(paper);if(!w||!h)return;
  const [x0,y0,x1,y1]=paperBounds,scale=Math.min(w/Math.max(1,x1-x0),h/Math.max(1,y1-y0))*.96*paperZoom;
  const screen=([x,y])=>[w/2+paperPan[0]+(x-(x0+x1)/2)*scale,h/2+paperPan[1]-(y-(y0+y1)/2)*scale];
  pc.setTransform(dpr,0,0,dpr,0,0);pc.fillStyle="#f5f5f1";pc.fillRect(0,0,w,h);
  if(sheet.native){
    pc.strokeStyle="#59676d";pc.lineWidth=1;
    for(const line of sheet.lines)stroke(pc,line.map(screen));
  }else{
    const img=previews.get(paperKey);
    if(img?.complete&&img.naturalWidth){
      const [l,b,r,t]=pageExtent(sheet),p=screen([l,t]),q=screen([r,b]);
      pc.drawImage(img,p[0],p[1],q[0]-p[0],q[1]-p[1]);
    }
  }
  if(hasLocation(sheet)){
    const [l,b,r,t]=getObjectPlanBox(),p=screen([l,t]),q=screen([r,b]);
    pc.fillStyle="#e46e132b";pc.strokeStyle="#bd5513";pc.lineWidth=2;
    const width=Math.max(5,q[0]-p[0]),height=Math.max(5,q[1]-p[1]);pc.fillRect(...p,width,height);pc.strokeRect(...p,width,height);
  }
}
function showPaper(key){
  paperKey=key in papers?key:"P02";const s=papers[paperKey],pdf=byId("pdfViewer"),file=byId("paperFile");
  byId("paperKind").value=paperKey;byId("paperTitle").textContent=s.code+" · "+s.title;
  pdf.hidden=!s.pdfOnly;paper.hidden=!!s.pdfOnly;
  if(s.pdfOnly){if(pdf.getAttribute("data")!==s.pdf)pdf.setAttribute("data",s.pdf)}else pdf.removeAttribute("data");
  file.hidden=!s.pdf;if(s.pdf)file.href=s.pdf;else file.removeAttribute("href");
  if(!s.native&&!s.pdfOnly&&!previews.has(paperKey)){
    const img=new Image();previews.set(paperKey,img);img.onload=drawPaper;img.src="assets/"+paperKey+".png";
  }
  const linked=hasLocation(s);
  byId("paperFit").disabled=!linked;byId("paperAll").disabled=!!s.pdfOnly;
  const note=s.native?"已提取原生线，填充、文字与曲线未收入此视图。":s.pdfOnly||s.section?"显示图纸全幅。":"原始出图预览；可打开矢量 PDF 核对细部。";
  byId("paperNote").textContent=(selected?selected.id+" · ":"")+note+(linked?" 橙框为模型对象投影包围框。":"");
  fitPaper(!linked);
}
function openPaper(key){
  document.body.classList.add("comparing");paperPanel.hidden=false;
  byId("paperToggle").textContent="收起图纸";byId("paperToggle").setAttribute("aria-expanded","true");showPaper(key||"P02");
}
function closePaper(){
  document.body.classList.remove("comparing");paperPanel.hidden=true;byId("pdfViewer").removeAttribute("data");byId("paperToggle").textContent="查看图纸";byId("paperToggle").setAttribute("aria-expanded","false");
}
window.openArchitecturePaper=openPaper;
for(const k of ["P02","Footings","Below","L01","Beams","A22C","Above","LT1","LT2"]){
  const s=papers[k],o=el("option",s.code+" · "+s.title);o.value=k;byId("paperKind").append(o);
}
byId("paperToggle").onclick=()=>paperPanel.hidden?openPaper(selected?props[selected.guid].sheet:"P02"):closePaper();
byId("paperClose").onclick=closePaper;byId("paperFit").onclick=()=>fitPaper(false);byId("paperAll").onclick=()=>fitPaper(true);
byId("paperKind").onchange=e=>showPaper(e.target.value);
bindCamera(paper,{
  drag(dx,dy){paperPan[0]+=dx;paperPan[1]+=dy;drawPaper()},
  zoom(f,p){const last=paperZoom;paperZoom=Math.max(.1,Math.min(200,last*f));const z=paperZoom/last;const x=paper.clientWidth/2,y=paper.clientHeight/2;const [px,py]=p||[x,y];paperPan=[(paperPan[0]-px+x)*z+px-x,(paperPan[1]-py+y)*z+py-y];drawPaper()},
  fit(){fitPaper(false)},pick(){}
});
window.addEventListener("keydown",e=>{if(e.key==="Escape"&&!paperPanel.hidden)closePaper()});
new ResizeObserver(drawPaper).observe(paperPanel);
