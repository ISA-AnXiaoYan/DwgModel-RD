"""Compare reopened Rhino sections and the AutoCAD native windows in the same engineering frame."""
import sys,json,math
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.collections import LineCollection
from matplotlib.patches import Polygon,Rectangle
from PIL import Image
run=Path(sys.argv[1]);root=run/'P1-review'
def read(f):return json.loads((root/f).read_text('utf-8-sig'))
def write(f,data):(root/f).write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf-8')
font_manager.fontManager.addfont(r'C:\Windows\Fonts\msyh.ttc');plt.rcParams.update({'font.family':'Microsoft YaHei','axes.unicode_minus':False,'font.size':10})
sp=read('components.json'); native=read('evidence/native.json')['rows']; tr=read('evidence/transforms.json')
qa=read('qa/model-readback.json');assert qa['saved_geometry_checks_ok']
B={b['id']:b for b in sp['bodies']}; Q=qa['objects']; N={'/'.join([p['handle'] for p in e['chain']]+[e['handle']]):e for e in native}
def sourcepts(k,sid):
    o=tr[sid]['origin'];return [[x-o[0],y-o[1]] for x,y,z in N[k]['shape']['points']]
def col(k):
    b=B[k]
    if b['status']=='USER_Z_REVIEW':return '#c17b33'
    return {'板':'#a7bfc2','墙':'#73628c','柱':'#73628c','梁':'#417787','基础':'#92745d'}.get(b['category'],'#4e8067')
panels=[
 ('L02','二层主样本','A22C','A22C/M',('M',),[7000,-750,24200,11800]),
 ('L01','一层局部错层','A230','A230/Z',('Z',),[22200,18300,32500,28000]),
 ('F1','3/A · BPB14 基础','1798','1798/F1',('F1',),[6400,-1400,9200,2400]),
 ('F2','8/A · DJ01 基顶与 KZ1','1798','1798/F2',('F2',),[34600,-1000,37300,1800]),
 ('LTplan','LT-1 平面与平台','968E/7CBF','968E/detail',('O','S'),[-300,10600,4300,19900])]
def field(ax,lim):
    ax.set(xlim=[lim[0],lim[2]],ylim=[lim[1],lim[3]],aspect='equal',xlabel='X / mm',ylabel='Y / mm')
    ax.ticklabel_format(style='plain',useOffset=False);ax.tick_params(labelsize=8);ax.grid(color='#d6dfe1',alpha=.4,lw=.4)
def native_plan(ax,group,sid,lim):
    ox,oy=tr[sid]['origin'];segments=[]
    for n in native:
        if group not in n['groups'] or n['kind'] not in ('Line','Polyline'):continue
        layer=n['layer'].split('$')[-1]
        if layer not in ('S-WALL','S-BASE','S-BEAM-CONCRETE','S-HOLE','S-PATT-SOLD','LT_楼梯','ZW_轴网'):continue
        p=np.array(n['shape']['points'])[:,:2]-[ox,oy]
        if p[:,0].max()<lim[0] or p[:,0].min()>lim[2] or p[:,1].max()<lim[1] or p[:,1].min()>lim[3]:continue
        if n['shape'].get('closed'):p=np.vstack([p,p[0]])
        segments.append(p)
    ax.add_collection(LineCollection(segments,colors='#374750',linewidths=1.5,alpha=.86))
def modelpoly(k):
    b=B[k]
    if b['axis']=='z':return [np.array(lp)[:,:2] for lp in Q[k]['section_loops']]
    x,y,z,X,Y,Z=Q[k]['bbox'];return [np.array([(x,y),(X,y),(X,Y),(x,Y),(x,y)])]
for name,title,sid,group,samples,lim in panels:
    fig,axs=plt.subplots(1,2,figsize=(13,5.4),layout='constrained')
    fig.suptitle(title+'  |  原生图元与 .3dm 重开结果',fontsize=16)
    for ax in axs:field(ax,lim)
    native_plan(axs[1],group,sid,lim)
    for k in Q:
        if B[k]['sample'] not in samples:continue
        for p in modelpoly(k):
            axs[0].add_patch(Polygon(p,fc=col(k),ec='white',lw=.7))
            axs[1].plot(p[:,0],p[:,1],c='#dc6640',lw=.85,ls='--')
    for k,v in sp['pending'].items():
        if k.split('-')[0] not in samples or not v['points']:continue
        pp=np.array(v['points']+[v['points'][0]])
        axs[0].plot(pp[:,0],pp[:,1],color='#aa693c',ls=':',lw=1)
    axs[0].set_title('模型投影 · 点线为待核轮廓');axs[1].set_title('图纸线（灰）与模型轮廓（橙虚线）')
    fig.savefig(root/'compare'/(name+'-overlay.png'),dpi=145);plt.close(fig)
