from data import *
from geo import geo
import shutil,hashlib
v=read(run/'work/current.json');bodies=v['bodies'];ledger=v['ledger'];issue=v['issues'];hl=v['openings']
def unpack(g):
    if g.data['type']=='Polygon':return [g] if g.area>.1 else []
    return [geo(dict(type='Polygon',coordinates=p)) for p in g.data.get('coordinates',[]) if g.data['type']=='MultiPolygon']
zone=poly(pts(idx['1E5C/1E87'],'A230'));new=[]
for b in bodies:
    k=b['id']; ledgerrow=next(e for e in ledger if e['id']==k)
    copy=dict(b)
    if b['category'] in ('墙','柱') and b['group']=='BELOW' and '169D/16C4' in b['refs']:
        b['state']=ledgerrow['state']='SECTION_REVIEW';b['note']+='；相接基础有大样变标高，起点暂按默认显示。';issue.append(dict(code='基础剖面',id=k,description=b['note']))
    if b['category']!='板':new.append(b);continue
    g=geo(dict(type='Polygon',coordinates=[ring(b['points'])]+[ring(p) for p in b['inner']]))
    inter=g.intersect(zone);outside=g.minus(zone)
    if inter.area>100 and outside.area>100:
        bbrefs=[k for k in b['refs'] if k in idx and re.fullmatch(r'h=\d+',txt(idx[k]))]
        hasgrass=any(k in idx and idx[k]['shape'].get('pattern')=='GRASS' for k in b['refs'])
        issue[:]=[j for j in issue if not (j['id']==k and j['code']=='板标高／厚度')]
        for side,regions0 in [('150',unpack(inter)),('OUT',unpack(outside))]:
            for j,piece in enumerate(regions0):
                b2=dict(b);b2['id']=k+'-'+side+str(j+1);b2['parent_id']=k
                rr=[ref for ref in bbrefs if piece.buffer(.5).covered(point(pos(idx[ref],'A230')))]
                original=b['top']-b['bottom'];h=150 if side=='150' else original if bbrefs else 130
                if side=='OUT' and original==150 and not rr:h=130
                clash=(side=='150' and any(int(txt(idx[ref])[2:])!=150 for ref in bbrefs))
                b2.update(points=piece.data['coordinates'][0][:-1],inner=[a[:-1] for a in piece.data['coordinates'][1:]],bottom=b['top']-h,
                          state='SECTION_REVIEW' if clash else 'Z_REVIEW' if hasgrass else 'DRAWING',
                          note='按 1E87 的实际边界分区；'+('区域内 150 mm' if side=='150' else f'区域外 {h} mm')+'。'+('截面数字与局部标注冲突待核。' if clash else '')+(' 一层 GRASS 标高待核。' if hasgrass else ''))
                # References and raw defaults must follow the specific thickness.
                b2['refs']=list(dict.fromkeys(b['refs']+['1E5C/1E87','1E5C/1E89']));b2['bars']=[ref for ref in b['bars'] if not txt(idx[ref]).startswith('板厚')]
                b2['bars'] += [key(e) for e in sel('A234/notes',kind='DBText') if txt(e).startswith(f'板厚{h}mm')]
                if b2['state']!='DRAWING':issue.append(dict(code='板标高／厚度',id=b2['id'],description=b2['note']))
                new.append(b2)
        kids=[z for z in new if z.get('parent_id')==k];ledgerrow.update(state='REVIEW' if any(z['state']!='DRAWING' for z in kids) else 'DRAWING',note='局部厚度范围显式分段，各部件见规格。')
    else:new.append(b)
bodies=new
tie=[('1BAF','1BB0','9DA2',None),('1BB1','1BB2','9DA4',None),('1BB3','1BB4','9DA6','BC23'),('1BB5','1BB6','9DA8',None),('1BB7','1BC2','9D8E',None),('1BB8','1BB9','9D9E',None),('1BBA','1BBB','9D98',None),('1BBC','1BBD','9DA0','BC2A'),('1BBE','1BBF','9D9C',None),('1BC0','1BC1','9D9A',None)]
for a,b,call,mark in tie:
    keys=['1BAA/'+a,'1BAA/'+b];allp=pts(idx[keys[0]],'1798')+pts(idx[keys[1]],'1798');p0=boxpoly(*bbox(allp));k='FB-'+a
    refs=keys+[call,'9D8E','9D91','9D94']+([mark] if mark else [])
    note='基础图 KL1(1) 200×600；'+('已找到本跨标高文字。' if mark else '梁顶与相接基础的高差未明确，保留净跨轮廓。')
    v=dict(id=k,category='基础梁',state='DRAWING' if mark else 'PENDING',refs=refs,note=note)
    if mark:
        z=round(float(txt(idx[mark]).split('=')[-1])*1000)
        bodies.append(dict(v,group='BASE',points=p0,inner=[],sweep=None,bottom=z-600,top=z,bars=['9D91','9D94']))
    else:
        v.update(points=p0,ref_z=-4550,group='BASE');issue.append(dict(code='基础梁标高',id=k,description=note))
    ledger.append(v)
