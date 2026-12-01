function resizeCanvas(c){const w=c.clientWidth,h=c.clientHeight,dpr=Math.min(devicePixelRatio||1,2);const W=Math.round(w*dpr),H=Math.round(h*dpr);if(c.width!==W||c.height!==H){c.width=W;c.height=H}return {w,h,dpr}}
function bindCamera(canvas,actions){
 let drag=null;
 const xy=e=>{const r=canvas.getBoundingClientRect();return [e.clientX-r.left,e.clientY-r.top]};
 canvas.addEventListener('pointerdown',e=>{if(e.button>1)return;const p=xy(e);drag={last:p,start:p,moved:false,pan:e.shiftKey||e.button===1};canvas.setPointerCapture(e.pointerId)});
 canvas.addEventListener('pointermove',e=>{if(!drag)return;const p=xy(e);if(!drag.moved&&Math.hypot(p[0]-drag.start[0],p[1]-drag.start[1])<3)return;drag.moved=true;actions.drag(p[0]-drag.last[0],p[1]-drag.last[1],drag.pan);drag.last=p});
 canvas.addEventListener('pointerup',e=>{if(drag&&!drag.moved)actions.pick(xy(e));drag=null});
 canvas.addEventListener('lostpointercapture',()=>{drag=null});
 canvas.addEventListener('wheel',e=>{e.preventDefault();actions.zoom(Math.exp(-Math.sign(e.deltaY)*.20),xy(e))},{passive:false});
 canvas.addEventListener('keydown',e=>{if(e.key==='+'||e.key==='=')actions.zoom(1.25);else if(e.key==='-')actions.zoom(.8);else if(e.key==='Home')actions.fit();else if(e.key.startsWith('Arrow')){const v={ArrowLeft:[-12,0],ArrowRight:[12,0],ArrowUp:[0,-12],ArrowDown:[0,12]}[e.key];if(v)actions.drag(...v,e.shiftKey)}else return;e.preventDefault()});
}
