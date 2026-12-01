"""Produce P0 receipts and a bounded candidate inventory from the native session."""
import argparse, collections, hashlib, json, math
from pathlib import Path
from plan_faces import bounded_faces

run=Path(argparse.ArgumentParser().parse_known_args()[1][0])
base=run.parents[1]
analysis=base.parent/'analysis-20261201'
def read(path):return json.loads(path.read_text('utf-8-sig'))
def save(rel,data):
    path=run/rel
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf-8')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
inputs=read(run/'00_input/source-manifest.json')
native=read(run/'02_evidence/native.json')
other=read(run/'02_evidence/native-original.json')
rows=native['rows']
byref={('/'.join([p['handle'] for p in e['chain']]+[e['handle']])):e for e in rows}
assert len(byref)==len(rows)
grid_ids={'A22C':'391','A230':'359','A238':'1CE7','A234':'1CE6','A254':'88C5','A258':'88C4','A200':'2719','A20C':'271A','1798':'FD5'}
trans={}
for sheet,g in grid_ids.items():
    def cp(x,y):
        return [byref[g+'/'+x]['shape']['points'][0][0],byref[g+'/'+y]['shape']['points'][0][1]]
    ctrl=[]
    x0,y0=cp('364','362')
    for name,x,y,u,v,fit in [('1/A','364','362',0,0,'fit'),('5/A','36A','362',23400,0,'fit'),('1/G','364','366',0,19400,'fit'),('5/G','36A','366',23400,19400,'holdout'),('6/H','36B','367',31200,27200,'holdout')]:
        px,py=cp(x,y)
        ctrl.append(dict(axis=name,role=fit,refs=[g+'/'+x,g+'/'+y],expected=[u,v],wcs=[px,py],error_mm=math.hypot(px-x0-u,py-y0-v)))
    verticals=[e for e in rows if e['top']==g and e['layer'].endswith('$ZW_轴网') and e['kind']=='Line' and abs(e['shape']['points'][0][0]-e['shape']['points'][1][0])<0.001]
    assert any(abs(e['shape']['points'][0][0]-x0-58400)<0.001 for e in verticals)
    trans[sheet]=dict(origin=[x0,y0],matrix=[[1,0,0,-x0],[0,1,0,-y0],[0,0,1,0],[0,0,0,1]],controls=ctrl,
        max_mm=max(p['error_mm'] for p in ctrl),full_extents_mm=[58400,27200],definition='1/A origin; number axis +X; A to H +Y; design zero for Z')
# Detail-local axes have only two spans. Use their four intersections.
def axispos(h,k):return byref['797F/'+h]['shape']['points'][0][k]
sx,dy=axispos('787F',0),axispos('7883',1)
stchecks=[]
for xh,x,axis in [('787F',0,'1'),('78A5',3900,'2')]:
    for yh,y,label in [('7883',10900,'D'),('7884',19400,'G')]:
        xx,yy=axispos(xh,0),axispos(yh,1)
        stchecks.append(dict(refs=['797F/'+xh,'797F/'+yh],axis=axis+'/'+label,wcs=[xx,yy],expected=[x,y],role='holdout' if axis+label=='2G' else 'fit',error_mm=math.hypot(xx-sx-x,yy-dy+10900-y)))
trans['968E/7CBF']=dict(origin=[sx,dy-10900],matrix=[[1,0,0,-sx],[0,1,0,10900-dy],[0,0,1,0],[0,0,0,1]],controls=stchecks,max_mm=max(p['error_mm'] for p in stchecks),application='LT-1 typical plan only; sections and other subviews are not globally registered')
save('01_p0/transforms.json',trans)
sheets=read(analysis/'sheets.json')
for sh in sheets:
    sid=sh['handle']
    sh['role']='registered plan' if sid in grid_ids else 'detail only' if sid in ['A208','A204','968E','9674','A25C'] else 'catalogue only'
    groups=sorted({group for e in rows for group in e['groups'] if group.startswith(sid+'/')})
    sh['native_selection_groups']=groups
