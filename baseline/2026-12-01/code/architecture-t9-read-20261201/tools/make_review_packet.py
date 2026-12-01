from pathlib import Path
import json,math,re,html,hashlib
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor,Color,white
from reportlab.lib.pagesizes import A3,landscape
R=Path(__file__).resolve().parents[1];O=R/'manual-review';P=O/'output'/'pdf';P.mkdir(parents=True,exist_ok=True)
pdfmetrics.registerFont(TTFont('CN','C:/Windows/Fonts/msyh.ttc',subfontIndex=0));pdfmetrics.registerFont(TTFont('CNB','C:/Windows/Fonts/msyhbd.ttc',subfontIndex=0))
W,H=landscape(A3);c=canvas.Canvas(str(P/'天正信息人工核查样张.pdf'),pagesize=(W,H));c.setTitle('1#楼 T9 天正信息人工核查样张');c.setAuthor('DWG information review')
ink='#17354A';muted='#607B8B';teal='#00857C';amber='#AD6C13';red='#B54436';blue='#326AA3';light='#EDF4F7'
custom={x['handle']:x for x in [json.loads(s)for s in (R/'tangent_properties.jsonl').read_text(encoding='utf-8').splitlines()]};locations=json.loads((O/'object_locations.json').read_text(encoding='utf-8'))['instances'];frames=json.loads((R/'drawing_sheet_catalog.json').read_text(encoding='utf-8'));mt={x['handle']:x['strings'][0]['text'] for x in json.loads((R/'recovered_mtext.json').read_text(encoding='utf-8'))};tables={x['handle']:x for x in json.loads((R/'recovered_table_strings.json').read_text(encoding='utf-8'))};doors={x['label']:x for x in json.loads((R/'door_window_schedule_candidates.json').read_text(encoding='utf-8'))}
def text(x,y,s,size=12,color=ink,bold=False):
 c.setFillColor(HexColor(color));c.setFont('CNB' if bold else 'CN',size);c.drawString(x,H-y-size,str(s))
def line(x1,y1,x2,y2,color='#D3E0E7',width=.7,dash=None):
 c.setStrokeColor(HexColor(color));c.setLineWidth(width);c.setDash(dash or []);c.line(x1,H-y1,x2,H-y2);c.setDash([])
def rect(x,y,w,h,fill=None,stroke='#D3E0E7',dash=None):
 c.setStrokeColor(HexColor(stroke));c.setLineWidth(.7);c.setDash(dash or []);
 if fill:c.setFillColor(HexColor(fill))
 c.rect(x,H-y-h,w,h,fill=bool(fill),stroke=1);c.setDash([])
def wrap(s,width,size):
 out=[]
 for para in str(s).replace('\r\n','\n').replace('\r','\n').split('\n'):
  cur=''
  for ch in para:
   if cur and pdfmetrics.stringWidth(cur+ch,'CN',size)>width:out.append(cur);cur=ch
   else:cur+=ch
  out.append(cur)
 return out
def para(x,y,s,width,size=12,color=ink,leading=None,bold=False):
 lead=leading or size*1.55
 for i,t in enumerate(wrap(s,width,size)):text(x,y+i*lead,t,size,color,bold)
 return y+len(wrap(s,width,size))*lead
def table(x,y,widths,rows,rowh=32,size=12,header=True,highlights=None):
 for ri,row in enumerate(rows):
  rh=max(rowh,max(len(wrap(v,w-20,size)) for v,w in zip(row,widths))*size*1.5+12)
  xx=x
  for j,(val,w) in enumerate(zip(row,widths)):
   fill='#E4EFF4' if ri==0 and header else '#FFF4DD' if highlights and ri in highlights else '#F7FAFB' if ri%2==0 else '#FFFFFF'
   rect(xx,y,w,rh,fill);para(xx+10,y+7,val,w-20,size,bold=ri==0 and header,leading=size*1.5);xx+=w
  y+=rh
 return y
