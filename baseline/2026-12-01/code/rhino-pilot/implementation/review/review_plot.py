"""Plot native 2025 plan edges and filling extents in the agreed local coordinates."""
import sys,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon,Rectangle
from matplotlib.ticker import FuncFormatter
from matplotlib import font_manager
r=Path(sys.argv[1])
def get(p):return json.loads((r/p).read_text('utf-8-sig'))
font_manager.fontManager.addfont(r'C:\Windows\Fonts\msyh.ttc')
plt.rcParams['font.family']='Microsoft YaHei'
plt.rcParams['axes.unicode_minus']=False
d=get('02_evidence/slab-elevation-check.json')
rows=get('02_evidence/native.json')['rows']
ox,oy=get('01_p0/transforms.json')['A22C']['origin']
fig,ax=plt.subplots(figsize=(12,7),layout='constrained')
for e in rows:
    if 'A22C/M' not in e['groups'] or e['top'] not in ['13A','666']:continue
    lay=e['layer'].split('$')[-1]
    if lay not in ['S-BEAM-CONCRETE','S-WALL']:continue
    pts=[(x-ox,y-oy) for x,y,z in e['shape'].get('points',[])]
    if not pts:continue
    if e['shape'].get('closed'):pts.append(pts[0])
    ax.plot(*zip(*pts),color='#456376',lw=0.9)
for z in d['zones']:
    a,b,c,f=z['hatch_bound_mm'];ax.add_patch(Rectangle((a,b),c-a,f-b,fc='#ffddb4',ec='#ac5a13',alpha=.8))
    a,b,c,f=z['opening_bounds_mm'];ax.add_patch(Rectangle((a,b),c-a,f-b,fc='white',ec='#a13226',lw=1.3))
    a,b,c,f=z['hatch_bound_mm'];ax.text((a+c)/2,(b+f)/2,z['t3'].split('/')[1]+'\nh=100',ha='center',va='center',fontsize=10)
ax.set(xlim=(7400,23800),ylim=(-550,11300),aspect='equal',xticks=[7800,15600,23400],xticklabels=['3轴  7800','4轴  15600','5轴  23400'],yticks=[0,8500,10900],yticklabels=['A  0','C  8500','D  10900'],xlabel='1/A 原点  ·  mm',title='二层 3–5 / A–D｜四处板区的标高待确认')
ax.text(.02,.028,'橙色：原生 GRASS 填充范围     红框：400 × 500 孔洞图形     蓝灰线：梁、墙轮廓',transform=ax.transAxes,fontsize=10,backgroundcolor='white')
fig.savefig(r/'01_p0'/'板区定位.png',dpi=135)
plt.close(fig)
z=d['zones'][1];ha=z['hatch_bound_mm'];sa=z['structural_bound_mm'];fig,ax=plt.subplots(figsize=(9,3.8),layout='constrained')
ax.axvspan(ha[0],ha[0]+30,alpha=.24,color='#cd7419')
ax.axvline(sa[0],color='#22506a',lw=2,label='梁内侧净边（13950 mm）')
ax.axvline(ha[0],color='#b46115',lw=2,label='841 填充边（13960 mm）')
ax.annotate('',xy=(ha[0],7000),xytext=(sa[0],7000),arrowprops={'arrowstyle':'<->','lw':1.7})
ax.text((ha[0]+sa[0])/2,7012,'10 mm',ha='center')
ax.set(xlim=(sa[0]-20,ha[0]+20),ylim=(6890,7090),xlabel='工程坐标 X（mm）',ylabel='Y（mm）',title='841 板区左侧｜局部放大，横纵比例不同')
ax.ticklabel_format(axis='both',style='plain',useOffset=False)
ax.legend(loc='lower right')
fig.savefig(r/'01_p0'/'841边界差异.png',dpi=125)