# Direct section from the reopened stair flight against the CAD section, translated
# by the measured grade and plan anchors.
fig,axs=plt.subplots(1,2,figsize=(14,4.4),layout='constrained')
for ax in axs:ax.set_aspect('equal');ax.grid(alpha=.2);ax.set_xlabel('Y / mm');ax.set_ylabel('Z / mm')
q=np.array(N['7A4C/7A54']['shape']['points'])
ybase=Q['S-LT1-FLIGHT']['bbox'][4];sz=q[:,1]-q[40,1]+1750;sy=q[:,0]-q[40,0]+ybase
for ax in axs:ax.plot(sy,sz,color='#343e46',lw=2,label='DWG 剖面 7A54')
for k in ['S-LT1-FLIGHT','S-LT1-LOWER']:
    p=np.array(Q[k]['section_loops'][0]);axs[0].plot(p[:,1],p[:,2],color='#e07437',ls='--',lw=1.2)
    axs[1].plot(p[:,1],p[:,2],color='#e07437',ls='--',lw=1.2)
axs[0].set(xlim=(10700,19500),ylim=(1130,3900),title='1.750→3.550 m 梯段与中间平台')
axs[1].set(xlim=(14000,14800),ylim=(2480,3320),title='踏步与斜底局部 · 虚线为模型重开剖切')
fig.savefig(root/'compare/LTsection-overlay.png',dpi=150);plt.close(fig)
# A cross-section through each opening, obtained from three verified depth probe
# layers plus the reopened closed outline at the slab mid-plane.
fig,axs=plt.subplots(2,2,figsize=(12,7),layout='constrained')
for ax,(hid,h) in zip(axs.flat,sorted(qa['opening_checks'].items())):
    z=next(i for i in sp['zones'] if i['host_candidate']==h['host'])
    real=np.array(Q[h['host']]['section_loops'][0]);ax.fill(real[:,0],real[:,1],fc='#d4ad78',ec='#77562c')
    x,y,X,Y=h['profile']
    ax.add_patch(Rectangle((x,y),X-x,Y-y,fill=False,ec='#364c53',ls='--',lw=1.2))
    ax.scatter([x+1,(x+X)/2,X-1]*3,[i for i in [y+1,(y+Y)/2,Y-1] for j in range(3)],s=12,c='#008b89')
    ax.set(aspect='equal',xlim=(x-250,X+250),ylim=(y-170,Y+170),title=f"{hid} · {h['host']} · 板中剖切 Z=3450 mm")
    ax.ticklabel_format(style='plain',useOffset=False)
fig.savefig(root/'compare/openings.png',dpi=135);plt.close(fig)
def distance(p,a,b):
    p,a,b=map(np.array,(p,a,b));v=b-a;n=np.dot(v,v)
    if n<1e-14:return np.linalg.norm(p-a)
    return np.linalg.norm(p-a-np.clip(np.dot(p-a,v)/n,0,1)*v)
def edgecheck(loop,lines):
    return float(max(min(distance(p,a,b) for a,b in lines) for p in loop))
def edges(k,s):
    p=sourcepts(k,s)
    if N[k]['shape'].get('closed'):p.append(p[0])
    return list(zip(p,p[1:]))