def header(n,title,subtitle):
 rect(0,0,W,8,teal,teal);text(40,24,'1#楼_t9.dwg  /  天正信息人工核查',12,teal,True);text(40,49,f'R{n:02d}  {title}',27,ink,True)
 para(40,91,subtitle,W-80,11,muted)
 line(40,126,W-40,126)
 text(W-190,26,f'2026-12-01  ·  {n}/5',11,muted)
 text(40,H-36,'数据来源：已落盘读取结果；恢复排版/定位示意，不是原图截图。源DWG未修改。',9,muted)
 text(W-180,H-36,f'核查页 R{n:02d}  /  待人工确认',9,muted)
def source_box(x,y,w,s):
 h=len(wrap(s,w-24,10))*15+24;rect(x,y,w,h,'#F1F6F8');para(x+12,y+10,s,w-24,10,muted,15);return y+h
def checks(y,items):
 line(40,y-12,W-40,y-12);text(40,y,'人工核查',12,teal,True)
 for i,s in enumerate(items):
  yy=y+28+i*24;rect(42,yy+3,9,9,stroke=muted);text(60,yy,s,11)
 text(40,y+30+len(items)*24,'结论：  一致 / 有误 / 待确认     修正值或备注：______________________________________________________',11,muted)
def loc(h,code='P02'):
 return next(x for x in locations if x['source_handle']==h and x['sheet'] and x['sheet']['code']==code)
def mapbox(x,y,w,h,code,marks,context=False):
 f=next(f for f in frames if any(t['text']==code for t in f['titles']));b=f['bbox'];scale=min((w-40)/(b[3]-b[0]),(h-45)/(b[4]-b[1]));dw=(b[3]-b[0])*scale;dh=(b[4]-b[1])*scale;ox=x+(w-dw)/2;oy=y+24+(h-30-dh)/2
 rect(x,y,w,h,'#FAFCFD');text(x+12,y+6,code+' 图框定位图（仅显示对象包围框）',10,muted)
 def xy(xx,yy):return ox+(xx-b[0])*scale,oy+dh-(yy-b[1])*scale
 rect(ox,oy,dw,dh,stroke='#7893A4')
 if context:
  for q in locations:
   if q['sheet'] and q['sheet']['code']==code and q['type']in ['TDbWall','TDbRectStair']:
    z=q['world_bbox'];xx,yy=xy(z[0],z[4]);rect(xx,yy,max(.2,(z[3]-z[0])*scale),max(.2,(z[4]-z[1])*scale),stroke='#CBD7DE')
 for handle,label,col,dx,dy in marks:
  q=loc(handle,code);bb=q['world_bbox'];xx,yy=xy(bb[0],bb[4]);bw=max(3,(bb[3]-bb[0])*scale);bh=max(3,(bb[4]-bb[1])*scale);rect(xx,yy,bw,bh,stroke=col,dash=[2,1]);cx=xx+bw/2;cy=yy+bh/2;tx=cx+dx;ty=cy+dy;line(cx,cy,tx,ty,col,1);text(tx+2,ty-12,label,10,col,True)
 return xy
def fmt(v):return f'{v:g}' if isinstance(v,(float,int)) else str(v)
manifest=[]

# R01 - level table.
header(1,'层高表与标高基准','核查重点：层号、层高、建筑完成面与结构面；屋面栏中的“(结)”必须保留。')
text(40,146,'读取结果重排',16,teal,True)
rows=tables['11AC']['row_major_candidate'];table(40,179,[100,135,190],rows,rowh=42,size=15,highlights={1})
source_box(40,545,425,'来源：天正表格 11AC；所属块 A$Cb754239b。\nP02 路径：11B2 → 11AC；P01至P05重复引用。\n读取：DWG字符串流；按连续8×3顺序重组，单元格布局待核。')
mapbox(510,146,640,330,'P02',[('11AC','层高表 11AC',teal,20,-35),('743C','说明 743C',blue,-125,-45)],context=True)
text(525,490,'说明第18条（恢复原文）',15,teal,True)
para(525,523,'18、本图尺寸单位为毫米标高为米；建筑标高为完成面标高，除标注外，结构标高比建筑标高低50mm；单体绝对标高详总图。',600,15)
para(525,616,'不要将表内17.950(结)改写为18.000，也不要把所有局部标高统一减50mm。',600,11,amber)
checks(700,['表头、层号及各数值是否与原表一致？','屋面“17.950(结)”及第18条文字是否完整、正确？']);c.showPage()
manifest.append({'id':'R01','title':'层高表与标高基准','handles':['11AC','743C'],'location':loc('11AC'),'method':'恢复排版，未视觉逐格确认'})