save('01_p0/sheet-register.json',sheets)
scope={'approval':'用户于本对话批准 R1 后执行 P0/P1','plan_sha256':sha(base/'P0-P1试点计划_待审查.html'),
       'samples':{'M':'L02 3–5/A–D + L01→L02 supports','Z':'L01 5–6/F–H local interface','F1':'3/A BPB14','F2':'8/A DJ01','O':'L02 1–2/D–G stairwell + main openings','S':'LT-1 1.750 to 3.550 with adjoining landings'},
       'candidate_limits':{'physical':80,'openings':5},'exclusions':['4#','详地下室外部构件','图框图签与图例','其他楼层','设备及配筋实体']}
save('01_p0/scope.json',scope)
level={'units':'mm','absolute_datum_m':406.600,'datum_ref':'9D75','relative_mm':dict(L01=-50,L02=3550,L03=7150,L04=10750,L05=14350,RF=17950),'basement_height_mm':4500,'foundation_default_top_mm':-4550,'local_foundation_mm':[-5100,-5200,-5400,-5900,-6300],
       'L01_405.300':{'relative_mm':-1300,'refs':['F95','9D75','1C51/1C73','1C51/1C76','1C51/1C77'],'extent':'5–6/G–H test cells; annotate individual members subject to associations'},
       'L02_regular_ref':'F9C','L02_beam_offset_ref':'F9D','L02_slab_GRASS':{'z_top_mm':None,'review':'BLOCKED','possible_top_mm':[3500,3550],'verified_legend':{'DOTS':['FA1','F9F'],'纤维材料':['FD4','FD2']}}}
save('01_p0/levels-zones.json',level)
inventory=[];holes=[]
def add(group,kind,ident,refs,**props):
    assert all(k in byref for k in refs),(ident,refs)
    row=dict(id=ident,sample=group,category=kind,evidence_refs=refs,stage='P0',state='PENDING',**props)
    (holes if kind=='opening' else inventory).append(row)
ox,oy=trans['A22C']['origin']
def bounds(pts):
    return [min(x for x,y in pts),min(y for x,y in pts),max(x for x,y in pts),max(y for x,y in pts)]
def localbox(e,xx=ox,yy=oy):
    x,y,X,Y=e['bb'];return [round(x-xx,3),round(y-yy,3),round(X-xx,3),round(Y-yy,3)]
def localpoints(e,xx=ox,yy=oy):return [(round(x-xx,3),round(y-yy,3)) for x,y,_ in e['shape']['points']]
def key(e):return '/'.join([i['handle'] for i in e['chain']]+[e['handle']])
count=0
for top_h in range(0x180,0x189):
    h=f'{top_h:X}';src='13A/'+h
    add('M','wall',f'M-W-{h}',['2717/'+h,src,'1FC/'+f'{top_h+0x62:X}'],points=localpoints(byref[src]),note='COLU_TH 边缘构件钢筋分区另存证据，不按分区重复计混凝土体')
def makefaces(sid,group):
    x,y=trans[sid]['origin']
    return bounded_faces(rows,sid+'/'+group,x,y)
mfaces=[f for f in makefaces('A22C','M') if f['area']>1.5e6 and all(7800<=x<=23400 and 0<=y<=10900 for x,y in f['points'])]
assert len(mfaces)==14
mfaces.sort(key=lambda f:(bounds(f['points'])[1],bounds(f['points'])[0]))
grass=['83F','841','843','845']
thick=['1E2A','1E24','1E26','1E2C']
holeh=['80A','816','818','81A']
zones=[]
for h,th,oh in zip(grass,thick,holeh):
    e=byref['666/'+h]; bb=localbox(e)
    match=min(mfaces,key=lambda f:sum(abs(a-b) for a,b in zip(bb,bounds(f['points']))))
    otherregion=next(i for i in other['rows'] if 'A22C/M' in i['groups'] and i['kind']=='Hatch' and i['shape']['pattern']=='GRASS' and all(abs(a-b)<0.001 for a,b in zip(e['bb'],i['bb'])))
    c=dict(t3=key(e),original=key(otherregion),rebar_sheet='1D0C/'+h,beam_sheet='88EA/'+h,thickness_ref='1E11/'+th,opening='666/'+oh,
           hatch_bound_mm=bb,structural_bound_mm=bounds(match['points']),max_bound_delta_mm=max(abs(a-b) for a,b in zip(bb,bounds(match['points']))),
           hatch=e['shape']['pattern'],slab_top_mm=None,section_thickness_mm=100)
    zones.append(c)
