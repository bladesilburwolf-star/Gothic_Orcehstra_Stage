"""Procedural meshes. Coordinates are Y-up (the scene root is pitched 90 degrees)."""
from math import sin, cos, pi, hypot
from panda3d.core import Geom, GeomNode, GeomTriangles, GeomVertexData, GeomVertexFormat, GeomVertexWriter, NodePath, Vec3

def mesh(verts, tris):
    data = GeomVertexData('m', GeomVertexFormat.getV3n3(), Geom.UHStatic)
    v, n = GeomVertexWriter(data, 'vertex'), GeomVertexWriter(data, 'normal')
    for p, q in verts: v.addData3(*p); n.addData3(*q)
    prim = GeomTriangles(Geom.UHStatic)
    for t in tris: prim.addVertices(*t)
    g = Geom(data); g.addPrimitive(prim); node = GeomNode('m'); node.addGeom(g)
    np_ = NodePath(node); np_.setTwoSided(True); return np_

def lathe(profile, seg=16):
    verts, tris = [], []
    for (r0, y0), (r1, y1) in zip(profile, profile[1:]):
        d = hypot(r1-r0, y1-y0) or 1; nr, ny = (y1-y0)/d, (r0-r1)/d; base = len(verts)
        for i in range(seg+1):
            c, s = cos(i/seg*2*pi), sin(i/seg*2*pi)
            verts += [((r0*c, y0, r0*s), (nr*c, ny, nr*s)), ((r1*c, y1, r1*s), (nr*c, ny, nr*s))]
        for i in range(seg):
            a = base + i*2; tris += [(a, a+1, a+2), (a+1, a+3, a+2)]
    return mesh(verts, tris)

def cyl(a, b, h, seg=12): return lathe([(0, -h/2), (b, -h/2), (a, h/2), (0, h/2)], seg)
def ball(seg=10): return lathe([(cos(-pi/2+i*pi/8), sin(-pi/2+i*pi/8)) for i in range(9)], seg)

def box(w, h, d):
    verts, tris = [], []
    size = (w/2, h/2, d/2)
    for axis in range(3):
        for sign in (-1, 1):
            base = len(verts); u, v = (axis+1) % 3, (axis+2) % 3
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                p, n = [0, 0, 0], [0, 0, 0]
                p[axis], p[u], p[v], n[axis] = sign*size[axis], a*size[u], b*size[v], sign
                verts.append((p, n))
            tris += [(base, base+1, base+2), (base, base+2, base+3)]
    return mesh(verts, tris)

def tube(pts, r, seg=8):
    pts = [Vec3(*p) for p in pts]; verts, tris = [], []
    for i, p in enumerate(pts):
        t = pts[min(i+1, len(pts)-1)] - pts[max(i-1, 0)]; t.normalize()
        u = t.cross(Vec3(0, 0, 1) if abs(t.z) < .9 else Vec3(1, 0, 0)); u.normalize(); w = t.cross(u)
        for k in range(seg+1):
            n = u*cos(k/seg*2*pi) + w*sin(k/seg*2*pi)
            verts.append((p + n*r, n))
    for i in range(len(pts)-1):
        for k in range(seg):
            a = i*(seg+1)+k; b = a+seg+1; tris += [(a, b, a+1), (a+1, b, b+1)]
    return mesh(verts, tris)
