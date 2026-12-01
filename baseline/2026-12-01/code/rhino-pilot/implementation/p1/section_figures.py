import json,sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Polygon
d=Path(sys.argv[1])/'P1-review'
s=json.loads((d/'qa/vertical-sections.json').read_bytes());assert 'error' not in s
font_manager.fontManager.addfont(r'C:\Windows\Fonts\msyh.ttc')
plt.rcParams.update({'font.family':'Microsoft YaHei','axes.unicode_minus':False})
def plot(ax,name,lim,keep,stretch=False):
    data=s['slices'][name]
    for k,loops in data['by_id'].items():
        if not keep(k):continue
        for loop in loops:ax.add_patch(Polygon(loop,fc='#a2bbc1' if 'S-' in k else '#69849a',ec='#2a4955',lw=1))
    ax.set_xlim(lim[:2]);ax.set_ylim(lim[2:]);ax.set_xlabel('工程 Y / mm');ax.set_ylabel('结构 Z / mm');ax.ticklabel_format(style='plain',useOffset=False);ax.grid(alpha=.16);ax.set_axisbelow(True)
    if not stretch:ax.set_aspect('equal')
    ax.set_title(f"{name} · Rhino 剖切 X={data['x_mm']:.0f} mm")
def note(ax,z,label):
    ax.axhline(z,ls='--',lw=.8,color='#b36d38');ax.text(.99,z,label,transform=ax.get_yaxis_transform(),va='bottom',ha='right',color='#855519',fontsize=8)
fig,axs=plt.subplots(2,2,figsize=(12,6),layout='constrained')
for i,ax in enumerate(axs.flat,1):
    plot(ax,'M-O-'+str(i),(7600,8480,3340,3570),lambda k:k.startswith('M-S-'))
    note(ax,3500,'板面 3500');note(ax,3400,'板底 3400')
    ax.axvspan(7900,8400,fc='#f4c77c',alpha=.16);ax.text(8150,3440,'贯通缺口',ha='center',fontsize=9)
fig.savefig(d/'compare/opening-vertical.png',dpi=140);plt.close(fig)
fig,axs=plt.subplots(1,3,figsize=(14,5),layout='constrained')
plot(axs[0],'Z',(19000,27500,-2250,-1150),lambda k:True,True);note(axs[0],-1300,'405.300 m 对应 −1300');note(axs[0],-1550,'h=250')
plot(axs[1],'F1',(-1600,2500,-6200,100),lambda k:k.startswith('F1'));note(axs[1],-5200,'−5200');note(axs[1],-5900,'−5900')
plot(axs[2],'F2',(-1600,2500,-6200,100),lambda k:k.startswith('F2'));note(axs[2],-5200,'已知基顶')
fig.suptitle('一层与基础剖面 · 虚线为源图标高 · 左图竖向放大')
fig.savefig(d/'compare/Z-F-sections.png',dpi=140);plt.close(fig)