for i,f in enumerate(mfaces,1):
    b=bounds(f['points']);z=next((c for c in zones if c['structural_bound_mm']==b),None)
    ident=f'M-S-{i:02d}'
    if z:z['host_candidate']=ident
    add('M','slab',ident,f['evidence']+([z['t3'],z['thickness_ref']] if z else ['F9C','FA6']),points=f['points'],bounds_mm=b,z_qualified=False if z else None)
for i,c in enumerate(zones,1):
    add('M','opening',f'M-O-{i}',[c['opening'],c['t3'],'FA5'],host_candidate=c['host_candidate'],points=localpoints(byref[c['opening']]),note='实测图形 400×500；详建施说明、宿主高程与切除留待复核')
# Each beam candidate uses a bounded trial span, including only the two
# in-sample spans of multi-span annotations (retaining the parent callout).
def beam(ident,endpoints,refs,label):
    add('M','beam','M-B-'+ident,refs,axis_extent_mm=endpoints,designation_candidate=label)
for i,(xmin,xmax) in enumerate([(7800,15600),(15600,23400)]):
    for suffix,y,ref,label in [('A',0,'A7EF','LLk17(4)'),('C',8500,'A77D','LLk16(1)'),('D',10900,['A7CD','A77D'][i],['LLk25(1)','LLk16(1)'][i]),('I',5525,'A89D','Lg14(4)')]:
        refs=[ref];beam(suffix+str(i+1),[[xmin,y],[xmax,y]],refs,label)
for x,ref in [(7800,'A7A2'),(15600,'A798'),(23400,'A79D'),(11700,'A882'),(19500,'A87E')]:
    beam(str(x),[[x,0],[x,8500]],[ref],'纵向梁段，支承净边与重复标注待核')
for x,ref in [(7800,'A74F'),(15600,'A856'),(23400,'A863')]:
    beam('CD'+str(x),[[x,8500],[x,10900]],[ref],'C–D 之间连梁')
for x,ref in [(9550,'A8AB'),(13850,'A8AD'),(17350,'A8AF'),(21650,'A8B1')]:
    beam('L1-'+str(x),[[x,5525],[x,8500]],[ref,'A741'],'L1(1)')
zfaces=[f for f in makefaces('A230','Z') if 20e6<f['area']<25e6]
assert len(zfaces)==2
for j,f in enumerate(sorted(zfaces,key=lambda f:bounds(f['points'])[1])):
    add('Z','slab','Z-S-'+str(j+1),f['evidence']+[['1E5C/1E90','1E5C/1E8E'][j],'F95'],points=f['points'])
for j,(label,h,lead) in enumerate([('L9','A5CE','A5D1'),('WKL1','A5D2','A5D5'),('WKL2','A5D6','A5D9'),('WKL4','A704','A707')]):
    add('Z','beam','Z-B-'+label,[h,lead],note='跨区的连续梁保留标签，实际生成范围须核对支承端')
for h in ['10F','110']:
    add('Z','support','Z-V-'+h,['D4/'+h],note='低区北侧支承，底部接合待核')
for group,edge,note,top,text in [('F1','16B1','1071','780B','1072'),('F2','16C6','10B1','780F','10B2')]:
    f=byref['169D/'+edge];xx,yy=trans['1798']['origin']
    add(group,'foundation',group,['169D/'+edge,note,top,text],points=localpoints(f,xx,yy),local_top_mm=-5200)
    add(group,'connection',group+'-V',[top,'169D/'+edge],note='所选基础的基顶连接单列；上部端点待核')
