"""Planar operations using the locally installed GEOS C API. Coordinates in mm."""
import ctypes as C,json,os,pathlib
from functools import cached_property
path=pathlib.Path(os.environ['LOCALAPPDATA'])/'Programs/SHARE PointClouds Studio/resources/app.asar.unpacked/assistant/SAE'
dllpath=os.add_dll_directory(str(path))
g=C.CDLL(str(path/'geos_c.dll'));P=C.c_void_p;D=C.c_double;I=C.c_int
def bind(name,ret,*args):
    f=getattr(g,name);f.argtypes=args;f.restype=ret;return f
ctx=bind('GEOS_init_r',P)()
def fn(name,ret,*args):
    f=bind('GEOS'+name+'_r',ret,P,*args)
    return lambda *v:f(ctx,*v)
reader=fn('GeoJSONReader_create',P)();writer=fn('GeoJSONWriter_create',P)()
read=fn('GeoJSONReader_readGeometry',P,P,C.c_char_p)
dumps=fn('GeoJSONWriter_writeGeometry',P,P,P,I);free=fn('Free',None,P);destroy=fn('Geom_destroy',None,P)
opunion=fn('UnaryUnionPrec',P,P,D);opdiff=fn('DifferencePrec',P,P,P,D);opint=fn('IntersectionPrec',P,P,P,D)
polyize=fn('Polygonize',P,C.POINTER(P),C.c_uint)
calcarea=fn('Area',I,P,C.POINTER(D));distfn=fn('Distance',I,P,P,C.POINTER(D))
ptfn=fn('PointOnSurface',P,P);mic=fn('MaximumInscribedCircle',P,P,D);bdfn=fn('Boundary',P,P)
covers=fn('Covers',C.c_byte,P,P);buf=fn('Buffer',P,P,D,I);cent=fn('GetCentroid',P,P)
class Geom:
    def __init__(self,p):
        if not p:raise ValueError('GEOS returned null')
        self.p=p
    def __del__(self):
        if getattr(self,'p',None):destroy(self.p)
    @cached_property
    def data(self):
        ptr=dumps(writer,self.p,0)
        try:return json.loads(C.string_at(ptr))
        finally:free(ptr)
    @cached_property
    def area(self):
        out=D();calcarea(self.p,C.byref(out));return out.value
    @cached_property
    def center(self):return Geom(cent(self.p)).data['coordinates']
    @cached_property
    def inside(self):return Geom(ptfn(self.p)).data['coordinates']
    def dist(self,other):
        v=D();distfn(self.p,other.p,C.byref(v));return v.value
    def intersect(self,q):return Geom(opint(self.p,q.p,.01))
    def minus(self,q):return Geom(opdiff(self.p,q.p,.01))
    def covered(self,q):return bool(covers(self.p,q.p))
    def buffer(self,t):return Geom(buf(self.p,t,2))
    @cached_property
    def bd(self):return Geom(bdfn(self.p))
    @cached_property
    def radius(self):
        import math
        return math.dist(*Geom(mic(self.p,5)).data['coordinates'])
def geo(data):return Geom(read(reader,json.dumps(data).encode()))
def ring(pts):return list(pts)+([] if pts[0]==pts[-1] else [pts[0]])
def poly(pts):return geo(dict(type='Polygon',coordinates=[ring(pts)]))
def line(pts):return geo(dict(type='LineString',coordinates=pts))
def point(xy):return geo(dict(type='Point',coordinates=xy))
def union(geoms,precision=.01):
    q=geo(dict(type='GeometryCollection',geometries=[v.data for v in geoms]));return Geom(opunion(q.p,precision))
def faces(lines):
    net=union(lines,.1);p=(P*1)(net.p);return [geo(d) for d in Geom(polyize(p,1)).data['geometries']]

