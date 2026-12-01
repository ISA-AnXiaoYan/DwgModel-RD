"""P1 drawing-specific reconciliation of the frozen P0 candidates."""
import hashlib,json,math,sys
from pathlib import Path
from collections import Counter
run=Path(sys.argv[1]); out=run/'P1-review'
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'review'))
from plan_faces import bounded_faces
def read(p):return json.loads((run/p).read_text('utf-8-sig'))
def save(name,data):(out/name).write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf-8')
rows=read('02_evidence/native.json')['rows']
def key(e):return '/'.join([b['handle'] for b in e['chain']]+[e['handle']])
idx={key(e):e for e in rows}
tr=read('01_p0/transforms.json')
ledger=read('03_spec/candidate-ledger.json')
cand={v['id']:v for v in ledger['physical']+ledger['openings']}
zones=read('02_evidence/slab-elevation-check.json')['zones']
def pts(k,sheet):
    ox,oy=tr[sheet]['origin']
    return [[round(a-ox,5),round(b-oy,5)] for a,b,_ in idx[k]['shape']['points']]
def rect(a,b,c,d):return [[a,b],[c,b],[c,d],[a,d]]
def raw(k):return idx[k]['shape']['raw']
def unique(xs):return list(dict.fromkeys(xs))
def area(ps):return abs(sum(x*v-y*u for (x,y),(u,v) in zip(ps,ps[1:]+ps[:1]))/2)
def inside(p,q):
    n=False;x,y=p
    for (a,b),(c,d) in zip(q,q[1:]+q[:1]):
        if (b>y)!=(d>y) and x<(c-a)*(y-b)/(d-b)+a:n=not n
    return n
def enclosed_text(group,layer,poly,sheet):
    x,y=tr[sheet]['origin']
    return [key(e) for e in rows if group in e['groups'] and e['layer']==layer and 'position' in e['shape'] and
            inside([e['shape']['position'][0]-x,e['shape']['position'][1]-y],poly) and
            any(t in e['shape']['raw'] for t in ('@','%%','\ue532','\ue533'))]
bodies=[]; pending={}; features=[]
def member(ident,cat,sheet,poly,bot,top,refs=(),bars=(),status='DRAWING',holes=(),note='',owner=None):
    owner=owner or ident
    body=dict(id=ident,owner=owner,category=cat,sample=cand[owner]['sample'],sheet=sheet,points=poly,z_bottom=bot,z_top=top,
              refs=unique(cand[owner]['evidence_refs']+list(refs)+list(bars)),bars=unique(bars),status=status,note=note,holes=list(holes),axis='z')
    bodies.append(body);return body
def hold(ident,reason,poly=None,z=None):
    pending[ident]=dict(reason=reason,points=poly,z=z)
def beamrows(h):
    refs=[]
    for i in range(int(h,16)+1,int(h,16)+9):
        k=f'{i:X}'
        if k not in idx or idx[k]['layer']!='梁集中标注':break
        refs.append(k)
    return refs
for v in ledger['physical']:
    ident=v['id']
    if ident.startswith('M-S-'):
        poly=v['points']
        zone=next((z for z in zones if z['host_candidate']==ident),None)
        holes=[h for h in ledger['openings'] if h.get('host_candidate')==ident]
        bars=[('1E0E' if zone else '1E10')]+enclosed_text('A238/M','FSK_FTEXT',poly,'A238')
        refs=['F9C','F9E','F9B','FA6','A238']
        symbols=[key(e) for e in rows if 'A22C/M' in e['groups'] and e['kind']=='Circle' and e['layer']=='叠合板' and inside([e['shape']['center'][i]-tr['A22C']['origin'][i] for i in (0,1)],poly)]
        refs+=symbols or []
        note=('叠合板，总厚度' if symbols else '按图例余者现浇')+'；板配筋表为未注默认，板图局部原文单列，未作钢筋深化'
        if zone:refs+=[zone['t3'],zone['thickness_ref'],zone['opening'],zone['rebar_sheet'],'FA1','F9F','F9D','FA5'];note+='；Z-01 用户试点口径，XY 取梁墙净边'
        member(ident,'板','A22C',poly,3400 if zone else 3420,3500 if zone else 3550,refs,bars,'USER_Z_REVIEW' if zone else 'DRAWING',holes,note)
    if ident.startswith('M-W-'):
        h=ident.rsplit('-',1)[1]
        # Source designations follow actual leader endpoints at edges of each wall.
        tags={'180':['68BB','6918','7662'],'181':['68B8','6915','7665'],'182':['6927'],'183':['68B2'],'184':['68AF','6912','7668'],'185':['68AC'],'186':['68A9','6924'],'187':['68A6','6921'],'188':['68A3','691E']}[h]
        # The detail-table subheaders split only the designation row.
        # The longitudinal and transverse reinforcement cells below are shared.
        bar_types={'YBZ3':['3106','3107'],'YBZ1a':['2FAA','3356'],'YBZ4a':['3245','3358'],
                   'GBZ5':['30F1','30F2'],'GBZ7':['31E0','31E1'],'GBZ1':['2F49','335A']}
        b=[k for t in tags for k in bar_types.get(raw(t),[])]
        member(ident,'墙','A20C',v['points'],-50,3550,tags+['A20C','A22C'],b,note='L01→L02 结构分段；边缘构件分区按同一混凝土实体归属；未匹配的详图配筋见未分配原文库')
