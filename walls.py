"""外壁と屋根のジェネレータ"""
from common import *
from plan import *
from openings import arch_pts, ARISE
from shapely.geometry import Polygon, MultiPolygon, box as sbox, LineString
from shapely.prepared import prep
from shapely import affinity

def polys(g):
    if g.is_empty: return []
    if g.geom_type == 'Polygon': return [g]
    return [p for p in getattr(g, 'geoms', []) if p.geom_type == 'Polygon']
def ring(p): return [(x, y) for x, y in list(p.exterior.coords)[:-1]] if p.exterior.is_ccw else [(x, y) for x, y in list(p.exterior.coords)[:-1]][::-1]
def loops(p): return [ring(p)] + [list(h.coords)[:-1][::-1] if Polygon(h).exterior.is_ccw else list(h.coords)[:-1] for h in p.interiors]
def clean(pts, eps=1e-4):
    out = []
    for p in pts:
        if not out or abs(p[0]-out[-1][0]) > eps or abs(p[1]-out[-1][1]) > eps: out.append(p)
    if len(out) > 1 and abs(out[0][0]-out[-1][0]) < eps and abs(out[0][1]-out[-1][1]) < eps: out.pop()
    return out

FACE = {(0, -1): 'S', (0, 1): 'N', (1, 0): 'E', (-1, 0): 'W'}
def op_srange(op, face, p0):
    if face == 'S': a, b = op.a0-p0[0], op.a1-p0[0]
    elif face == 'N': a, b = p0[0]-op.a1, p0[0]-op.a0
    elif face == 'E': a, b = op.a0-p0[1], op.a1-p0[1]
    else: a, b = p0[1]-op.a1, p0[1]-op.a0
    return a, b
def op_poly(op, a, inset=0.0):
    if op.typ in ('archW', 'archD'):
        return Polygon([(a+x, op.z0+y) for x, y in arch_pts(op.w, op.h)])
    return sbox(a, op.z0, a+op.w, op.z1)

def grid_fill(m, fr, poly, xs, zs, mat, c=0.0, rnd=None):
    x0, z0, x1, z1 = poly.bounds
    xs = sorted({round(x, 5) for x in xs if x0 < x < x1} | {x0, x1}); zs = sorted({round(z, 5) for z in zs if z0 < z < z1} | {z0, z1})
    for i in range(len(xs)-1):
        for j in range(len(zs)-1):
            for p in polys(poly.intersection(sbox(xs[i], zs[j], xs[i+1], zs[j+1]))):
                if p.area < 1e-5: continue
                if p.interiors or not p.equals(p.convex_hull) and p.area < p.convex_hull.area*0.999: m.tri_poly(loops(p), mat, rnd, fr, c)
                else: m.poly([fr.P(x, y, c) for x, y in clean(ring(p))], mat, rnd)

def clad_siding(m, fr, poly, z0, z1, mat='羽目板_黄', e=0.165, d1=0.032, d0=0.008):
    pp = prep(poly); bx = poly.bounds; n = max(1, round((z1-z0)/e)); e = (z1-z0)/n
    for k in range(n):
        za, zb = z0+k*e, z0+(k+1)*e
        s = bx[0]-m.rng.random()*3
        while s < bx[2]:
            l = m.rng.uniform(2.2, 4.6); a, b = max(s, bx[0]), min(s+l-0.004, bx[2]); s += l
            if b-a < 0.01: continue
            r = m.rng.random(); q = sbox(a, za, b, zb)
            for p in ([q] if pp.contains(q) else polys(poly.intersection(q))):
                pts = clean(ring(p))
                if len(pts) < 3 or p.area < 1e-4: continue
                f = lambda z: d1+(d0-d1)*(z-za)/e
                m.poly([fr.P(x, y, f(y)) for x, y in pts], mat, r)
                for i in range(len(pts)):
                    (x1, y1), (x2, y2) = pts[i], pts[(i+1) % len(pts)]
                    if abs(y1-y2) < 1e-6 and y1 < zb-1e-4 and x2 > x1:
                        m.poly([fr.P(x1, y1, 0), fr.P(x2, y2, 0), fr.P(x2, y2, f(y2)), fr.P(x1, y1, f(y1))], mat, r)

