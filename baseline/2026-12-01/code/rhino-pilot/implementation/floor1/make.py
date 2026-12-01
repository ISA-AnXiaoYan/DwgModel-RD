from data import *
from geo import geo,union
import hashlib,shutil
from beam_map import beam_map
spec=[];ledger=[];issue=[];hlist=[];seen=set()
def record(k,cat,st,refs,why=''):
    if k in seen:raise ValueError(k)
    seen.add(k);v=dict(id=k,category=cat,state=st,refs=list(dict.fromkeys(refs)),note=why);ledger.append(v);return v
def problem(code,msg,k):issue.append(dict(code=code,id=k,description=msg))
def add(k,cat,grp,pp,bot,top,refs,bars=(),st='DRAWING',why='',inners=(),sweep=None):
    row=record(k,cat,st,list(refs)+list(bars),why)
    v=dict(row,group=grp,points=pp,inner=list(inners),bottom=bot,top=top,bars=list(dict.fromkeys(bars)),sweep=sweep)
    spec.append(v);return v
def pending(k,cat,group,pp,z,refs,why,code):
    v=record(k,cat,'PENDING',refs,why);v.update(points=pp,ref_z=z,group=group);problem(code,why,k);return v
def ps(g):return g.data['coordinates'][0][:-1]
def parts(g):
    t=g.data['type']
    if t=='Polygon':return [g] if g.area>0 else []
    if t=='MultiPolygon':return [geo(dict(type='Polygon',coordinates=p)) for p in g.data['coordinates']]
    return [geo(v) for v in g.data.get('geometries',[]) if v['type']=='Polygon']
def setbars(ref,group,lay):
    n=int(ref,16);return [f'{i:X}' for i in range(n+1,n+9) if f'{i:X}' in idx and layer(idx[f'{i:X}'])==lay and group in idx[f'{i:X}']['groups'] and (all(f'{j:X}' in idx and layer(idx[f'{j:X}'])==lay for j in range(n+1,i)))]
star=geometry(idx['42D/624'],'A230')
def inlow(p):return star.covered(point(p))
foundation=[];base_to_wall={}
names=sel('1798/full','S-BASE-TEXT','DBText');leads=sel('1798/full','S-BASE-TEXT','Line')
fshape={key(e):geometry(e,'1798') for e in sel('1798/full','S-BASE','Polyline','169D')}
# Five direct-position tags and ambiguous near labels are reconciled by axis, wall
# footprint and neighbouring dimension strings from the foundation plan.
baseids=['16BC','16A3','16A6','16A7','16A8','16A9','16AA','16AB','16AC','16AD','16AE','16AF','16B0','16B1','16B2','16B3','16B4','16B5','16B6','16B7','16B8','16B9','16BA','16BB','16BD','16BE','16BF','16C0','16C1','16C3','16C4']
# BPB11 can be located only once the actual boundary source has been identified.
refbase={f'169D/{h}':next(e for e in names if txt(e).startswith(f'BPB{i} ')) for i,h in enumerate(baseids,1) if h!='X11'}
for h,ref in {'16C2':'19CC','16C6':'10B1','16C7':'10B4','16C5':'10B6','16C8':'10B8'}.items():refbase['169D/'+h]=idx[ref]
tops=collections.defaultdict(list)
for e in names:
    if not txt(e).startswith('基顶标高'):continue
    q=point(pos(e,'1798'));ds=sorted((v.dist(q),k) for k,v in fshape.items())
    if ds[0][0]<350 and ds[1][0]-ds[0][0]>350:tops[ds[0][1]].append(e)