# Plan edge evidence paired with section callouts. Net endpoints follow the faces
# of the end supports. Gross member intersections at intermediate beams are audited.
beamlist=[
 ('A1',8300,-100,15100,100,'A7EF','A7F3','672 7AF',750,None),('A2',16100,-100,22900,100,'A7EF','A7F3','674 7B0',750,None),
 ('C1',8700,8400,14700,8600,'A77D','A877','6F6 7D9',600,None),('C2',16500,8400,22500,8600,'A77D','A783','6FA 7DA',600,None),
 ('D1',8300,10800,14700,11000,'A7CD','A7D0','699 7C3',600,None),('D2',16500,10800,22500,11000,'A77D','A781','69D 7C4',600,None),
 ('I1',7900,5400,15500,5650,'A89D','A8A0','759 7F2',600,'1C88'),('I2',15700,5400,23300,5650,'A89D','A8A0','752 7EF',600,'1C87'),
 ('7800',7700,1550,7900,7600,'A7A2','A7A6','710 711',800,None),('15600',15500,1550,15700,7600,'A798','A79C','714 715',800,None),
 ('23400',23300,1550,23500,7600,'A79D','A7A1','704 705',800,None),('11700',11600,100,11800,8400,'A87E','A883','70A 70B',600,None),
 ('19500',19400,100,19600,8400,'A87E','A881','706 707',600,None),('CD7800',7700,8600,7900,10800,'A74F','A752','729 72A',600,None),
 ('CD15600',15500,8600,15700,10800,'A856','A859','727 728',600,None),('CD23400',23300,8600,23500,10800,'A856','A864','725 726',600,None)]
for k,x,lead,edges,off in [('9550',9550,'A8AC','762 763','1C8C'),('13850',13850,'A8AE','764 765','1C8D'),('17350',17350,'A8B0','766 767','1C8E'),('21650',21650,'A8B2','768 769','1C8F')]:
    beamlist.append(('L1-'+k,x-100,5650,x+100,8400,'A741',lead,edges,400,off))
for k,a,b,c,d,h,lead,edges,depth,offset in beamlist:
    z=3500 if offset else 3550
    refs=['666/'+t for t in edges.split()]+[lead,h,'F9C','F9D']+(['1C7E/'+offset] if offset else [])
    member('M-B-'+k,'梁','A254',rect(a,b,c,d),z-depth,z,refs,beamrows(h),note=raw(h)+'；以端部净边截断；跨中梁梁接合计毛体积')
for k,h in [('Z-S-1','1E90'),('Z-S-2','1E8E')]:
    v=cand[k];member(k,'板','A230',v['points'],-1550,-1300,['F95','F97','9D75','42D/624','42D/625','1E5C/'+h,'1BE1/1BE4'],enclosed_text('A234/Z','FSK_FTEXT',v['points'],'A234'),note='STARS 区，405.300−406.600 m；总厚 250 mm。按成型后的整体轮廓展示，后浇带施工阶段待核')