# R02 - door schedule.
header(2,'门窗表片段','核查重点：编号、洞口尺寸及数量是否来自同一行；“未取得”不是0，也不是设计缺项结论。')
chosen=['M0822','M1022','M1122','M1224','M1528','M1928','TLM1022','FM甲1528','FM乙1005','FM乙1019','FM乙1222','ZM1424','C2728','MQ-1']
rr=[['设计编号','洞口尺寸原文 (mm)','数量原文','核查状态']]
for k in chosen:
 d=doors[k];rr.append([k,d['size_text'],d['quantity_text'] or '未取得','字符串顺序候选'])
table(40,150,[145,230,100,160],rr,rowh=32,size=12,highlights={6})
source_box(710,150,440,'来源：U05 门窗大样图；天正表格 E6B3。\n已读取表格属性：58行、5列；字符串流213条。\n本页仅摘选14条；表格类型、备注、合并单元格不强行配对。')
mapbox(710,280,440,290,'U05',[('E6B3','门窗表 E6B3',teal,25,-15),('C982','门窗附注 C982',blue,80,0)])
para(722,588,'M1928：读取到1900X2800，但相邻字符串未可靠给出数量。保留为“未取得”，请人工看原表。',415,12,amber)
checks(700,['抽查编号、尺寸、数量是否对应正确，尤其TLM1022、C2728的大数量。','确认M1928的数量，以及是否有应继承的合并备注。']);c.showPage()
manifest.append({'id':'R02','title':'门窗表片段','handles':['E6B3'],'location':loc('E6B3','U05'),'rows':[doors[k]for k in chosen],'method':'字符串顺序候选，不含可靠合并单元格关系'})

# R03 - verbatim selected notes.
header(3,'建筑说明原文摘录','以下按恢复的字串原样排版：保留标点、^180等特殊编码；没有自动改为直径符号或规范化措辞。')
raw=mt['743C'];parts=re.split(r'(?m)(?=^\d+、)',raw);notes={int(re.match(r'(\d+)、',s).group(1)):s.rstrip() for s in parts if re.match(r'(\d+)、',s)}
selected=[1,2,6,7,15,18,20];yy=155
for n in selected:
 value=notes[n];height=len(wrap(value,715,14))*21+22;rect(40,yy,755,height,'#FFF5DF' if n in [18,20] else '#F4F8FA');yy=para(55,yy+10,value,725,14,leading=21)+12
source_box(840,150,310,'来源句柄：743C（TDbMText）\n所属块：A$Ce0caf978\nP02父块：7473\n实例路径：7473 → 743C\n读取：DWG字符串流解码\n原文共21条；本页摘选7条。')
mapbox(840,353,310,220,'P02',[('743C','说明区',blue,-65,-35)],context=True)
para(850,590,'第20条中的“^180”先保持原码。请检查原图显示符号及孔径，不将它直接解释成180mm。',290,12,amber)
checks(715,['第18条是否与图面一致？第20条“^180”在原图显示为什么符号和数值？']);c.showPage()
manifest.append({'id':'R03','title':'建筑说明原文摘录','handles':['743C'],'notes':{str(i):notes[i]for i in selected},'location':loc('743C'),'method':'DWG字符串流正文'})