trace=[]
for k,b in B.items():
    rc=Q[k];refs=b['refs'];epts=rc['section_loops'][0]
    if b['category']=='板':
        sid=b['sheet'];pref='666/' if sid=='A22C' else '42D/'
        kk=[i for i in refs if i.startswith((pref,'13A/','D4/')) and 'points' in N[i]['shape']]
        ed=[seg for i in kk for seg in edges(i,sid)];err=edgecheck([p[:2] for p in epts],ed)
        trace.append(dict(id=k,test='重开板截面顶点到源梁墙及洞口原生边',refs=kk,max_mm=err))
    elif k.startswith('M-W-') or k in ['F1','F1-V','F2-V']:
        ref=next(i for i in refs if i.startswith(('2717/','169D/','2716/')) and (k=='F1' and i.startswith('169D/') or k!='F1' and not i.startswith('169D/')))
        err=edgecheck([p[:2] for p in epts],edges(ref,b['sheet']))
        trace.append(dict(id=k,test='重开实体截面与原生封闭轮廓',refs=[ref],max_mm=err))
    elif k.startswith('M-B') or k in ['Z-B-WKL1','Z-B-WKL4','O-EDGE']:
        sid='A22C' if k.startswith('M-B') else '968E/7CBF' if k=='O-EDGE' else 'A230'
        kk=[i for i in refs if (i.startswith(('666/','42D/')) or i in ('7977','7978')) and 'points' in N[i]['shape']]
        x,y,_,X,Y,_=rc['bbox']; vertical=(Y-y)>X-x
        cidx=0 if vertical else 1; expected=[x,X] if vertical else [y,Y]
        values=[(a[cidx]+v[cidx])/2 for i in kk for a,v in edges(i,sid) if abs(a[cidx]-v[cidx])<.01]
        if values:trace.append(dict(id=k,test='两侧面到相应 DWG 梁边法向位置，端头另查',refs=kk,max_mm=max(min(abs(a-c) for a in values) for c in expected)))
    elif k=='S-LT1-FLIGHT':
        sr=np.column_stack((sy,sz));ed=list(zip(sr,sr[1:]))
        geom=[p[1:] for p in epts]
        trace.append(dict(id=k,test='实绘梯段剖面顶点／梯底与模型切片',refs=['7A4C/7A54','798C','798D','C751','C733'],max_mm=edgecheck(geom,ed)))
    elif k=='S-LT1-LOWER':
        sr=np.column_stack((sy,sz))
        trace.append(dict(id=k,test='平台剖面外缘和梁底与详图截面对照',refs=['7A4C/7A54','7982','7983'],max_mm=edgecheck([p[1:] for p in epts],list(zip(sr,sr[1:])))))
    elif k=='O-HOST':
        kk=[t for t in ('796D','796E','7973','7974','7977','7978','7979','797D') if t in N]
        trace.append(dict(id=k,test='共享楼层端平台实绘平面边缘',refs=kk,max_mm=edgecheck([p[:2] for p in epts],[seg for t in kk for seg in edges(t,'968E/7CBF')])))
write('qa/source-trace.json',trace)
# Rasterize actual Rhino BRep display triangles with a z-buffer, so the
# inspection cover shows the opaque solids and openings instead of wire edges.
meshes=read('qa/display-mesh.json')
def render(keys,name):
    from PIL import ImageColor
    cam=np.array([.73,-1.3,.91]);cam=cam/np.linalg.norm(cam)
    right=np.cross([0,0,1],cam);right/=np.linalg.norm(right);up=np.cross(cam,right)
    basis=np.column_stack((right,-up,cam));polys=[(k,np.asarray(poly,dtype=float)) for k in keys for poly in meshes[k]]
    proj=np.vstack([pp@basis for _,pp in polys]); W,H=1800,1000
    lo=proj[:,:2].min(0);hi=proj[:,:2].max(0);scale=min((W-80)/(hi[0]-lo[0]),(H-70)/(hi[1]-lo[1]))
    bg=np.zeros((H,W,3),dtype=np.uint8)+246;depth=np.zeros((H,W))-1e20
    for k,world in polys:
        n=np.cross(world[1]-world[0],world[2]-world[0]);ln=np.linalg.norm(n)
        if ln<.01:continue
        n/=ln
        rgb=np.array(ImageColor.getrgb(col(k)));rgb=np.clip(rgb*(.68+.40*max(0,n@[.15,-.42,.89])),0,255).astype('uint8')
        p=world@basis;p[:,:2]=(p[:,:2]-(lo+hi)/2)*scale+[W/2,H/2]
        for j in range(1,len(p)-1):
            a,b,c=p[[0,j,j+1]];xmin,ymin=np.maximum(np.floor(np.min([a[:2],b[:2],c[:2]],0)).astype(int),0)
            xmax,ymax=np.minimum(np.ceil(np.max([a[:2],b[:2],c[:2]],0)).astype(int),[W-1,H-1])
            xx,yy=np.meshgrid(np.arange(xmin,xmax+1)+.5,np.arange(ymin,ymax+1)+.5)
            den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
            if abs(den)<1e-7:continue
            u=((b[1]-c[1])*(xx-c[0])+(c[0]-b[0])*(yy-c[1]))/den
            v=((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/den
            w=1-u-v;z=u*a[2]+v*b[2]+w*c[2];ds=depth[ymin:ymax+1,xmin:xmax+1]
            take=(u>=0)&(v>=0)&(w>=0)&(z>=ds)
            bg[ymin:ymax+1,xmin:xmax+1][take]=rgb;ds[take]=z[take]
    Image.fromarray(bg).resize((1350,750),Image.Resampling.LANCZOS).save(root/'compare'/name)
render(list(Q),'solids-overview.png');render([k for k in Q if k.startswith('M-')],'solids-main.png');render([k for k in Q if k.startswith(('S-LT','O-'))],'solids-stair.png')
print('source trace',len(trace),'max',max(t['max_mm'] for t in trace),'raster and comparisons complete')