def clad_ashlar(m, fr, poly, z0, z1, mat='切石', h=0.30, lm=(0.42, 0.95), proud=0.030, ch=0.014, gap=0.006, var=0.012, ext=(0, 0)):
    pp = prep(poly); bx = poly.bounds; n = max(1, round((z1-z0)/h)); h = (z1-z0)/n
    X0, X1 = bx[0]-ext[0], bx[2]+ext[1]
    for k in range(n):
        za, zb = z0+k*h, z0+(k+1)*h
        s = X0 - (m.rng.random()*lm[0] if ext[0] == 0 else 0)
        while s < X1-1e-4:
            l = m.rng.uniform(*lm); e_ = s+l
            if X1-e_ < lm[0]*0.55: e_ = X1
            a, b = max(s, X0), min(e_, X1); s = e_
            if b-a < 0.03: continue
            q = sbox(a+gap, za+gap, b-gap, zb-gap); pr = proud+m.rng.uniform(-var, var); r = m.rng.random()
            core = sbox(max(a+gap, bx[0]), za+gap, min(b-gap, bx[2]), zb-gap)
            if pp.contains(core): m.chamfer_box(fr, a+gap, b-gap, za+gap, zb-gap, 0, pr, ch, mat, r)
            else:
                for p in polys(poly.intersection(core)):
                    pts = clean(ring(p))
                    if p.area < 0.004 or len(pts) < 3: continue
                    x0_, y0_, x1_, y1_ = p.bounds
                    if abs(p.area-(x1_-x0_)*(y1_-y0_)) < 1e-6 and min(x1_-x0_, y1_-y0_) > 2.5*ch: m.chamfer_box(fr, x0_, x1_, y0_, y1_, 0, pr, ch, mat, r)
                    else: m.extrude([pts], mat, fr, 0, pr, r, back=False)

BUILT = {}
def ext_wall(m, p0, p1, z0, z1, top=None, base='漆喰_黄土', clad=(), ops=EXT, on_open=None):
    """外壁1面. top=[(s,z),...] は右→左. clad=[(kind, z0, z1, dict)]"""
    fr, L = wall_frame(p0, p1)
    f = next((v for k, v in FACE.items() if fr.c.x*k[0]+fr.c.y*k[1] > 0.999), '-'); co = p0[1] if f in 'NS' else p0[0]
    poly = Polygon([(0, z0), (L, z0)] + (top if top else [(L, z1), (0, z1)]))
    xs, zs, mine = [], [], []
    for op in ops:
        if op.face != f or abs(op.out-co) > 0.02: continue
        a, b = op_srange(op, f, p0)
        if a < -0.02 or b > L+0.02: continue
        q = op_poly(op, a)
        if not q.intersects(poly) or q.intersection(poly).area < 0.02: continue
        poly = poly.difference(q); xs += [a, b]; zs += [op.z0, op.z1]
        if op.typ.startswith('arch'): zs.append(op.z1-ARISE)
        if op.z0 >= z0-0.5 and op.name not in BUILT: BUILT[op.name] = 1; mine.append((op, a))
    if top: xs += [p[0] for p in top]; zs += [p[1] for p in top]
    zs += [c[1] for c in clad]+[c[2] for c in clad]
    if poly.is_empty: return fr, L, mine
    grid_fill(m, fr, poly, xs, zs, base, 0.0, 0.5)
    for kind, a, b, kw in clad:
        sub = poly.intersection(sbox(-1, a, L+1, b))
        for p in polys(sub):
            if kind == 'siding': clad_siding(m, fr, p, a, b, **kw)
            elif kind == 'ashlar': clad_ashlar(m, fr, p, a, b, **{**kw, 'ext': tuple(kw.get('ext', (0, 0))[i] if abs((p.bounds[0], L-p.bounds[2])[i]) < 1e-3 else 0 for i in (0, 1))})
    if on_open:
        for op, a in mine: on_open(fr.sub(a, op.z0, 0), op)
    return fr, L, mine

# ---------------------------------------------------------------- 屋根
class Plane:
    def __init__(s, x0, y0, z0, ux, uy, t):
        s.x0, s.y0, s.z0, s.ux, s.uy, s.t = x0, y0, z0, ux, uy, t; s.cos = 1/math.sqrt(1+t*t)
    def z(s, x, y): return s.z0+s.t*((x-s.x0)*s.ux+(y-s.y0)*s.uy)
    def coef(s): return s.t*s.ux, s.t*s.uy, s.z0-s.t*(s.x0*s.ux+s.y0*s.uy)
def half(A, B, C, S=300.0):
    n = math.hypot(A, B)
    if n < 1e-9: return sbox(-S, -S, S, S) if C <= 1e-9 else Polygon()
    nx, ny = A/n, B/n; d = -C/n; px, py = nx*d, ny*d; tx, ty = -ny, nx
    return Polygon([(px+tx*S, py+ty*S), (px-tx*S, py-ty*S), (px-tx*S-nx*S, py-ty*S-ny*S), (px+tx*S-nx*S, py+ty*S-ny*S)])