# Outer border and isolated diaphragm symbols are retained for footprint reconciliation.
for ref in ['42D/5E0','42D/5E1','42D/5E2','42D/5E3']:
    k='RIM-'+ref.split('/')[-1];note='图面外伸边界或局部回折线；需结合墙身详图、建施对应位置核定厚度与实体归属。'
    ledger.append(dict(id=k,category='外围边线',state='PENDING',refs=[ref,'98DA/98EC'],note=note,points=pts(idx[ref],'A230'),ref_z=-50,group='L01',open_curve=True));issue.append(dict(code='外边界',id=k,description=note))
def add(k,p,axis,vec,refs,bars,note,st='DRAWING',cat='梯段',group='STAIR-LT1'):
    v={'id':k,'category':cat,'state':st,'refs':refs,'note':note}
    ledger.append(v.copy())
    bodies.append(dict(v,group=group,points=p,inner=[],sweep=vec,bottom=min(q[2] for q in p),top=max(q[2] for q in p),bars=bars))
    if st!='DRAWING':issue.append(dict(id=k,code='楼梯单项',description=note))
# LT-1 upper flight and its landings were checked against section 7A54 in P1.
prev=read(old/'P1-review/components.json');oldidx=read(old/'P1-review/evidence/object-sources.json')
for b in prev['bodies']:
    if b['id'] not in ['S-LT1-FLIGHT','S-LT1-LOWER','O-HOST','O-EDGE']:continue
    if b['id']=='S-LT1-LOWER':
        # End this landing at the inside face of the return support. Section
        # vertex 36 is its outer face; the slab top (39) fixes the inner edge.
        b['points'][3][1]=b['points'][4][1]
        b['note']+='；北端按剖面支承内边收止。'
    v={'id':'LT1-'+b['id'],'category':b['category'],'state':b['status'],'refs':b['refs'],'note':b['note']}
    ledger.append(v.copy());bodies.append(dict(v,group='STAIR-LT1',points=b['points'],inner=[],sweep=b.get('extrusion'),bottom=b['z_bottom'],top=b['z_top'],bars=b['bars']))
    if b['status']!='DRAWING':issue.append(dict(id=v['id'],code='楼梯单项',description=v['note']))
pr1=next(b for b in prev['bodies'] if b['id']=='S-LT1-FLIGHT')
y1=min(q[1] for q in pr1['points']);p=idx['7A4C/7A5F']['shape']['points'];sx=min(q[0] for q in p);datum=idx['C733']['shape']['points'][0][1]-3550
p1=[[100,round(y1+a-sx,4),round(b-datum,4)] for a,b,_ in p[:-1]]
add('LT1-FLIGHT-LOW',p1,'x',[1800,0,0],['7A4C/7A5F','7E1A','7E1B','C733','7CBF','799C','799E','7CC8'],[k for k in ['7E1C','7E1D'] if k in idx and ('@' in txt(idx[k]) or '%%' in txt(idx[k]))],'从 −0.050 至 1.750 m，保留对应剖面实线与平台连接端；BT1 与截面底线需复核。','SECTION_REVIEW')
x7=idx['83CA/7E83']['shape']['points'][0][0];yf=idx['83CA/7E85']['shape']['points'][0][1]
def lt2plan(k):return [[x-x7+35100,y-yf+16300] for x,y,z in idx[k]['shape']['points']]
typ=lt2plan('9CE5/9D04');xe=max(p[0] for p in typ);yhi=lt2plan('9CE5/9D05')[0][1];ylo=min(p[1] for p in lt2plan('9CE5/9CF5'))
p=idx['844C/8453']['shape']['points'];x0=p[59][0];datum2=p[59][1]-3550
def prof(seq,y):return [[round(xe-(a-x0),4),round(y,4),round(b-datum2,4)] for a,b,z in seq]
add('LT2-FLIGHT-HIGH',prof([p[i] for i in [48,49]+list(range(60,86))],yhi),'y',[0,1400,0],['844C/8453','83CA/7E83','83CA/7E85','9CE5/9D04','9CE5/9D05','C78E','C792','87AE','87A8'],[],'1.750 至 3.550 m 实绘剖面，AT2 标示 160 mm，保留剖面与标注的厚度差异。','SECTION_REVIEW',group='STAIR-LT2')
seq=idx['8459']['shape']['points']
add('LT2-FLIGHT-LOW',prof(seq[:-1],ylo),'y',[0,1400,0],['8459','844C/8453','9CE5/9CF5','87A8','87A9','C7A4','C7AD'],[k for k in ['87AA','87AB'] if k in idx and '@' in txt(idx[k])],'−0.050 至 1.750 m，按原图剖面建形；两端细部及斜板厚度留审。','SECTION_REVIEW',group='STAIR-LT2')
add('LT2-MID',prof([p[i] for i in [44,45,46,47,86,87]],ylo),'y',[0,2900,0],['844C/8453','83CA/7E85','9CE5/9D04','C78E','875B'],['875B'],'1.750 m 中间平台，含实剖面所示下挂边。',cat='中间平台',group='STAIR-LT2')
# The upper landing is terminated at the stair enclosure support. Its downstand
# at the flight junction is picked up from the same measured section.
add('LT2-UPPER',prof([p[i] for i in [49,50,51,52,53]]+[[p[53][0],p[59][1],0],p[59]],ylo),'y',[0,2900,0],['844C/8453','9CE5/9D04','C792','875B'],['875B'],'二层端平台取至梯间支承内侧；与一层入口同位置、不同 Z。',cat='上端平台',group='STAIR-LT2')
# Avoid duplicating floor-level access slabs, which already appear in the floor ledger.
for b in bodies:
    if b['category']=='板':
        q=poly(b['points']);u,w=q.inside
        if 100<u<3800 and 11000<w<12901:b['group']='STAIR-LT1';b['note']+='；LT-1 一层入口共用'
        if 41000<u<42600 and 16400<w<19300:b['group']='STAIR-LT2';b['note']+='；LT-2 一层入口共用'