for fk,g in fshape.items():
    tag=refbase.get(fk);refs=[fk,'9D75']+([key(tag)] if tag else [])
    zrefs=tops[fk];zz={round(float(txt(e).split('=')[-1])*1000) for e in zrefs}
    refs+=[key(e) for e in zrefs];z=next(iter(zz)) if len(zz)==1 else -4550
    name=txt(tag) if tag else '';m=re.search(r'h=(\d+)',name)
    bars=setbars(key(tag),'1798/full','S-BASE-TEXT') if tag else []
    bars=[k for k in bars if '%%' in txt(idx[k]) or '@' in txt(idx[k])]
    k='F-'+fk.split('/')[-1]
    foundation.append((fk,g,z,refs))
    if not m or len(zz)>1 or fk.endswith('/16C4'):
        pending(k,'基础','BASE',ps(g),z,refs,'平面可定位；DJ／变标高放样或局部基础截面尚待核对。','基础剖面')
    else:
        p=pos(tag,'1798')
        matching=[key(edge) for edge in leads for ab in [pts(edge,'1798')] if any(math.dist(p,ab[t])<600 and g.dist(point(ab[1-t]))<15 for t in (0,1))]
        why=name+'；'+('局部基顶' if zrefs else '按 9D75 未注明基顶默认值')
        if len(matching)!=1:
            why+='；截面编号按轴位与尺寸对应，原生引线两端未唯一对上，须复核编号。'
            problem('基础编号对应',why,k)
        add(k,'基础','BASE',ps(g),z-int(m[1]),z,refs+matching,bars,'DRAWING' if len(matching)==1 else 'LINK_REVIEW',why)
# Wall/column concrete, with edge reinforcement subregions retained as attributes.
for sid,top,dst in [('A200','2716','BELOW'),('A20C','2717','STOREY')]:
    eset=sel(sid+'/full','S-WALL','Polyline',top)
    tags=sel(sid+'/full','TEXT','DBText'); tlines=sel(sid+'/full','TEXT','Line')
    details='A204/detail' if dst=='BELOW' else 'A208/detail'
    lib=sel(details,kind='DBText')
    for e in eset:
        g=geometry(e,sid);p=ps(g);cent=g.inside; att=[];bars=[];refs=[key(e),sid]
        for tag in tags:
            s=txt(tag)
            if not re.match(r'^(?:[A-Za-z]*[Zz]\d|Q\d)',s):continue
            ref=tag['handle']
            leader=next((l for l in tlines if int(l['handle'],16)==int(ref,16)+1),None)
            if not leader or g.dist(point(pts(leader,sid)[0]))>1:continue
            att.append(s);refs.extend([key(tag),key(leader)])
            matches=[l for l in lib if txt(l)==s]
            if len(matches)==1:
                h=matches[0];refs.append(key(h))
                # Common table rows have 800 mm line spacing; enforce the table
                # borders at each raw-text row, including merged designation cells.
                tx,ty,_=h['shape']['position']
                for level in [-1600,-2400]:
                    yy=ty+level;walls=[]
                    if 'table_edges' not in globals():table_edges={}
                    if details not in table_edges:
                        vs=[]
                        for j in sel(details,'tab','Polyline'):
                            pts0=j['shape']['points']
                            for a,b in zip(pts0,pts0[1:]):
                                if abs(a[0]-b[0])<.05:vs.append((a[0],min(a[1],b[1]),max(a[1],b[1])))
                        table_edges[details]=vs
                    cx=[a for a,b,c in table_edges[details] if b<yy<c]
                    lo=max((x for x in cx if x<tx),default=tx-1500);hi=min((x for x in cx if x>tx),default=tx+1500)
                    for raw in lib:
                        x,y,_=raw['shape']['position']
                        if lo<x<hi and abs(y-yy)<200 and ('@' in txt(raw) or '%%' in txt(raw) or any(0xe000<=ord(ch)<0xf900 for ch in txt(raw))):bars.append(key(raw))
        cat='柱' if any(s.startswith('KZ') for s in att) else '墙'
        k=('B-' if dst=='BELOW' else 'U-')+e['handle']
        linked=[v for v in foundation if v[1].buffer(2).covered(point(cent))]
        cut=-1300 if inlow(cent) else -50
        if dst=='STOREY':
            add(k,cat,dst,p,cut,3550,refs+(['F95','42D/625'] if cut==-1300 else ['F8A']),bars,why='一层结构面至二层板面；'+','.join(att))
        elif len(linked)==1:
            fk,fg,z,srefs=linked[0];add(k,cat,dst,p,z,cut,refs+srefs,bars,why='基顶至一层结构面；'+','.join(att))
        else:pending(k,cat,dst,p,cut,refs,'1# 竖向轮廓明确，未能在 1# 基础轮廓中唯一确定起点，相关地下室图待补。','基顶归属')