add('O','opening','O-LT1',['666/832','7CBF','798C','798D'],note='平面明确楼梯区；用楼梯与相邻平台边界核对洞口及宿主归属')
add('O','slab','O-HOST',['666/6C0','666/6C1','1E11/1E3F'],note='井口相邻板，须与楼层端平台核对共用关系')
add('O','edge_beam','O-EDGE',['666/6C0','666/6C1'],note='楼梯井南边梁')
add('S','stair_group','S-LT1',['7CBF','C71E','C722','7E2E','7E2F','798C','798D','7DA6'],parts=['flight','lower landing','upper landing'],note='1800/14；AT2,h=160mm。两端平台须按剖面复核并与 O-HOST 去重')
def tally(items):return {'input':len(items),'SUCCESS':0,'EXCLUDED':0,'FAILED':0,'PENDING':len(items)}
save('03_spec/candidate-ledger.json',{'version':'P0-candidates-1','evidence_file':'../02_evidence/native.json','counting':'按试点梁跨、独立墙体/板区及楼梯组登记；为首轮候选，不是核定构件总数。ID 保留，跨界和共用关系在 P1 复核。','physical':inventory,'openings':holes,'physical_count':tally(inventory),'opening_count':tally(holes)})
for c in zones:
    o=byref[c['opening']]
    c['opening_bounds_mm']=localbox(o)
save('02_evidence/slab-elevation-check.json',{'zones':zones,'t3_legend':[(h,byref[h]['shape']) for h in ['FA1','F9F','FD4','FD2','F9C','F9D']],'original_legend':[{'ref':key(e),'shape':e['shape']} for e in other['rows'] if 'A22C/legend' in e['groups'] and (e['kind']=='Hatch' or e['shape'].get('raw') in ['H-0.050','H+0.950'])],'source_sha256':{row['source']:row['source_sha256'] for row in inputs}})
save('02_evidence/evidence.json',{'files':{'native.json':{'source_sha256':inputs[0]['source_sha256'] if inputs[0]['copy'].endswith('t3.dwg') else inputs[1]['source_sha256'],'row_count':len(rows),'spatial_exceptions':len(native['errors'])},'native-original.json':{'source_sha256':next(x['source_sha256'] for x in inputs if x['copy'].endswith('original.dwg')),'row_count':len(other['rows']),'spatial_exceptions':len(other['errors'])}},'lookup':'join chain[].handle followed by leaf handle with / ; group IDs select drawing view. Bounding boxes are selection indices. Points in shape are WCS mm.','original_exception_role':'这些是按实例访问时不能取包围盒等空间信息的记录，可能重复，不能解释为物理构件数。','controlled_read':'selected views, plus dedicated grid controls and source notes; no DWG save'})
issues=[
 {'id':'Z-01','severity':'P0_GATE','scope':'L02 M；四处 h=100 主区板及其开口','status':'OPEN','decision':'给出四处板的顶标高（统一或逐项），或明确批准该四处及洞口保留待核、其余区域继续 P1；用户指定工程假设与设计证据分列。','source':'../02_evidence/slab-elevation-check.json'},
 {'id':'XY-01','severity':'local','scope':'M；666/841 填充轮廓两侧与结构净边偏差约 10 mm','status':'OPEN','decision':'分清填充示意边界与实体几何边界。建议几何取梁墙净边，标高分区另保留原轮廓并复核。'},
 {'id':'OPEN-01','scope':'烟道与排气孔','status':'PENDING_MISSING_ARCH','decision':'图形尺寸已记录，FA5 要求部分尺寸定位详建施，保留几何证据及建筑图缺口。'},
 {'id':'BASE-01','scope':'两处基础和基顶接合','status':'PENDING','decision':'-5200 mm、平面边界及 h 注记已定位；校对剖面厚度语义、变阶、相接支承并排除详地下室范围。'},
 {'id':'LT-01','scope':'LT-1','status':'PENDING','decision':'典型平面控制点已验证，梯段平面有 13 个 320 mm 踏面间距。复核剖面两端收头、平台共用和宿主后生成。'},
 {'id':'DOC-01','scope':'结构总说明、建筑剖面、完整地下室关联图、变更版次及阻尼器连接','status':'MISSING','decision':'按影响的对象保留待核，来源限于本轮冻结图。'},
 {'id':'CAD-01','scope':'字体与原版无范围记录','status':'RECORDED','decision':'使用按各文件哈希命名的原生证据与原串，原版的不可定位记录保存在 native-original.json/errors。'}]
save('06_qa/issues.json',issues)
print('candidates',len(inventory),len(holes),'slab faces',len(mfaces),'registration',[(k,round(v['max_mm'],8)) for k,v in trans.items()])