member('Z-B-WKL1','梁','A258',rect(23000,19500,23400,26800),-2000,-1300,['42D/56B','42D/56C','42D/628','1C51/1C76'],beamrows('A5D2'),note='WKL1(1) 400x700，净跨')
member('Z-B-WKL4','梁','A258',rect(23500,26900,29150,27300),-2000,-1300,['42D/569','42D/56A','1C51/1C73'],beamrows('A704'),note='WKL4(3) 400x700，保留试点内完整支承间的一跨')
# L9 section is known. Its top level lacks a member-specific marker, while
# the local grid has multiple level meanings. Index the known footprint only.
za=pts('42D/626','A230');zb=pts('42D/627','A230')
hold('Z-B-L9','L9 截面 400×650；STARS 明确板区，相邻梁分别标高，L9 梁顶尚待对应。',[za[-1],za[-2],zb[0],zb[1]],-1300)
sl=pts('42D/622','A230');ll=pts('42D/629','A230')
a,b=sl;dx,dy=b[0]-a[0],b[1]-a[1]
width=abs(dx*(ll[-1][1]-a[1])-dy*(ll[-1][0]-a[0]))/math.hypot(dx,dy)
hold('Z-B-WKL2',f'斜梁 WKL2 标注 450×800；实体边线法向间距为 {width:.2f} mm，截面与净边不一致。',[pts('42D/626','A230')[0],ll[-1],sl[-1],sl[0]],-1300)
for h in ('10F','110'):
    hold('Z-V-'+h,'低区支承截面 500×500 可定位，基顶／地下室关联未逐根确认，顶底未闭合。',pts('D4/'+h,'A230'),-1300)
member('F1','基础','1798',cand['F1']['points'],-5900,-5200,['1074','1073','9D75'],['1072','1073'],note='BPB14 h=700 的平板区域总几何')
hold('F2','DJ01,600、局部基顶 −5200 与平面 2100×2100 已读出。缺少可核对的竖向剖面或构造，现交付定位轮廓。',cand['F2']['points'],-5200)
member('F1-V','墙','A200',pts('2716/127','A200'),-5200,-50,['2716/127','780B','A200','3583','3601','2A65','27C2'],['27C4','27C5','2A67','2A68'],note='3/A 从已标注基顶至一层的支承墙段')
member('F2-V','柱','A200',pts('2716/10D','A200'),-5200,-50,['2716/10D','780F','441B','2B67','2B68'],['2B69','2B6A'],note='8/A KZ1，600×600，按基顶→一层选区分段')
# Use the explicit stair-location instruction to resolve the 10.21 mm plan
# offset. Use one upper landing, also owned by the opening host in the ledger.
upper=next(f for f in bounded_faces(rows,'A22C/OS',*tr['A22C']['origin']) if 6.9e6<f['area']<7.1e6)
sec=pts('7A4C/7A54','968E/7CBF')  # section-local delta only, never used for XY registration
plan=pts('798D','968E/7CBF')
y_hi=min(p[1] for p in plan); y_low=max(p[1] for p in plan)
x_left=plan[0][0]; x_right=pts('798C','968E/7CBF')[0][0]
upper_poly=[[x,y_hi-200 if abs(y-12900)<0.01 else y] for x,y in upper['points']]
member('O-HOST','楼梯上平台','968E/7CBF',upper_poly,3430,3550,upper['evidence']+['7977','7978','1C7E/1CA8','7DB6','7A4C/7A54'],['7DB6'],note='同一实体亦为 S-LT1 上端平台；按定位详楼梯采用 LT-1 净边，与结构平面相差 10.21 mm')
member('O-EDGE','楼梯平台梁','968E/7CBF',rect(100,y_hi-200,3800,y_hi),3150,3550,['7977','7978','A84A','A84B','A74C','7A4C/7A54','1C7E/1CA8'],beamrows('A74C'),note='截面 200×400，详图定位，上平台端梁')
x0,z0=sec[40]
def section(i):
    x,z=sec[i];return [round(x_left,5),round(y_low+x-x0,5),round(1750+z-z0,5)]
flight=[section(i) for i in [31,32]+list(range(41,68))]
def sweep(ident,profile,extr,refs,bars,note):
    body=member(ident,'楼梯梯段' if 'FLIGHT' in ident else '楼梯下平台','968E/7CBF',profile,min(p[2] for p in profile),max(p[2] for p in profile),refs,bars,note=note,owner='S-LT1')
    body.update(axis='x',extrusion=extr)
