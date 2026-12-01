import json,pathlib,sys,collections,math,warnings,logging
sys.stdout.reconfigure(encoding='utf-8',errors='replace')
warnings.filterwarnings('ignore')
logging.getLogger('ezdxf').setLevel(logging.ERROR)
import ezdxf
from ezdxf.disassemble import recursive_decompose
from ezdxf.path import make_path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.font_manager import FontProperties
root=pathlib.Path(__file__).resolve().parents[1];out=root/'images';out.mkdir(exist_ok=True)
doc=ezdxf.readfile(root/'t3.dxf');flat=list(recursive_decompose(doc.modelspace()));print('flattened',len(flat),flush=True)
font=FontProperties(fname='C:/Windows/Fonts/msyh.ttc')
segments=[];colors=[];texts=[];types=collections.Counter();layers=collections.Counter();dims=[]
for e in flat:
 t=e.dxftype();l=e.dxf.layer;types[t]+=1;layers[l]+=1
 if t in ['TEXT','MTEXT','ATTRIB']:
  text=e.plain_text();p=e.dxf.insert;h=e.dxf.get('char_height',250) if t=='MTEXT' else e.dxf.get('height',250);rot=e.dxf.get('rotation',0)
  texts.append(dict(text=text,x=p.x,y=p.y,z=p.z,height=h,rotation=rot,layer=l,handle=e.dxf.get('handle','virtual')));continue
 if t not in ['LINE','LWPOLYLINE','POLYLINE','ARC','CIRCLE','ELLIPSE','SPLINE','SOLID','TRACE','3DFACE']:continue
 try:
  pts=[(v.x,v.y) for v in make_path(e).flattening(20)]
  if len(pts)<2:continue
  segments.append(pts)
  colors.append('#a83d2f' if 'BEAM' in l or '梁' in l else '#227c63' if 'COLU' in l or 'WALL' in l else '#627c9b' if 'AXIS' in l or '轴' in l else '#586574')
 except Exception:pass
(root/'flat-texts.json').write_text(json.dumps(texts,ensure_ascii=False,indent=2),encoding='utf-8')
(root/'flat-summary.json').write_text(json.dumps(dict(types=types,layers=layers),ensure_ascii=False,indent=2),encoding='utf-8')
def render(name,bounds,title,labels=False):
 x0,y0,x1,y1=bounds;ratio=(x1-x0)/(y1-y0);width=18;height=max(4,width/ratio)
 fig,ax=plt.subplots(figsize=(width,height),dpi=180);fig.subplots_adjust(.025,.03,.99,.93)
 ax.set_aspect('equal');ax.set_xlim(x0,x1);ax.set_ylim(y0,y1);ax.axis('off');fig.patch.set_facecolor('white')
 ss=[];cc=[]
 for s,c in zip(segments,colors):
  if max(v[0] for v in s)<x0 or min(v[0] for v in s)>x1 or max(v[1] for v in s)<y0 or min(v[1] for v in s)>y1:continue
  ss.append(s);cc.append(c)
 ax.add_collection(LineCollection(ss,colors=cc,linewidths=.30 if labels else .22))
 if labels:
  for t in texts:
   if x0<t['x']<x1 and y0<t['y']<y1:
    fs=max(2,min(16,t['height']/(y1-y0)*height*72*.9))
    ax.text(t['x'],t['y'],t['text'],fontsize=fs,fontproperties=font,rotation=t['rotation'],color='#172431',clip_on=True)
 ax.set_title(title,fontproperties=font,fontsize=15,loc='left',pad=12)
 fig.savefig(out/(name+'.png'));plt.close(fig);print(name,len(ss),flush=True)
render('overview',(240000,250000,1300000,680000),'源图概览｜同一模型空间中的多张施工图（矢量提取，非三维模型）')
render('first-floor',(735000,263000,840000,325000),'一层结构平面｜梁、墙柱、轴线与板面标注',True)
render('beam-detail',(998000,279000,1040000,318000),'一层梁平法局部｜须关联梁编号、截面、引线及原位标注',True)
render('foundation',(259000,278000,335000,322000),'基础平面局部｜不同基顶标高与基础类型',True)
