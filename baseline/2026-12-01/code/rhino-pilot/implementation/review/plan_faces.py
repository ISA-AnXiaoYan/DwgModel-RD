"""Identify bounded faces of the scoped plan linework; preserve parent evidence on each edge."""
from collections import defaultdict
from math import atan2, hypot

def bounded_faces(source, key, ox, oy):
    segments=[]
    for row in source:
        if key not in row['groups'] or row['top'] not in {'13A','666','D4','42D'}:
            continue
        if row['layer'].split('$')[-1] not in {'S-WALL','S-BEAM-CONCRETE'}:
            continue
        shape=row['shape']
        pts=[(round(x-ox,3),round(y-oy,3)) for x,y,_ in shape.get('points',[])]
        if shape.get('closed') and pts: pts.append(pts[0])
        for a,b in zip(pts,pts[1:]):
            if a!=b: segments.append((a,b,row))
    allpts={p for a,b,_ in segments for p in (a,b)}
    adj=defaultdict(set)
    refs=defaultdict(set)
    for a,b,rec in segments:
        dx,dy=b[0]-a[0],b[1]-a[1]
        dist=hypot(dx,dy)
        mids=[(0,a),(1,b)]
        for p in allpts-{a,b}:
            t=((p[0]-a[0])*dx+(p[1]-a[1])*dy)/dist**2
            cross=abs((p[0]-a[0])*dy-(p[1]-a[1])*dx)/dist
            if 0<t<1 and cross<0.002: mids.append((t,p))
        ordered=[p for _,p in sorted(mids)]
        for p,q in zip(ordered,ordered[1:]):
            adj[p].add(q);adj[q].add(p)
            refs[tuple(sorted((p,q)))].add(rec['top']+'/'+rec['handle'])
    turns={a:sorted(bs,key=lambda b:atan2(b[1]-a[1],b[0]-a[0])) for a,bs in adj.items()}
    seen=set();faces=[]
    for a,bs in adj.items():
        for b in bs:
            if (a,b) in seen:continue
            start=(a,b);p,q=start;ring=[];edges=set()
            while (p,q) not in seen:
                seen.add((p,q));ring.append(p);edges.update(refs[tuple(sorted((p,q)))])
                neighbors=turns[q];p,q=q,neighbors[(neighbors.index(p)-1)%len(neighbors)]
            area=sum(x*yy-y*xx for (x,y),(xx,yy) in zip(ring,ring[1:]+ring[:1]))/2
            if (p,q)==start and area>0:faces.append(dict(points=ring,area=area,evidence=sorted(edges)))
    return faces

