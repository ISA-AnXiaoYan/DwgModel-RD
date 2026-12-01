from data import *
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Polygon
from matplotlib.collections import LineCollection
from PIL import Image,ImageColor
from geo import union
font_manager.fontManager.addfont(r'C:\Windows\Fonts\msyh.ttc');plt.rcParams.update({'font.family':'Microsoft YaHei','axes.unicode_minus':False,'font.size':9})
s=read(out/'components.json');B={b['id']:b for b in s['bodies']};q=read(out/'qa/readback.json');Q=q['objects'];led=read(out/'candidate-ledger.json'); meshes=read(out/'qa/display-mesh.json')
assert not q['failures'] and not q.get('fatal') and len(Q)==len(B)
def color(k):
    b=B[k]
    return '#bd812f' if b['state']!='DRAWING' else {'梁':'#246e87','板':'#9bbdbf','柱':'#826e9e','墙':'#80718e','基础':'#92775e','基础梁':'#846a48'}.get(b['category'],'#438167')
def iso(name,ids):
    cam=np.array([.7,-1.5,.99]);cam/=np.linalg.norm(cam);u=np.cross([0,0,1],cam);u/=np.linalg.norm(u);v=np.cross(cam,u);basis=np.column_stack((u,-v,cam))
    polys=[(k,np.array(p)) for k in ids for p in meshes[k]]
    W,H=1600,900;xy=np.vstack([p@basis for _,p in polys])[:,:2];lo=xy.min(0);hi=xy.max(0);scale=min((W-60)/(hi[0]-lo[0]),(H-60)/(hi[1]-lo[1]))
    bg=np.zeros((H,W,3),dtype='uint8')+246;depth=np.zeros((H,W))-1e20
    for k,world in polys:
        n=np.cross(world[1]-world[0],world[2]-world[0]);ln=np.linalg.norm(n)
        if ln<.0001:continue
        n=n/ln; col=np.clip(np.asarray(ImageColor.getrgb(color(k)))*(.70+.4*max(0,n@[.1,-.56,.82])),0,255).astype('uint8')
        p=world@basis;p[:,:2]=(p[:,:2]-(lo+hi)/2)*scale+[W/2,H/2]
        for j in range(1,len(p)-1):
            a,b,c=p[[0,j,j+1]];xmin,ymin=np.maximum(np.floor(np.min([a[:2],b[:2],c[:2]],0)).astype(int),0);xmax,ymax=np.minimum(np.ceil(np.max([a[:2],b[:2],c[:2]],0)).astype(int),[W-1,H-1])
            den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
            if abs(den)<1e-7:continue
            xx,yy=np.meshgrid(np.arange(xmin,xmax+1)+.5,np.arange(ymin,ymax+1)+.5)
            t=((b[1]-c[1])*(xx-c[0])+(c[0]-b[0])*(yy-c[1]))/den;w=((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/den;f=1-t-w
            z=t*a[2]+w*b[2]+f*c[2];ds=depth[ymin:ymax+1,xmin:xmax+1];mask=(t>=0)&(w>=0)&(f>=0)&(z>=ds)
            bg[ymin:ymax+1,xmin:xmax+1][mask]=col;ds[mask]=z[mask]
    Image.fromarray(bg).resize((1360,765),Image.Resampling.LANCZOS).save(out/'compare'/name)
iso('overview.png',list(Q));iso('deck.png',[k for k,b in B.items() if b['group']=='L01' or (b['category']=='板' and b['group'].startswith('STAIR'))]);iso('stairs.png',[k for k,b in B.items() if b['group'].startswith('STAIR')]);iso('base.png',[k for k,b in B.items() if b['group'] in ['BASE','BELOW']])
def plane(k):
    if not B[k]['sweep']:return [np.array(v)[:,:2] for v in Q[k]['section']]
    a,b,_,c,d,_=Q[k]['bbox'];return [np.array(ring(boxpoly(a,b,c,d)))]
def create_view(name,title,sheet,groups,categories,layers,lim=(-2100,-1900,61100,29100)):
    fig,ax=plt.subplots(2,1,figsize=(13,11),layout='constrained')
    selectkeys=[k for k,b in B.items() if (not groups or b['group'] in groups) and (not categories or b['category'] in categories)]
    for a in ax:
        a.set(aspect='equal',xlim=lim[::2],ylim=lim[1::2],xlabel='X / mm',ylabel='Y / mm');a.grid(alpha=.13,lw=.5)
    lines=[]
    for e in sel(sheet+'/full'):
        if layer(e) not in layers:continue
        p=pts(e,sheet)
        if len(p)>1:lines.append(ring(p) if e['shape'].get('closed') else p)
    ax[1].add_collection(LineCollection(lines,colors='#3c4850',linewidths=1.15))
    for k in selectkeys:
        for p in plane(k):
            ax[0].add_patch(Polygon(p,fc=color(k),ec='white',lw=.35));ax[1].plot(p[:,0],p[:,1],c='#ce6141',ls=(0,(3,2)),lw=.75)
    for v in led:
        if v['state']!='PENDING' or (groups and v.get('group') not in groups) or (categories and v['category'] not in categories):continue
        p=np.array(v['points'] if v.get('open_curve') else ring(v['points']));ax[0].plot(p[:,0],p[:,1],color='#cc5335',ls='--',lw=1.15)
    ax[0].set_title(title+'  ·  模型实体／橙色为待复核实体，虚线为定位轮廓')
    ax[1].set_title('DWG 原生几何（灰）与实际模型剖面投影（橙虚线）')
    fig.savefig(out/'compare'/(name+'.png'),dpi=145);plt.close(fig)
create_view('L01','一层结构平面','A230',[],['板','梁'],['S-WALL','S-HOLE','S-BEAM-CONCRETE','S-BDER'])
create_view('Beams','一层梁平法','A258',['L01'],['梁'],['S-WALL','S-BEAM-CONCRETE','梁标注引线'])
create_view('Slabs','一层楼板与板筋平面','A234',[],['板'],['FSK_FREIN','S-HOLE','S-WALL','S-BEAM-CONCRETE'])
create_view('Below','基顶至一层支承','A200',['BELOW'],[],['S-WALL','COLU_TH'])
create_view('Above','一层至二层支承','A20C',['STOREY'],[],['S-WALL','COLU_TH'])
create_view('Footings','1# 基础与基础梁','1798',['BASE'],[],['S-BASE','S-BEAM-CONCRETE','S-WALL'])
def sections():
    fig,ax=plt.subplots(2,2,figsize=(14,8),layout='constrained')
    for a,(name,title) in zip(ax.flat,[('typical','标准区'),('low','局部低区'),('LT1','楼梯 LT-1'),('LT2','楼梯 LT-2')]):
        sec=q['vertical_slices'][name];xx=sec['x']
        for k,loops in sec['by_id'].items():
            if name.startswith('LT') and not B[k]['group'].startswith('STAIR'):continue
            for p in loops:
                yz=np.array(p)[:,1:];a.add_patch(Polygon(yz,fc=color(k),ec='#43585d',lw=.45))
        a.autoscale_view();a.set_aspect('equal' if name.startswith('LT') else 'auto');a.grid(alpha=.2);a.set_xlabel('Y / mm');a.set_ylabel('Z / mm');a.set_title(f'{title}　X={xx:.0f} mm'+(' · Z 轴放大' if not name.startswith('LT') else ''))
    fig.savefig(out/'compare/sections.png',dpi=135);plt.close(fig)
sections()
fig,axs=plt.subplots(1,2,figsize=(13,5),layout='constrained')
for ax,group,name in zip(axs,['STAIR-LT1','STAIR-LT2'],['LT-1','LT-2']):
    for k,b in B.items():
        if b['group']!=group:continue
        for p in plane(k):ax.add_patch(Polygon(p,fc=color(k),ec='white',lw=.55))
    ax.autoscale_view();ax.set_aspect('equal');ax.set_title(name+' · 梯段、平台平面投影（跨标高）');ax.ticklabel_format(style='plain',useOffset=False);ax.grid(alpha=.2)
fig.savefig(out/'compare/stair-plans.png',dpi=145);plt.close(fig)
# Recheck source features independently against readback sections / widths.
trace=[]
for k,b in B.items():
    refs=b['refs'];points=[p for loop in Q[k]['section'] for p in loop]
    if b['sweep']:continue
    if b['category'] in ['墙','柱']:
        sid='A230' if b['group']=='BELOW' else 'A22C';top='D4' if sid=='A230' else '13A'
        h=refs[0].split('/')[-1];other=top+'/'+h
        if other not in idx:continue
        geom=geometry(idx[other],sid).bd
        delta=max(geom.dist(point(p[:2])) for p in points)
        trace.append(dict(id=k,method='跨图独立实例与实剖轮廓',ref=other,max_mm=delta))
    elif b['category']=='基础':
        g=geometry(idx[refs[0]],'1798').bd
        trace.append(dict(id=k,method='基础图边与实剖轮廓',ref=refs[0],max_mm=max(g.dist(point(p[:2])) for p in points)))
    elif b['category'] in ['梁','基础梁']:
        src=[t for t in refs if t.startswith('42D/') or t.startswith('1BAA/')]
        if not src:continue
        bd=Q[k]['bbox']; ax=0 if bd[3]-bd[0]>bd[4]-bd[1] else 1
        side=1-ax;linevals=[]
        for ref in src:
            ps0=pts(idx[ref],'A230' if ref.startswith('42D/') else '1798')
            linevals += [(a[side]+c[side])/2 for a,c in zip(ps0,ps0[1:]) if abs(a[side]-c[side])<1]
        if linevals:trace.append(dict(id=k,method='梁两侧面与原生边线',ref=src,max_mm=max(min(abs(val-e) for e in linevals) for val in [bd[side],bd[3+side]])))
    elif b['category']=='板':
        sourceedges=[]
        for ref in refs:
            if ref not in idx:continue
            e=idx[ref];pp=pts(e,'A230')
            if len(pp)>1 and (e['top'] in ['42D','D4'] or ref=='1E5C/1E87'):
                sourceedges.append(line(ring(pp) if e['shape'].get('closed') else pp))
        if sourceedges:trace.append(dict(id=k,method='剖面顶点到源梁墙／孔边／局部板厚范围',ref=refs[:4],max_mm=max(min(ed.dist(point(p[:2])) for ed in sourceedges) for p in points)))
save(out/'qa/source-trace.json',trace)
print('trace',len(trace),'over 5 mm',[(v['id'],round(v['max_mm'],2)) for v in trace if v['max_mm']>5][:24])