def below(P, Q):
    a, b = P.coef(), Q.coef(); return half(a[0]-b[0], a[1]-b[1], a[2]-b[2])
class Roof:
    def __init__(s, name, foot, planes, mat, e=0.24, th=0.24, under='軒裏', cut=None):
        s.name, s.foot, s.planes, s.mat, s.e, s.th, s.under = name, foot, planes, mat, e, th, under; s.cut = cut
    def region(s, i, others):
        P = s.planes[i]; r = s.foot
        for j, Q in enumerate(s.planes):
            if j != i: r = r.intersection(below(P, Q))
        for o in others:
            h = o.foot
            for Q in o.planes: h = h.intersection(below(P, Q))
            r = r.difference(h)
        return r.buffer(0)
    def zmin(s, x, y): return min(P.z(x, y) for P in s.planes)

def shingle_plane(m, P, poly, mat, e, under, th):
    """1枚の屋根面(平面図ポリゴン poly)に板葺きを敷く"""
    ex, ey = P.uy, -P.ux            # 軒方向 (外から見て左→右)
    o = Vector((P.x0, P.y0, P.z0)); ea = Vector((ex, ey, 0)); eb = Vector((P.ux*P.cos, P.uy*P.cos, P.t*P.cos)); ec = ea.cross(eb)
    fr = Fr(o, ea, eb, ec)
    uv = lambda x, y: ((x-P.x0)*ex+(y-P.y0)*ey, ((x-P.x0)*P.ux+(y-P.y0)*P.uy)/P.cos)
    for q in polys(poly):
        if q.area < 0.01: continue
        ql = Polygon([uv(*p) for p in q.exterior.coords], [[uv(*p) for p in h.coords] for h in q.interiors]).buffer(0)
        for qq in polys(ql):
            m.tri_poly(loops(qq), '屋根下地', 0.5, fr, -0.004)
            m.tri_poly(loops(qq), under, 0.5, fr, -th, flip=True)
            pp = prep(qq); u0, v0, u1, v1 = qq.bounds
            k0 = math.floor(v0/e+1e-6); k = k0
            while k*e < v1:
                va, vb = k*e, (k+1)*e; u = u0-m.rng.random()*0.3
                while u < u1:
                    w = m.rng.uniform(0.15, 0.31); a, b = u, u+w-0.006; u += w
                    if b < u0: continue
                    jit = m.rng.uniform(-0.012, 0.012); hh = 0.026+m.rng.uniform(-0.006, 0.010); r = m.rng.random()
                    q4 = sbox(a, va+jit, b, vb+0.012); full = pp.contains(q4)
                    f = lambda v: hh+(0.004-hh)*(v-va)/e
                    for p in ([q4] if full else polys(qq.intersection(q4))):
                        pts = clean(ring(p))
                        if len(pts) < 3 or p.area < 2e-4: continue
                        m.poly([fr.P(x, y, f(y)) for x, y in pts], mat, r)
                        for i in range(len(pts)):
                            (x1, y1), (x2, y2) = pts[i], pts[(i+1) % len(pts)]
                            if x2 > x1+1e-5 and abs(y1-y2) < 1e-5 and y1 < (va+vb)/2:
                                m.poly([fr.P(x1, y1, -0.004), fr.P(x2, y2, -0.004), fr.P(x2, y2, f(y2)), fr.P(x1, y1, f(y1))], mat, r)
                            elif abs(x1-x2) < 1e-5 and abs(y2-y1) > 0.05:
                                m.poly([fr.P(x1, y1, 0), fr.P(x2, y2, 0), fr.P(x2, y2, f(y2)), fr.P(x1, y1, f(y1))], mat, r)
                k += 1
def build_roofs(m, roofs):
    for i, R in enumerate(roofs):
        for k, P in enumerate(R.planes):
            reg = R.region(k, roofs[:i]+roofs[i+1:])
            if R.cut is not None: reg = reg.difference(R.cut)
            shingle_plane(m, P, reg, R.mat, R.e, R.under, R.th)
def gable_ns(name, xr, zr, t, x0, x1, y0, y1, mat, cut=None, **kw):
    """南北に棟が走る切妻"""
    pl = [Plane(xr, 0, zr, 1, 0, t), Plane(xr, 0, zr, -1, 0, t)]
    # 原点を軒側に取り直す(段の通りを軒基準に)
    pl = [Plane(x0, 0, zr-t*(xr-x0), 1, 0, t), Plane(x1, 0, zr-t*(x1-xr), -1, 0, t)]
    return Roof(name, sbox(x0, y0, x1, y1), pl, mat, cut=cut, **kw)