# Store the four actual retained Breps by source GUID, floor and object IDs.
previous_file=old/'P1-review/model.3dm';prevqa=read(old/'P1-review/qa/model-readback.json')
refs2=[]
for z in prev['zones']:
    k=z['host_candidate'];refs2.append(dict(id=k,guid=prevqa['objects'][k]['guid'],source='二层 P1 模型',opening=z['opening'],bottom=3400,top=3500))
# Keep complete raw records, and mark unassigned annotations; no OCR decoding.
rawrows=[e for e in rows if e['kind'] in ('DBText','MText') and any(g.split('/')[0] in ['A200','A20C','1798','A204','A208','A230','A234','A258','968E','A25E'] for g in e['groups'])]
allused=set()
for b in bodies:
    b['bars']=list(dict.fromkeys(b['bars']));b['refs']=list(dict.fromkeys(b['refs']+b['bars']))
    b['raw']=[txt(idx[k]) if k in idx else txt(oldidx[k]) for k in b['bars']];allused.update(b['bars'])
    shp=b['points']
    if b['sweep']:
        ax=next(i for i,vv in enumerate(b['sweep']) if vv!=0);flat=[[v[i] for i in range(3) if i!=ax] for v in shp];b['expected_mm3']=poly(flat).area*abs(b['sweep'][ax])
    else:
        b['expected_mm3']=(poly(shp).area-sum(poly(q).area for q in b['inner']))*(b['top']-b['bottom'])
    assert b['expected_mm3']>0 and all(k in idx or k in oldidx for k in b['refs']),(b['id'],[k for k in b['refs'] if k not in idx and k not in oldidx])
save(out/'components.json',dict(bodies=bodies,openings=hl,reference=refs2,source_model=str(previous_file),prior_hash=hashlib.sha256(previous_file.read_bytes()).hexdigest(),dwg_hash=read(out/'evidence/sources-before.json')[0]['Hash']))
save(out/'candidate-ledger.json',ledger);save(out/'issues.json',issue)
save(out/'evidence/raw-text.json',[dict(ref=key(e),groups=e['groups'],raw=txt(e),sha256=hashlib.sha256(txt(e).encode()).hexdigest(),bound=key(e) in allused) for e in rawrows])
keyset={h for b in bodies for h in b['refs']}|{h for v in ledger for h in v['refs']}
save(out/'evidence/used-sources.json',{k:idx.get(k,oldidx.get(k)) for k in sorted(keyset)})
shutil.copyfile(run/'02_evidence/native.json',out/'evidence/native.json')
shutil.copyfile(run/'work/beam-analysis.json',out/'evidence/beam-labels.json')
save(out/'evidence/registered-origins.json',dict(origins=orig,units='mm',datum='1/A=0,0; ±0.000 = 406.600 m',lt2_plan=dict(world_axis_7=x7,world_axis_F=yf,model_xy=[35100,16300]),lt2_section=dict(wcs_x0=x0,model_x0=xe,wcs_y_at_z0=datum2)))
print(len(bodies),len(ledger),len(issue),len(rawrows))