beamdata=read(run/'work/beam-analysis.json');bm=beamdata['spans'];labs=beamdata['labels']
offsets=sel('A230/full','S-BEAM-TEXT','DBText')
for e in offsets:
    p=pos(e,'A230');s=txt(e);ang=e['shape']['rotation']%(math.pi)
    if '楼梯' in s or (min(abs(ang),abs(ang-math.pi),abs(ang-math.pi/2))>.07):continue
    ax=0 if min(ang,math.pi-ang)<.07 else 1
    cs=[]
    for i,b in enumerate(bm):
        if ax!=b['ax'] or not b['start']-20<=p[ax]<=b['end']+20:continue
        dist=abs(b['side']+b['w']/2-p[1-ax]);cs.append((dist,i))
    if cs and min(cs)[0]<1120:bm[min(cs)[1]].setdefault('offsets',[]).append(key(e))
beamplan=[]
for i,b in enumerate(bm):
    a,c,l,w=b['start'],b['end'],b['side'],b['w'];p=boxpoly(a,l,c,l+w) if b['ax']==0 else boxpoly(l,a,l+w,c);g=poly(p)
    k='L-'+str(i+1).zfill(3)
    if i==22 and g.covered(point(pos(idx['1E5C/1EA0'],'A230'))) and not b['labels']:
        record(k,'边对候选','EXCLUDED',b['refs']+['1E5C/1EA0'],'此处有板厚 h=120 标注，归入板域。');continue
    beamplan.append(g)
    tags=b['labels'] or ([b['inherited']] if b.get('inherited') else [])
    refs=b['refs']+['F8A','F8B'];bars=[];offset=b.get('offsets',[])
    for t in tags:
        refs+=[t['ref'],t['leader']]+([t['type_ref']] if t.get('type_ref') else []);bars+=t['bars']
    refs+=offset; ss={tuple(t['section']) for t in tags if t['section']}
    hs=[txt(idx[h]) for h in offset]
    if len(ss)!=1 or next(iter(ss))[0]!=w:
        pending(k,'梁','L01',p,-50,refs,'量得宽 '+str(w)+' mm；'+('、'.join(t['raw'] for t in tags) if tags else '缺唯一对应截面')+'，截面关系待核。','梁截面');continue
    depth=next(iter(ss))[1];z=-50;st='DRAWING';why='、'.join(t['raw'] for t in tags)
    if not b['labels'] and b.get('inherited'):
        why+='；同一直线同宽梁段按多跨集中标注延续，单跨截面归属待审。'
        st='LINK_REVIEW';problem('多跨梁编号对应',why,k)
    if any('双梁' in s for s in hs):
        pending(k,'梁','L01',p,-50,refs,'双梁注记要求同 XY 两道不同标高；各自截面或支承范围需确认。','双梁');continue
    if any('405.300' in s for s in hs):z=-1300
    elif any('(-0.050)' in s for s in hs):z=-100
    elif inlow(g.center):
        st='Z_REVIEW';why+='；局部低区的未单注梁顶暂以层基准显示，梁顶待核'
    if st=='Z_REVIEW':problem('梁标高',why,k)
    if '楼梯' in ''.join(txt(q) for q in offsets if key(q) in offset):st='Z_REVIEW'
    add(k,'梁','L01',p,z-depth,z,refs,bars,st,why)
for l in labs:
    if 'span_index' in l:continue
    refs=[l['ref']]+([l['leader']] if l['leader'] else [])
    if l['ref']=='A5D6':
        p=[pts(idx['42D/626'],'A230')[0],pts(idx['42D/629'],'A230')[-1],pts(idx['42D/622'],'A230')[-1],pts(idx['42D/622'],'A230')[0]]
        refs+=['42D/622','42D/626','42D/629'];beamplan.append(poly(p));why='斜梁标注 450×800；轮廓法向宽约 400 mm。'
    else:p=[l.get('anchor',[0,0])];why='有梁标注，平面边线未找到唯一净跨。'
    pending('LBL-'+l['ref'],'梁','L01',p,-50,refs,why,'梁截面')