def rake_board(m, fr, xr, zr, t, xl, xh, d, c0, c1, mat, top=0.03, clipz=None):
    """破風板: frame の (a=x, b=z) 平面. xl..xh の範囲"""
    cos = 1/math.sqrt(1+t*t); sin = t*cos
    for sg, xe in ((-1, xl), (1, xh)):
        ze = zr-t*abs(xe-xr)
        A = (xr, zr+top/cos); B = (xe, ze+top/cos); iB = (xe-sg*sin*d, ze+top/cos-cos*d); iA = (xr, zr+top/cos-d/cos)
        pts = [A, iA, iB, B]
        m.extrude([pts if sg > 0 else pts[::-1]], mat, fr, c0, c1)
        pl = [(xr, zr), (xr, zr+top/cos-d/cos), (xe, ze+top/cos-d/cos), (xe, ze+0.01)]      # 裏当て(軒先の口をふさぐ)
        m.extrude([pl if sg > 0 else pl[::-1]], mat, fr, c0-0.04, c0+0.002)
def ridge_cap(m, p0, p1, w=0.30, h=0.20, mat='棟包み'):
    p0, p1 = Vector(p0), Vector(p1); d = (p1-p0).normalized(); s = d.cross(Vector((0, 0, 1))).normalized(); up = s.cross(d)
    prof = [(-w/2, -0.05), (-w/2, h*0.55), (-w*0.32, h*0.8), (-w*0.12, h), (w*0.12, h), (w*0.32, h*0.8), (w/2, h*0.55), (w/2, -0.05)]
    L = (p1-p0).length; n = max(1, round(L/1.8))
    for i in range(n):
        a, b = p0+d*(L*i/n), p0+d*(L*(i+1)/n-0.008); m.sweep(prof, a, b, up, s, mat)
def hip_cap(m, p0, p1, mat, w=0.13):
    """隅棟: 小さな役物を重ねる"""
    p0, p1 = Vector(p0), Vector(p1); d = (p1-p0); L = d.length; d.normalize(); s = d.cross(Vector((0, 0, 1))).normalized(); up = s.cross(d)
    n = max(1, int(L/0.26))
    for i in range(n):
        a = p0+d*(L*i/n)+up*0.055; b = p0+d*(L*(i+1)/n+0.03)+up*0.03; r = m.rng.random()
        for sg in (1, -1):
            e = s*sg*w-up*0.075
            v = [a, a+e, b+e, b]; v2 = [x-up*0.02 for x in (a, a+e)]
            m.add(v+v2, [[0, 1, 2, 3] if sg > 0 else [3, 2, 1, 0], [4, 5, 1, 0] if sg > 0 else [0, 1, 5, 4]], mat, r)
def finial(m, x, y, z, s=1.0, mat='金物_飾り', base=True):
    if base: m.box(x-0.13*s, x+0.13*s, y-0.13*s, y+0.13*s, z-0.12*s, z+0.26*s, mat, 0.4)
    m.lathe([(0.10*s, 0.24*s), (0.10*s, 0.30*s), (0.05*s, 0.36*s), (0.045*s, 0.46*s), (0.095*s, 0.54*s), (0.10*s, 0.60*s), (0.05*s, 0.68*s), (0.075*s, 0.76*s), (0.07*s, 0.84*s), (0.035*s, 1.15*s), (0.004, 1.62*s)], 12, TR(x, y, z), mat)
def chimney(m, x, y, zr0, zr1, ztop, w=0.86, d=0.86, shaft='煙突石', plinth=True):
    """zr0/zr1: 屋根面との交点の最低/最高z"""
    b = lambda ex, za, zb, mt: m.box(x-w/2-ex, x+w/2+ex, y-d/2-ex, y+d/2+ex, za, zb, mt)
    b(0, zr0-0.6, ztop-0.98, shaft)
    if plinth: b(0.07, zr0-0.5, zr1+0.30, '煙突石'); b(0.035, zr1+0.30, zr1+0.36, '煙突石')
    b(0.045, ztop-0.98, ztop-0.86, '煙突石'); b(0.0, ztop-0.86, ztop-0.58, '煙突石')
    b(0.07, ztop-0.58, ztop-0.50, '煙突石'); b(0.16, ztop-0.50, ztop-0.42, '煙突石'); b(0.22, ztop-0.42, ztop-0.27, '煙突石'); b(0.10, ztop-0.27, ztop-0.2, '煙突石')
    b(-0.09, ztop-0.2, ztop, '煙突石'); m.box(x-w/2+0.2, x+w/2-0.2, y-d/2+0.2, y+d/2-0.2, ztop, ztop+0.006, '金物_黒')
