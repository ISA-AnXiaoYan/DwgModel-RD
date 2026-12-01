import pathlib,json,sys,math,logging,warnings
sys.stdout.reconfigure(encoding='utf-8',errors='replace');logging.getLogger('ezdxf').setLevel(logging.ERROR);warnings.filterwarnings('ignore')
import ezdxf
from ezdxf.path import make_path
from ezdxf.math import Vec3
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.font_manager import FontProperties
R=pathlib.Path(__file__).resolve().parents[1];O=R/'offline-output';p=O/'P02_二维部分恢复_含缺项.dxf';d=ezdxf.readfile(p);m=d.modelspace();s=json.loads((O/'recovery_summary.json').read_text(encoding='utf-8'))
from ezdxf import bbox
removed=[]
for e in list(m):
 if e.dxf.layer.startswith('RECOVERY_'):continue
 if e.dxftype()in ['TEXT','MTEXT','ATTRIB']:
  q=e.dxf.insert
  if not(258500<q.x<366000 and 10000<q.y<78000):removed.append(e.dxf.handle);m.delete_entity(e)
d.saveas(p);s['outside_frame_texts_removed']=len(removed)
paths=[];textrows=[];skipped={}
for e in m:
 if e.dxf.layer.startswith('RECOVERY_MISSING')or e.dxf.layer=='RECOVERY_NOTES':continue
 layer=d.layers.get(e.dxf.layer)
 if layer.is_off()or layer.is_frozen()or e.dxf.get('invisible',0):continue
 t=e.dxftype()
 if t in ['TEXT','MTEXT']:
  txt=e.plain_text();pos=e.dxf.insert;h=e.dxf.char_height if t=='MTEXT' else e.dxf.height
  textrows.append({'text':txt,'pos':(pos.x,pos.y),'height':h,'rotation':e.dxf.get('rotation',0),'approx':e.dxf.layer=='RECOVERY_TEXT_APPROX'});continue
 if t in ['LINE','LWPOLYLINE','POLYLINE','ARC','CIRCLE','ELLIPSE','SPLINE','SOLID','3DFACE']:
  try:
   pts=[(v.x,v.y)for v in make_path(e).flattening(12)]
   if len(pts)>1:paths.append(pts)
  except Exception:skipped[t]=skipped.get(t,0)+1
 elif t not in ['POINT','HATCH','WIPEOUT']:skipped[t]=skipped.get(t,0)+1
print('paths',len(paths),'texts',len(textrows),'skip',skipped,flush=True)
font=FontProperties(fname='C:/Windows/Fonts/msyh.ttc')
def draw(name,lim,annotated=False):
 x0,y0,x1,y1=lim;fw=22;fh=fw*(y1-y0)/(x1-x0)+1.2;fig,ax=plt.subplots(figsize=(fw,fh),dpi=160);fig.subplots_adjust(.02,.06,.98,.92);ax.set_aspect('equal');ax.set_xlim(x0,x1);ax.set_ylim(y0,y1);ax.axis('off');ax.add_collection(LineCollection(paths,colors='#1e2934',linewidths=.28,clip_on=True))
 for tr in textrows:
  x,y=tr['pos']
  if not(x0<x<x1 and y0<y<y1):continue
  fs=max(1,tr['height']/(y1-y0)*(fh*.86)*72)
  if len(tr['text'])>300 and fs>7:fs=7
  ax.text(x,y,tr['text'],fontproperties=font,fontsize=fs,rotation=tr['rotation'],color='#455a66'if tr['approx']else'#152533',va='top'if tr['approx']else'baseline',clip_on=True,linespacing=1.4)
 if annotated:
  for g in s['markers']:
   if x0<g['x']<x1 and y0<g['y']<y1:ax.plot(g['x'],g['y'],marker='x',markersize=3.5,color='#bd2626',mew=.65)
 fig.text(.02,.965,'P02 一层平面｜离线二维部分恢复'+(' · 红×为缺项'if annotated else ''),fontproperties=font,fontsize=18,color='#17384b')
 fig.text(.02,.02,'实际线/圆/可验证的门窗块；文字内容重排，字形和定位待核。未恢复项见缺项图层及清单。预览省略填充及遮挡效果。',fontproperties=font,fontsize=10,color='#607a89')
 fig.savefig(O/name,dpi=160);plt.close(fig);print(name,flush=True)
draw('P02_二维部分恢复_预览.png',(257500,10000,366500,78500))
draw('P02_二维部分恢复_缺项分布.png',(257500,10000,366500,78500),True)
draw('P02_墙门窗局部.png',(278000,27500,294000,46500),True)
s['preview_omits']=['hatch_fills','wipeout_effects'];s['preview_geometry_skipped']=skipped
(O/'recovery_summary.json').write_text(json.dumps(s,ensure_ascii=False,indent=2),encoding='utf-8')
