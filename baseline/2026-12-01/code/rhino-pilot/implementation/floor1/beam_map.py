from data import *
from collections import defaultdict
def merge(intervals,gap):
    ans=[]
    for a,b in sorted(intervals):
        if not ans or a>ans[-1][1]+gap:ans.append([a,b])
        else:ans[-1][1]=max(b,ans[-1][1])
    return ans
def beam_map():
    edge=defaultdict(list);diagonal=[]
    for e in sel('A230/full','S-BEAM-CONCRETE',top='42D'):
        pp=pts(e,'A230')
        for a,b in zip(pp,pp[1:]):
            dx,dy=b[0]-a[0],b[1]-a[1]
            if math.hypot(dx,dy)<50:continue
            if abs(dy)<1:ax=0
            elif abs(dx)<1:ax=1
            else:diagonal.append((key(e),a,b));continue
            lateral=round((a[1-ax]+b[1-ax])/2,0)
            edge[(ax,lateral)].append([min(a[ax],b[ax]),max(a[ax],b[ax]),key(e)])
    labels=[]; elems=sel('A258/full','梁名称编号','DBText')
    leader=sel('A258/full','梁标注引线','Line')
    for e in elems:
        h=int(e['handle'],16);s=txt(e);p=pos(e,'A258')
        # Leader's annotation end must sit on the callout stack / alongside text.
        nextone=min([int(a['handle'],16) for a in elems if int(a['handle'],16)>h]+[h+16])
        near=[a for a in leader if h<int(a['handle'],16)<min(nextone,h+14)]
        if len(near)!=1:
            rot=e['shape']['rotation'];unit=[math.cos(rot),math.sin(rot)]
            def cost(a):
                u,v=pts(a,'A258');diff=[v[i]-p[i] for i in (0,1)]
                return min(math.dist(p,u),math.dist(p,v))+.2*abs(diff[0]*unit[0]+diff[1]*unit[1])
            near=sorted(leader,key=cost)[:1]
            if not near or cost(near[0])>3000:near=[]
        m=re.search(r'(\d+)\s*[xX×]\s*(\d+)',s);tag=s.split(' ')[0]
        bars=[key(idx[f'{i:X}']) for i in range(h+1,h+9) if f'{i:X}' in idx and layer(idx[f'{i:X}'])=='梁集中标注' and i<nextone and (not near or i<int(near[0]['handle'],16))]
        labs=dict(ref=key(e),name=tag,raw=s,section=[int(m[1]),int(m[2])] if m else None,bars=bars,leader=key(near[0]) if near else None)
        if near:
            a,b=pts(near[0],'A258');labs.update(anchor=a,ax=0 if abs(a[1]-b[1])>abs(a[0]-b[0]) else 1)
        labels.append(labs)
    for l in labels:
        templ=[a for a in labels if a['name']==l['name'] and a['section']]
        if len(set(tuple(a['section']) for a in templ))==1 and not l['section']:
            l.update(section=templ[0]['section'],type_ref=templ[0]['ref'],bars=templ[0]['bars'])
    widths={a['section'][0] for a in labels if a['section']}|{200,250,300,400,450,500,600}
    spans=[]
    for (ax,l),v in edge.items():
        for w in sorted(widths):
            upper=edge.get((ax,l+w),[])
            intervals=[]
            for a,b,ka in v:
                for c,d,kb in upper:
                    lo=max(a,c);hi=min(b,d)
                    if hi-lo<65:continue
                    # Internal parallel lines can split a candidate. Keep only adjacent edges.
                    cuts=[(max(lo,i),min(hi,j)) for (other,f),seg in edge.items() if other==ax and l<f<l+w for i,j,_ in seg if min(hi,j)-max(lo,i)>0]
                    left=lo
                    for i,j in merge(cuts,0)+[[hi,hi]]:
                        if i-left>65:intervals.append([left,i,ka,kb])
                        left=max(j,left)
            if not intervals:continue
            wall_gaps=[]
            for e in sel('A230/full','S-WALL','Polyline','D4'):
                wp=pts(e,'A230');bb=bbox(wp);ct=l+w/2
                if bb[1-ax]-.1<=ct<=bb[3-ax]+.1:wall_gaps.append([bb[ax],bb[ax+2]])
            # Join across a transverse beam only with evidence on this same beam edge.
            chains=merge([[i,j] for i,j,*_ in intervals],0.5)
            result=[]
            for a,b in chains:
                if result:
                    end=result[-1][1]
                    has_edge=any(i<=end+.5 and j>=a-.5 for i,j,_ in v+upper)
                    touches_wall=any(min(a,j)-max(end,i)>1 for i,j in wall_gaps)
                    transverse=any(other==1-ax and abs(c-end)<1 for other,c in edge) and any(other==1-ax and abs(c-a)<1 for other,c in edge)
                    if a-end<=650 and not touches_wall and (has_edge or transverse):
                        result[-1][1]=b;continue
                result.append([a,b])
            for a,b in result:
                if b-a<125:continue
                # Some pairs are false strips; keep an explicit classification ledger.
                refs=sorted({k for i,j,*ks in intervals if j>a+.1 and i<b-.1 for k in ks})
                spans.append(dict(ax=ax,side=l,w=w,start=round(a,2),end=round(b,2),refs=refs,labels=[]))
    for lab in labels:
        if not lab.get('leader'):continue
        ax=lab['ax'];q=lab['anchor'];v=q[ax];cross=q[1-ax]
        matches=[]
        for i,b in enumerate(spans):
            if ax!=b['ax']:continue
            lateral=abs(cross-b['side']-b['w']/2);long=max(b['start']-v,v-b['end'],0)
            if lateral<=b['w']/2+1 and long<=320:
                matches.append((long+lateral+.12*abs((lab['section'] or [b['w']])[0]-b['w']),i))
        if matches:
            score,i=min(matches);spans[i]['labels'].append(lab);lab['span_index']=i
    # Continuous multi-span callouts are transmitted only along the same measured
    # edge pair, within their written span count, with a support between adjacent runs.
    for i,b in enumerate(spans):
        if b['labels']:continue
        bef=[]
        for j,k in enumerate(spans):
            if (k['ax'],k['side'],k['w'])!=(b['ax'],b['side'],b['w']):continue
            for lab in k['labels']:
                m=re.search(r'\((\d+)',lab['name'])
                if not m or int(m[1])<2 or not lab.get('section'):continue
                lo,hi=sorted([k['start'],b['start']])
                chain=sorted([v for v in spans if (v['ax'],v['side'],v['w'])==(b['ax'],b['side'],b['w']) and lo<=v['start']<=hi],key=lambda v:v['start'])
                if len(chain)<=int(m[1]) and all(v['start']-u['end']<2200 for u,v in zip(chain,chain[1:])) and not any(v['labels'] and any(z['name']!=lab['name'] for z in v['labels']) for v in chain):
                    bef.append(lab)
        if bef and len({l['name'] for l in bef})==1:b['inherited']=bef[0]
    return spans,labels,diagonal
if __name__=='__main__':
    b,l,d=beam_map();save(run/'work/beam-analysis.json',dict(spans=b,labels=l,diagonal=d))
    print(len(b),len(l),len(d),'direct',sum(bool(z['labels']) for z in b),'inherited',sum('inherited' in z for z in b))
    print('unlocated',[(i['ref'],i['raw']) for i in l if 'span_index' not in i])