# R04 - matched object attributes and location.
header(4,'一层平面：墙与门窗对象','核查重点：同一位置的对象编号与参数；属性中的材料、高度、用途先照录，不视为已批准建模参数。')
mapbox(40,150,700,450,'P02',[('24A0','W1 墙24A0',teal,-85,-45),('24A1','D1 门24A1',blue,25,30),('241D','D2 门241D',red,-75,30)],context=True)
para(52,613,'灰框为已读取天正对象的包围框，用来定位；没有恢复完整墙线、门扇及洞口切除几何。',675,11,muted)
p=custom['24A0']['properties'];q=custom['24A1']['properties'];r=custom['241D']['properties']
rows=[['对象 / 来源','字段','读取值'],['W1 / 24A0','Style / Usage',p['Style']+' / '+p['Usage']],['','TotalWidth',fmt(p['TotalWidth'])+' mm'],['','LeftWidth / RightWidth',fmt(p['LeftWidth'])+' / '+fmt(p['RightWidth'])+' mm'],['','Height / StruHeight',fmt(p['Height'])+' / '+fmt(p['StruHeight'])+' mm'],['D1 / 24A1','Label',q['Label']],['','Width × Height',fmt(q['Width'])+' × '+fmt(q['Height'])+' mm'],['','DoorSill',fmt(q['DoorSill'])+' mm'],['D2 / 241D','Label',r['Label']],['','GetSubKind',r['GetSubKind']],['','Width × Height',fmt(r['Width'])+' × '+fmt(r['Height'])+' mm']]
table(775,150,[105,135,135],rows,rowh=34,size=10)
para(780,557,'三者父块均为2409，块名含“2层平面图”；实际实例位于P02“一层平面图”。图签、块名和使用范围需一起核对。',360,11,amber)
source_box(775,630,375,'W1定位框中心：X=330263.7，Y=54395.1 mm。\n路径：2409 → 24A0 / 24A1 / 241D。')
checks(715,['W1是否确为加气块内墙？3000mm高度是有效设计值还是绘图属性？D1、D2编号及尺寸是否正确？']);c.showPage()
manifest.append({'id':'R04','title':'一层平面墙与门窗对象','handles':['24A0','24A1','241D'],'objects':[custom[h]for h in ['24A0','24A1','241D']],'locations':[loc(h)for h in ['24A0','24A1','241D']],'method':'天正COM属性，定位框按块变换投影'})

# R05 - stair parameters with no invented stair reconstruction.
header(5,'楼梯对象参数对照','本页不生成楼梯三维模型。先核对软件对象里的步数、踏步宽高、总高度，与原图平剖面是否相符。')
mapbox(40,150,620,390,'P02',[('11F43','S1 11F43',teal,-50,-55),('11F3C','S2 11F3C',blue,35,-45)],context=True)
st1=custom['11F43']['properties'];st2=custom['11F3C']['properties'];fields=[('StairHeight','对象总高度'),('StepTotalNum','总步数'),('StepNum1','第一跑步数'),('StepNum2','第二跑步数'),('StepHeight','踏步高度'),('StepWidth','踏步宽度'),('StairWidth','第一跑宽'),('StairWidth2','第二跑宽'),('SlabThick','板厚字段'),('StairThick','梯厚字段'),('Elevation','对象标高')]
rows=[['字段','S1:11F43','S2:11F3C']]+[[f'{cn} / {f}',fmt(st1[f]),fmt(st2[f])]for f,cn in fields]
table(700,150,[245,95,110],rows,rowh=34,size=11,highlights={1,5,10})
source_box(40,557,620,'来源：P02 一层平面图；父块2409。\nS1路径：2409 → 11F43；中心约(283513.7,43360.1) mm。\nS2路径：2409 → 11F3C；中心约(319623.7,45045.1) mm。\n所有长度字段按毫米展示；没有把0值改成默认厚度。')
para(710,590,'程序一致性算式：\nS1：28 × 107.14 = 2999.92\nS2：28 × 128.57 = 3599.96\n算术一致不代表与实际梯段设计一致。',430,12,amber)
checks(715,['确认S1/S2分别对应哪个楼梯、哪段标高；核对28步、总高度及StairThick=0的实际含义。']);c.showPage();c.save()
manifest.append({'id':'R05','title':'楼梯对象参数对照','handles':['11F43','11F3C'],'objects':[custom[h]for h in ['11F43','11F3C']],'locations':[loc(h)for h in ['11F43','11F3C']],'method':'天正COM原值，算术一致性另算'})
(O/'review_manifest.json').write_text(json.dumps({'source':'E:/00DWG/1#楼_t9.dwg','source_sha256':hashlib.sha256(Path('E:/00DWG/1#楼_t9.dwg').read_bytes()).hexdigest(),'samples':manifest},ensure_ascii=False,indent=2),encoding='utf-8')
print('PDF generated',P/'天正信息人工核查样张.pdf')
