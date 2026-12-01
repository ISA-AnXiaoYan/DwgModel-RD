import json, math, pathlib, collections,re,os,sys
from geo import poly,line,point,ring,faces
run=pathlib.Path(os.environ['FLOOR_RUN']);out=run/'review';old=run.parent/'P0P1-20261201-194156'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2),'utf8')
native=read(run/'02_evidence/native.json');rows=native['rows'];orig={k:v['origin'] for k,v in read(old/'01_p0/transforms.json').items()}
def key(e):return '/'.join([p['handle'] for p in e['chain']]+[e['handle']])
idx={key(e):e for e in rows}
def layer(e):return e['layer'].split('$')[-1]
def sel(sheet,lay=None,kind=None,top=None):
    return [e for e in rows if sheet in e['groups'] and (lay is None or layer(e)==lay) and (not kind or e['kind']==kind) and (top is None or e['top']==top)]
def xy(p,s):return [round(v-o,4) for v,o in zip(p,orig[s])]
def pos(e,s):return xy(e['shape']['position'],s)
def pts(e,s):return [xy(p,s) for p in e['shape'].get('points',[])]
def txt(e):return e['shape'].get('raw','')
def geometry(e,s):
    p=pts(e,s)
    return poly(p) if e['shape'].get('closed') else line(p)
def bbox(p):
    x,y=zip(*p);return [min(x),min(y),max(x),max(y)]
def boxpoly(a,b,c,d):return [[a,b],[c,b],[c,d],[a,d]]
def section_faces():
    lines=[]
    for e in sel('A230/full'):
        if e['top'] not in ['D4','42D'] or layer(e) not in ['S-WALL','S-BEAM-CONCRETE','S-BDER','S-HOLE']:continue
        p=pts(e,'A230')
        if len(p)<2 or (layer(e)=='S-HOLE' and not e['shape'].get('closed')):continue
        p=ring(p) if e['shape'].get('closed') else p
        lines.append(line(p))
    return sorted([v for v in faces(lines) if v.area>300], key=lambda v:(round(v.center[1],1),round(v.center[0],1)))