# The slab rectangles are derived from the DWG net contour arrangement, never
# from text extents. Subtract wall/beam strips to split connected junction faces.
from geo import geo
wallgeom=[geometry(e,'A230') for e in sel('A230/full','S-WALL','Polyline','D4')]
taken=union(beamplan+wallgeom)
cuts=[(key(e),geometry(e,'A230')) for e in sel('A230/full','S-HOLE','Polyline','42D') if e['shape']['closed']]
stairs=[('42D/5F0',poly(boxpoly(100,13100,3800,19300))),('42D/5F5',poly(boxpoly(35200,16400,40860,19300)))]
# Stair 2 clear floor opening is the true bounded polygon, not its box.
seeds=[(key(e),point(pos(e,'A230'))) for e in sel('A230/full','S-STRS','DBText','42D')]
grass=[(key(e),geometry(e,'A230')) for e in sel('A230/full','S-PATT-SOLD','Polyline','42D') if e['shape']['closed'] and (idx.get('42D/'+f'{int(e["handle"],16)+1:X}',{}).get('shape',{}).get('pattern')=='GRASS' or idx.get('42D/'+f'{int(e["handle"],16)-1:X}',{}).get('shape',{}).get('pattern')=='GRASS')]
# Adjacent hatch handles are not sufficient for the STARS/GRASS distinction.
hatches=sel('A230/full','S-PATT-SOLD','Hatch','42D')
grass=[]
for h in hatches:
    if h['shape']['pattern']!='GRASS':continue
    bd=[round(v-(orig['A230'][0] if i%2==0 else orig['A230'][1]),2) for i,v in enumerate(h['bb'])]
    choices=[(max(abs(x-y) for x,y in zip(bbox(pts(p,'A230')),bd)),key(p),geometry(p,'A230')) for p in sel('A230/full','S-PATT-SOLD','Polyline','42D') if p['shape']['closed']]
    delta,k,g=min(choices,key=lambda v:v[0]);assert delta<1;grass.append((key(h),g))
region150=poly(pts(idx['1E5C/1E87'],'A230'))
thick=[(e,point(pos(e,'A230'))) for e in sel('A230/full','S-SLAB-TEXT','DBText') if re.fullmatch(r'h=\d+',txt(e))]
slab_proof=[]
for e in sel('A230/full'):
    if e['top'] not in ['42D','D4'] or layer(e) not in ['S-BEAM-CONCRETE','S-WALL','S-BDER','S-HOLE']:continue
    p=pts(e,'A230')
    if len(p)>1:slab_proof.append((key(e),line(ring(p) if e['shape'].get('closed') else p)))
basefaces=section_faces()
slabparts=[]; faceaccount=[]; openings=[]; seenhole=set()
for i,f in enumerate(basefaces):
    candidate=f.minus(taken);pieces=[]
    for j,g in enumerate(parts(candidate)):
        tag=f'S-{i:03}-{j}';area=g.area
        if area<10000:pieces.append([tag,'边界／接缝余量',area]);continue
        hole=next((k for k,h in cuts if h.intersect(g).area>area*.97),None)
        stair=next((k for k,p in seeds if g.covered(p)),None)
        if hole or stair:
            tag2=hole or stair
            openings.append((tag2,g,'楼梯井' if stair else '整板区开口'));seenhole.add(tag2);pieces.append([tag,'开口',area]);continue
        rr0=g.radius;bd=bbox(ps(g))
        if area<1e5 or rr0<320:
            # Some small full-bay plates and eaves are real: use a thickness
            # marker, or explicitly retain the source projection for later review.
            if not any(g.buffer(3).covered(p) for e,p in thick):
                pieces.append([tag,'窄边／构件接合或外挑边',area])
                if area>2e5 and (bd[0]<-100.5 or bd[2]>58501 or bd[1]<-101 or bd[3]>27301):
                    pending(tag,'外挑边','L01',ps(g),-50,['42D/5DD','42D/5E0','42D/5E1'],'外围边线可见，外挑宽度／剖面及构件归属待核。','外边界')
                continue
        if area<.2e6:pieces.append([tag,'细部边缘',area]);continue
        boundary_refs=[k for k,q in slab_proof if q.dist(g.bd)<.25]
        slabparts.append((tag,g,boundary_refs));pieces.append([tag,'板域',area])
    faceaccount.append(dict(face=i,area_mm2=f.area,after_subtraction=pieces))