sweep('S-LT1-FLIGHT',flight,[x_right-x_left,0,0],['7A4C/7A54','7E2E','7E2F','798C','798D','7E28','C751','C733'],['7E30','7E31'],'AT2；1.750→3.550 m；实剖面踏步及板底，14 级、13 个踏面、宽 1800 mm')
bodies[-1]['status']='SECTION_REVIEW'
bodies[-1]['note']+='。保留实绘剖面；踏步内角到斜底线的法向距离约 150 mm，平面 AT2 标示 160 mm。LT-THICK 待核。'
# Middle landing has a downstand at its south edge and a separately drawn
# perimeter support at the north edge. Retain up to the inner face of that support.
landing=[section(i) for i in [33,34,35,36,39,40]]
for p in landing:p[0]=100
sweep('S-LT1-LOWER',landing,[3700,0,0],['7A4C/7A54','7982','7983','79B8','796F','7970','7DB6'],['7DB6'],'中间平台 + 剖面下挂边，平台板厚 120；北侧支承内边收止')
hold('O-LT1','楼梯间由平台及分立边梁围合，1–2/D–G 内未找到连续绕井的单一宿主板。保留井区空域并进行实测剖面检查，整井与区外相邻板的归属待核。',rect(100,y_hi,3800,19300),3550)
for b in bodies:
    assert all(k in idx for k in b['refs']),[k for k in b['refs'] if k not in idx]
    assert b['z_top']>b['z_bottom']
    if b['axis']=='z':
        b['expected_volume_mm3']=(area(b['points'])-sum(area(h['points']) for h in b['holes']))*(b['z_top']-b['z_bottom'])
    else:
        b['expected_volume_mm3']=area([[y,z] for x,y,z in b['points']])*b['extrusion'][0]
    b['rebar_raw']=[{'ref':k,'raw':raw(k),'sha256':hashlib.sha256(raw(k).encode('utf8')).hexdigest()} for k in b['bars']]
    if b['category']=='梁': b['section']=next((raw(k) for k in b['refs'] if 'raw' in idx[k]['shape'] and 'x' in raw(k).lower() and idx[k]['layer']=='梁名称编号'),'见定位截面')
    elif b['axis']=='x':b['section']='详剖面 / '+b['note']
    else:b['section']='精确平面轮廓 × '+str(round(b['z_top']-b['z_bottom'],3))+' mm'
for ident,p in pending.items():
    p['refs']=cand[ident]['evidence_refs']+({'Z-B-WKL2':['42D/622','42D/626','42D/629'],'Z-B-L9':['42D/626','42D/627']}.get(ident,[]))
# Preserve full P0 archive for evidence beyond the currently bound strings.
from shutil import copy2
for f in ['02_evidence/native.json','02_evidence/native-original.json','01_p0/transforms.json','00_input/source-manifest.json','02_evidence/slab-elevation-check.json','01_p0/levels-zones.json']:
    copy2(run/f,out/'evidence'/Path(f).name)
allrefs=unique([ref for b in bodies for ref in b['refs']]+[ref for v in cand.values() for ref in v['evidence_refs']]+[ref for p in pending.values() for ref in p['refs']])
save('evidence/object-sources.json',{k:idx[k] for k in allrefs})
used={k for b in bodies for k in b['bars']}
strings=[{'ref':key(e),'groups':e['groups'],'raw':e['shape']['raw'],'link':'object' if key(e) in used else 'sheet_only','sha256':hashlib.sha256(e['shape']['raw'].encode('utf8')).hexdigest()} for e in rows if e['kind'] in ['DBText','MText'] and e['groups'] and ('%%' in e['shape']['raw'] or '@' in e['shape']['raw'] or any(0xe000<=ord(c)<=0xf8ff for c in e['shape']['raw']))]
save('evidence/raw-text.json',strings)
save('components.json',{'units':'mm','source_hash':next(i['source_sha256'] for i in read('00_input/source-manifest.json') if i['copy'].endswith('t3.dwg')),'datum':'1/A at ±0.000; absolute 406.600 m','decision':'四处 100 mm 板按用户批准的低标高 3500 mm 建模。板底 3400 mm，问题 Z-01 保留供审查。','bodies':bodies,'pending':pending,'zones':zones,'stair_shared_upper':'O-HOST','source_lookup':'evidence/native.json; join chain[].handle and leaf handle with /','raw_texts':'evidence/raw-text.json'})
assert set(cand)==set(pending)|{b['owner'] for b in bodies}|{h['id'] for b in bodies for h in b['holes']}
print(len(bodies),'Brep specifications;',len(pending),'held candidates;',len(strings),'source texts')