# Include small notch cuts into host extrusion area accounting, including cutter
# bays already separated by the DWG's own enclosing edge lines.
for hk,hg in cuts:
    if hk not in seenhole:openings.append((hk,hg,'板边／局部开口'));seenhole.add(hk)
regions=[];mapped_h=set(); marker_match=set()
for k,g,refs in slabparts:
    cands=[(e,p) for e,p in thick if g.buffer(3).covered(p)]
    hv={int(txt(e)[2:]) for e,p in cands}
    marker_match.update(key(e) for e,p in cands)
    aa=g.area; lows=star.intersect(g).area/aa; special=[(h,gr.intersect(g).area/aa) for h,gr in grass if gr.dist(g)<1]
    matched=[h for h,ratio in special if ratio>.35];mapped_h.update(matched)
    ratio150=region150.intersect(g).area/aa
    thickmm=next(iter(hv)) if len(hv)==1 else 150 if ratio150>.98 else 130
    ref=list(refs)+['A230','F94','F8A']+[key(e) for e,p in cands]+matched
    z=-1300 if lows>.95 else -50;st='DRAWING';desc=[]
    if lows>.95:ref+=['F95','F97','42D/625','9D75']
    if ratio150>.02:ref+=['1E5C/1E87','1E5C/1E89']
    if matched:st='Z_REVIEW';desc.append('一层 GRASS 与 H−0.050 的 DOTS 图例不同；按楼层基准 -50 mm 定位显示，局部板面待核。');ref+=['F8D','F8F']
    if (.03<ratio150<.97 or (ratio150>.90 and hv and hv!={150}) or len(hv)>1 or .03<lows<.95):
        st='SECTION_REVIEW';desc.append('局部板厚／标高范围与板区不完全一致，当前所示截面仅用于审查。')
    if st!='DRAWING':problem('板标高／厚度',' '.join(desc),k)
    rebar=[]
    # In-panel raw callouts and the applicable written default when available.
    for e in sel('A234/full','FSK_FTEXT','DBText'):
        if ('@' in txt(e) or '%%' in txt(e)) and g.covered(point(pos(e,'A234'))):rebar.append(key(e))
    for e in sel('A234/notes',kind='DBText'):
        if txt(e).startswith(f'板厚{thickmm}mm'):rebar.append(key(e))
    pref=[key(e) for e in sel('A230/full','叠合板','Circle') if g.covered(point(xy(e['shape']['center'],'A230')))]
    desc+=['叠合板总厚' if pref else '按图例余者现浇'];ref+=pref+['F89','F8C']
    geom=g
    for hk,hg in cuts:
        if hg.dist(g)<=.3:
            intr=geom.intersect(hg).area
            if intr>.1:geom=geom.minus(hg)
            ref.append(hk)
    for j,piece in enumerate(parts(geom)):
        if piece.area<10:continue
        code=k if j==0 else k+'-'+str(j)
        b=add(code,'板','L01',ps(piece),z-thickmm,z,ref,rebar,st,' '.join(desc),[a[:-1] for a in piece.data['coordinates'][1:]])
        regions.append((code,piece))
for h,g,typ in openings:
    hosts=[k for k,p in regions if p.dist(g)<.5]
    hlist.append(dict(id='OPEN-'+h.split('/')[-1],refs=[h,'F93'],points=ps(g),type=typ,adjacent_slabs=hosts,check='重开模型时在开口内取样；楼梯构件单独计'))
for e,p in thick:
    if key(e) not in marker_match:
        problem('未绑定板标注','原文 '+txt(e)+'；插入点不在已识别完整板区。',key(e))
for h,g in grass:
    if h not in mapped_h:problem('填充对应','GRASS 区未唯一分配给可建板区。',h)
save(out/'evidence/plan-face-ledger.json',faceaccount)
# Preserve the exact four previously approved separate-storey solids later by
# importing their original Breps and attributes rather than copying elevations.
save(run/'work/current.json',{'bodies':spec,'ledger':ledger,'issues':issue,'openings':hlist})
print(Counter if False else collections.Counter((v['category'],v['state']) for v in ledger),'slabs',len(regions),'openings',len(hlist),'issues',collections.Counter(i['code'] for i in issue))

