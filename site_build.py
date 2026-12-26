"""敷地と周辺: 地形・石垣・水門・船着場・ボート・北門・柵・蔵・石畳・水面・村"""
from common import *
import ctrl, terrain as TE
from terrain import GX, GYF, WALL_W, WALL_E, BAST, COURT, STAIR, PASS
import site_mats
from walls import polys, loops, clean, ring
from openings import leaf
from shapely.geometry import Polygon, LineString, box as sbox
from shapely.ops import unary_union
import shapely
SC, GC, FC = '30_敷地', '40_地形と水', '60_遠景'
Z = lambda x, y: float(TE.ground(x, y))

# ------------------------------------------------ 折れ線/曲線
def catmull(P, n=8):
    P = [np.array(p, float) for p in P]; Q = [2*P[0]-P[1]]+P+[2*P[-1]-P[-2]]; out = []
    for i in range(1, len(Q)-2):
        a, b, c, d = Q[i-1:i+3]
        for k in range(n): t = k/n; out.append(0.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.array(out+[P[-1]])
class Line:
    """弧長 d → 位置と右側法線"""
    def __init__(s, pts, smooth=True): s.p = catmull(pts) if smooth else np.array(pts, float); s.d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(s.p, axis=0), axis=1))]); s.L = s.d[-1]
    def xy(s, d):
        if d < 0: a, b = s.p[0], s.p[1]; return a+(a-b)/np.linalg.norm(a-b)*(-d)
        if d > s.L: a, b = s.p[-1], s.p[-2]; return a+(a-b)/np.linalg.norm(a-b)*(d-s.L)
        return np.array([np.interp(d, s.d, s.p[:, 0]), np.interp(d, s.d, s.p[:, 1])])
    def n(s, d, e=0.12): a, b = s.xy(max(0, min(d, s.L)-e)), s.xy(min(s.L, max(d, 0)+e)); t = (b-a)/np.linalg.norm(b-a); return np.array([t[1], -t[0]])
    def fr(s, d, z=0.0): p, n = s.xy(d), s.n(d); return Fr((p[0], p[1], z), (-n[1], n[0], 0), (0, 0, 1), (n[0], n[1], 0))

def rubble(m, ln, zt, zb, batter=0.13, mat='石垣', seed=1, h=(0.24, 0.40), w=(0.30, 0.80), e=(0.045, 0.11), sk=(0, 0), wav=1.0, back=True):
    """石積み. sk: 深さ1mあたり端部を伸ばす量"""
    r = random.Random(seed); rows = [zt]
    while rows[-1] > zb: rows.append(rows[-1]-r.uniform(*h)*(1+0.35*(zt-rows[-1])/max(1, zt-zb)))
    ph = [r.uniform(0, 9) for _ in rows]
    def zz(k, d): return rows[k]+(0 if k == 0 else wav*(0.05*math.sin(d*1.7+ph[k])+0.03*math.sin(d*4.3+ph[k]*2)))
    def P(d, z, off): p, n = ln.xy(d), ln.n(d); b = batter*(zt-z)+off; return Vector((p[0]+n[0]*b, p[1]+n[1]*b, z))
    if back:
        n = max(1, int(ln.L/0.6)); T = zt-zb
        for i in range(n):
            a, b = ln.L*i/n, ln.L*(i+1)/n; m.poly([P(a-(sk[0]*T if i == 0 else 0), zb, -0.01), P(b+(sk[1]*T if i == n-1 else 0), zb, -0.01), P(b, zt, -0.01), P(a, zt, -0.01)], '石垣_目地', 0.5)
    for k in range(len(rows)-1):
        dm = zt-(rows[k]+rows[k+1])/2; d0, d1 = -sk[0]*dm, ln.L+sk[1]*dm; cuts = [d0]; big = 1+0.25*(zt-rows[k])/max(1, zt-zb)
        while True:
            q = cuts[-1]+r.uniform(*w)*big*(0.65 if len(cuts) == 1 and k % 2 else 1)
            if q > d1-0.22: cuts.append(d1); break
            cuts.append(q)
        sl = [0]+[r.uniform(-0.05, 0.05) for _ in cuts[1:-1]]+[0]
        for i in range(len(cuts)-1):
            a0, a1, b0, b1 = cuts[i]+sl[i], cuts[i]-sl[i], cuts[i+1]+sl[i+1], cuts[i+1]-sl[i+1]; g = 0.012; ee = r.uniform(*e)
            ztl, ztr, zbl, zbr = zz(k, cuts[i])-g, zz(k, cuts[i+1])-g, zz(k+1, cuts[i])+g, zz(k+1, cuts[i+1])+g
            q = [(a1+g, zbl), (b1-g, zbr), (b0-g, ztr), (a0+g, ztl)]; cx, cz = sum(x[0] for x in q)/4, sum(x[1] for x in q)/4; wd, hd = b0-a0, ztl-zbl
            def lvl(ins, off): kx, kz = 1-2*ins/max(wd, 0.12), 1-2*ins/max(hd, 0.12); return [P(cx+(x-cx)*kx, cz+(z-cz)*kz, off*(1+0.0)) for x, z in q]
            v = lvl(0, -0.05)+lvl(0.006, ee*0.5)+lvl(0.055, ee)+[P(cx+r.uniform(-0.05, 0.05), cz, ee*1.15)]
            f = [[j, (j+1) % 4, 4+(j+1) % 4, 4+j] for j in range(4)]+[[4+j, 4+(j+1) % 4, 8+(j+1) % 4, 8+j] for j in range(4)]+[[8+j, 8+(j+1) % 4, 12] for j in range(4)]
            m.add(v, f, mat, smooth=True)

def coping(m, ln, z, off=(0.10, -0.66), w=(0.45, 0.95), t=0.15, mat='笠石', seed=2, wob=0.03, d0=0, d1=None):
    r = random.Random(seed); d = d0; d1 = ln.L if d1 is None else d1
    while d < d1-0.05:
        l = min(r.uniform(*w), d1-d); l = d1-d if d1-d-l < 0.3 else l; dz = r.uniform(-wob, wob); fr = ln.fr(d+l/2, z+dz); f2 = Fr(fr.o, fr.a, -fr.c, fr.b); h = l/2-0.008       # b=内側, c=上
        o0, o1 = -off[0]+r.uniform(-0.025, 0.025), -off[1]+r.uniform(-0.05, 0.05); m.quad_block(f2, [(-h, o0+r.uniform(-.015, .015)), (h, o0), (h, o1), (-h, o1+r.uniform(-.02, .02))], -t, 0.0, 0.022, mat); d += l

def ashlar(m, fr, poly, H, mat, seed=3, h=(0.26, 0.36), w=(0.45, 1.0), pr=(0.02, 0.05)):
    """整層積み. poly(局所2D)の外は切り落とす"""
    r = random.Random(seed); x0, y0, x1, y1 = poly.bounds; y = y1; k = 0; from shapely.prepared import prep; pp = prep(poly)
    while y > y0:
        hh = r.uniform(*h); x = x0-r.uniform(0, 0.6)
        while x < x1:
            ww = r.uniform(*w); q = sbox(x+0.006, y-hh+0.006, x+ww-0.006, y-0.006); c = r.uniform(*pr); rd = r.random()
            if pp.contains(q): b = q.bounds; j = lambda: r.uniform(-.008, .008); m.quad_block(fr, [(b[0]+j(), b[1]+j()), (b[2]+j(), b[1]+j()), (b[2]+j(), b[3]+j()), (b[0]+j(), b[3]+j())], -0.05, c, 0.018, mat, rd)
            else:
                for p in polys(poly.intersection(q)):
                    if p.area > 0.004: m.extrude([clean(ring(p))], mat, fr, -0.05, c, rd, back=False)
            x += ww
        y -= hh; k += 1

# ------------------------------------------------ 地形メッシュ
def build_terrain():
    T = TE.tin(); M = TE.masks(); V = np.column_stack([T['p'], T['z']]); me = bpy.data.meshes.new('地形'); F = T['f']
    me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 3, dtype=np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); me.update(calc_edges=True)
    for nm, ks in (('塗分1', ('岩', '泥', '砂', '道')), ('塗分2', ('林床', '庭', '干潟草', '森'))):
        a = me.attributes.new(nm, 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.column_stack([M[k] for k in ks]).astype(np.float32).ravel())
    me.materials.append(mat_get('地形')); o = bpy.data.objects.new('地形', me); coll_get(GC).objects.link(o)
    # 水面: 満潮位より低い三角形だけ使う
    z = T['z']; co = unary_union([COURT, STAIR]).buffer(0.3); lo = (z[F].min(1) < -3.25) & ~shapely.contains_xy(co, V[F][:, :, 0].mean(1), V[F][:, :, 1].mean(1)); f2 = F[lo]; u, inv = np.unique(f2, return_inverse=True); V2 = V[u].copy(); bed = V2[:, 2].copy(); V2[:, 2] = 0
    me = bpy.data.meshes.new('水面'); me.from_pydata(V2.tolist(), [], inv.reshape(-1, 3).tolist()); a = me.attributes.new('底', 'FLOAT', 'POINT'); a.data.foreach_set('value', bed.astype(np.float32)); me.polygons.foreach_set('use_smooth', np.ones(len(f2), bool)); me.materials.append(mat_get('水面')); w = bpy.data.objects.new('水面', me); coll_get(GC).objects.link(w)
    w.location = (0, 0, -3.5); ctrl.drv(w, 'location', '-5+1.5*tide', 2); w['説明'] = '高さは操作パネルの「潮位」で動きます'

# ------------------------------------------------ 石垣・水門・階段・船着場
AR, AT, AB = 0.915, -0.60, -3.20                    # アーチ半径, 天端, 敷居
def arch(cx, r=AR, zt=AT, zb=AB, n=18, sq=0.86):
    """水門の開口 (少し平たいアーチ)"""
    zs = zt-r*sq; return [(cx-r, zb), (cx+r, zb)]+[(cx+r*math.cos(math.pi*i/n), zs+r*sq*math.sin(math.pi*i/n)) for i in range(n+1)]
def build_walls():
    m = MB(601); bt = 0.12; Lw = Line(WALL_W); iA = WALL_E.index((8.6, -13.8)); La, Lb, Lc = Line(WALL_E[:iA+1]), Line(WALL_E[iA:iA+2], False), Line(WALL_E[iA+1:])
    rubble(m, Lw, 0, -5.4, bt, seed=11); rubble(m, La, 0, -5.4, bt, seed=12); rubble(m, Lb, 0, -5.4, bt, seed=13, sk=(0, bt)); rubble(m, Lc, 0, -5.4, bt, seed=14, sk=(bt, 0))
    # 水門の台 (前面は切石, 側面は野石)
    x0, x1 = GX-3.0, GX+3.0; th = math.atan(bt); D = 5.5; fr = Fr((GX, GYF, 0), (1, 0, 0), (0, math.sin(th), math.cos(th)), (0, -math.cos(th), math.sin(th))); k = 1/math.cos(th)
    face = Polygon([(-3-bt*D, -D*k), (3+bt*D, -D*k), (3, 0), (-3, 0)]); ho = Polygon([(x, z*k) for x, z in arch(0)]); hr = Polygon([(x, z*k) for x, z in arch(0, AR+0.27, AT+0.27, AB)]); m.tri_poly(loops(face.difference(ho)), '石垣_目地', 0.5, fr, 0.0); ashlar(m, fr, face.difference(hr), D, '水門石', 21)
    # アーチ石と枠石
    n = 11; sq = 0.86; zs = AT-AR*sq; q = lambda r, a: (r*math.cos(a), (zs+(r*sq if r == AR else (AR*sq+0.27))*math.sin(a))*k)
    for i in range(n): a0, a1 = math.pi*(i+0.03)/n, math.pi*(i+0.97)/n; m.quad_block(fr, [q(AR, a0), q(AR+0.27, a0), q(AR+0.27, a1), q(AR, a1)], -0.05, 0.075+(0.02 if i == n//2 else 0), 0.016, '水門枠石')
    z = AB; i = 0
    while z < zs-0.05:
        h = min(0.33, zs-z); h = zs-z if zs-z-h < 0.12 else h
        for s in (-1, 1): m.quad_block(fr, [(min(s*AR, s*(AR+0.27)), (z+.006)*k), (max(s*AR, s*(AR+0.27)), (z+.006)*k), (max(s*AR, s*(AR+0.27)), (z+h-.006)*k), (min(s*AR, s*(AR+0.27)), (z+h-.006)*k)], -0.05, 0.07, 0.016, '水門枠石')
        z += h
    for s, pts, sd in ((1, [(x1, GYF), (x1, -18.45)], 22), (-1, [(x0, -18.45), (x0, GYF)], 23)): rubble(m, Line(pts, False), 0, -5.4, bt, '水門石', sd, (0.26, 0.36), (0.40, 0.85), (0.03, 0.06), (bt, 0) if s > 0 else (0, bt), 0.4)
    # 開口の内側
    yb = COURT.bounds[1]; A = arch(GX); 
    for i in range(len(A)):
        (xa, za), (xb, zb) = A[i], A[(i+1) % len(A)]
        if abs(za-zb) < 1e-6 and i == 0: continue
        m.poly([(xa, GYF+bt*za-0.07, za), (xa, yb+0.03, za), (xb, yb+0.03, zb), (xb, GYF+bt*zb-0.07, zb)], '水門枠石', 0.2+0.6*((i*37) % 10)/10)
    # 中庭と階段室の壁
    cx0, cy0, cx1, cy1 = COURT.bounds; sx0, _, sx1, sy1 = STAIR.bounds; zf = AB
    for i, (pts, sd) in enumerate((([(cx0, cy0), (cx0, cy1)], 31), ([(cx0, cy1), (sx0, cy1)], 32), ([(sx1, cy1), (cx1, cy1)], 33), ([(cx1, cy1), (cx1, cy0)], 34), ([(sx0, cy1), (sx0, sy1)], 35), ([(sx1, sy1), (sx1, cy1)], 36))): rubble(m, Line(pts, False), 0, zf-0.1, 0, '石垣', sd, (0.24, 0.36), (0.35, 0.75), (0.02, 0.05), (0, 0), 0.5)
    f2 = Fr((GX, cy0, 0), (-1, 0, 0), (0, 0, 1), (0, 1, 0)); bk = sbox(cx0-GX, zf, cx1-GX, 0).difference(Polygon(arch(0))); m.tri_poly(loops(bk), '石垣_目地', 0.5, f2, 0.0); ashlar(m, f2, bk, 3.2, '水門石', 24, pr=(0.015, 0.035))
    m.obj('石垣', f'{SC}/石垣と水門', sharp=48)
    # 笠石
    m = MB(602); lim = Lw.L; coping(m, Lw, 0.10, seed=41); coping(m, La, 0.10, seed=42); coping(m, Lb, 0.10, seed=43, d0=0.12); coping(m, Lc, 0.10, seed=44, d0=0.1)
    for y0_, y1_, sd in ((GYF-0.10, GYF+0.42, 45), (GYF+0.42, GYF+0.86, 46)):          # 台の天端は2列敷き
        x = x0-0.08; r = random.Random(sd)
        while x < x1+0.06: w = min(r.uniform(0.5, 0.95), x1+0.08-x); w = x1+0.08-x if x1+0.08-x-w < 0.25 else w; m.chamfer_box(Fr((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)), x+0.006, x+w-0.006, y0_+0.006, y1_-0.006, -0.10, 0.11+r.uniform(-.015, .015), 0.02, '笠石'); x += w
    for s, x in ((-1, x0), (1, x1)): coping(m, Line([(x, -19.33), (x, -18.35)][::s], False), 0.10, (0.10, -0.55), seed=47+s)
    for pts in ([(cx0, cy0+.05), (cx0, cy1)], [(cx0-.35, cy1), (sx0, cy1)], [(sx1, cy1), (cx1+.35, cy1)], [(cx1, cy1), (cx1, cy0+.05)], [(sx0, cy1+.02), (sx0, sy1)], [(sx1, sy1), (sx1, cy1+.02)]): coping(m, Line(pts, False), 0.09, (0.05, -0.33), seed=int(abs(pts[0][0]*31+pts[0][1]*7)), t=0.13, wob=0.012)
    m.obj('笠石', f'{SC}/石垣と水門', sharp=48)
    # 階段と床
    m = MB(603); n = 16; y0 = sy1-0.24*(n-1)
    for i in range(n): z = zf+3.2*(i+1)/n; y = y0+0.24*i; m.chamfer_box(Fr((GX, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)), -1.02, 1.02, y-0.02, y+0.5, zf-0.05+max(0, z-zf-0.45), z, 0.014, '石段')
    for i in range(5):
        for j in range(8): x = cx0+(cx1-cx0)*i/5; y = -20.62+j*0.36; (abs(x+0.47-GX) < 1.0 or y > cy0) and m.chamfer_box(Fr((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)), x+0.005, x+0.935, y+0.005, y+0.355, zf-0.2, zf-m.rng.random()*0.012, 0.012, '石段')
    m.obj('水門_階段と床', f'{SC}/石垣と水門', sharp=40)

def iron_leaf(m, fr, w, h, arcup, mat, bars=6, spear=True, r=0.013, mid=0.52, scroll=True, mat2=None):
    """錬鉄の門扉. a=0が吊元, 召し合わせ側が高い"""
    top = lambda a: h+arcup*(a/w)**2; m.fbox(fr, 0, 0.035, 0.03, top(0)+0.05, -0.018, 0.018, mat); m.fbox(fr, w-0.035, w-0.004, 0.03, top(w)+0.10, -0.018, 0.018, mat)
    for z in (0.08, h*mid, h*mid+0.11): m.fbox(fr, 0.03, w-0.03, z, z+0.026, -0.012, 0.012, mat)
    N = 10; m.tube([fr.P(w*i/N, top(w*i/N), 0) for i in range(N+1)], 0.016, 6, mat); m.tube([fr.P(w*i/N, top(w*i/N)-0.13, 0) for i in range(N+1)], 0.011, 6, mat)
    for i in range(1, bars+1):
        a = w*i/(bars+1); m.cyl(fr.P(a, 0.09, 0), fr.P(a, top(a)+(0.02 if spear else 0), 0), r*0.75, r*0.75, 6, mat2 or mat)
        if spear: m.cyl(fr.P(a, top(a)+0.02, 0), fr.P(a, top(a)+0.12, 0), 0.020, 0.001, 6, mat); m.ball(fr.P(a, top(a)+0.02, 0), 0.020, mat, 6, 4)
        a2 = a-w/(bars+1)/2; m.cyl(fr.P(a2, 0.09, 0), fr.P(a2, h*mid, 0), r*0.55, r*0.55, 5, mat2 or mat)
    if scroll:
        for s in (-1, 1):
            c = w*0.5+s*w*0.20; zc = h*mid+0.28; m.tube([fr.P(c+s*0.10*math.cos(t)*(1-t/9), zc+0.10*math.sin(t)*(1-t/9), 0) for t in [i*0.55 for i in range(13)]], 0.008, 5, mat)
    m.ball(fr.P(w-0.02, top(w)+0.13, 0), 0.032, mat, 8, 6); m.cyl(fr.P(w-0.02, top(w)+0.15, 0), fr.P(w-0.02, top(w)+0.26, 0), 0.018, 0.001, 6, mat)

def movable(name, coll, build, loc, rot, note, parent=None):
    m = MB(hash_(name)); build(m); o = m.obj(name, coll, sharp=40); o.location = (0, 0, 0); o.delta_location = loc; o.delta_rotation_euler = (0, 0, math.radians(rot)); o['開く向き'] = note; return o
def hash_(s): return sum(ord(c)*(i+3) for i, c in enumerate(s)) % 9973
XZ = Fr((0, 0, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0))

def build_gate_and_dock():
    W = AR-0.012; b = lambda m: iron_leaf(m, XZ, W, 1.22, 0.24, '金物_金', 7, mat2='金物_黒')
    y = GYF+0.12*AB+0.42; movable('水門の扉_左', f'{SC}/石垣と水門', b, (GX-AR+0.004, y, AB+0.02), 0, '回転Z: + で内側(階段側)へ開く'); o = movable('水門の扉_右', f'{SC}/石垣と水門', b, (GX+AR-0.004, y, AB+0.02), 180, '回転Z: - で内側(階段側)へ開く')
    # 船着場 (図1・図5)
    m = MB(610); F = Fr((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)); cb = lambda x0, x1, y0, y1, z0, z1, mt='コンクリート', ch=0.03: m.chamfer_box(F, x0, x1, y0, y1, z0, z1, ch, mt)
    ys = -22.65; cb(-6.45, -1.30, ys, -20.25, -5.6, -3.36); cb(-6.50, -1.26, ys-0.05, -20.3, -3.42, -3.30, '水門枠石'); cb(-5.95, -2.25, -21.75, -20.45, -3.36, -3.17); cb(-6.0, -2.2, -21.80, -20.5, -3.21, -3.12, '水門枠石')
    cb(-1.30, 0.92, ys, -18.0, -5.6, -3.86); cb(-1.30, 0.96, ys-0.05, -18.0, -3.92, -3.80, '水門枠石'); cb(-2.20, -1.35, -21.6, -20.5, -3.36, -3.22, '水門枠石'); cb(-1.30, -0.62, -21.9, -20.5, -3.86, -3.55, '水門枠石')
    r = random.Random(5)
    for i in range(26): x, y = r.uniform(-7.4, 3.4), r.choice([r.uniform(-23.5, -22.8), r.uniform(-23.2, -22.75)]); s = r.uniform(0.10, 0.30); m.ball((x, y, -4.95+s*0.2), s, '石垣', 7, 5, (r.uniform(.9, 1.5), 1, 0.6))
    m.obj('船着場', f'{SC}/船着場', sharp=40)
    m = MB(611)
    for i in range(5): z = -3.98-i*0.24; x = 0.98+i*0.27; m.box(x, x+0.30, -22.1, -21.1, z-0.045, z, '桟橋_木')
    for y in (-22.02, -21.2): m.beam((0.92, y, -3.98), (2.5, y, -5.35), 0.06, 0.20, '桟橋_木')
    m.obj('船着場_木段', f'{SC}/船着場')
    m = MB(612)
    for i, (x, y, h, w) in enumerate([(-6.62, -21.15, 0.72, .15), (-6.60, -22.35, 0.74, .15), (-1.45, -22.86, 0.80, .20), (0.86, -22.88, 0.72, .20), (1.12, -20.75, 0.60, .17)]):
        t = -3.12+h if i != 4 else -3.0; q = rotz(0.1*i-0.15); f = Fr((x, y, 0), q @ Vector((1, 0, 0)), q @ Vector((0, 1, 0)), (0, 0, 1)); m.chamfer_box(f, -w/2, w/2, -w/2, w/2, -5.9, t, 0.025, '杭_木')
    x, y = -1.45, -22.86                                                                                    # もやい綱の輪
    for k in range(4): m.tube([(x+0.135*math.cos(a), y+0.135*math.sin(a), -2.78+k*0.032+0.004*a) for a in [i*math.pi/6 for i in range(13)]], 0.015, 6, '縄')
    for k in range(5): R = 0.10+k*0.035; m.tube([(-0.55+R*math.cos(a), -22.2+R*math.sin(a), -3.785+0.012*(k % 2)) for a in [i*math.pi/8 for i in range(17)]], 0.017, 6, '縄')
    m.obj('係留杭', f'{SC}/船着場', sharp=40)

# ------------------------------------------------ ボート
def hull(t, u, L=1.62, B=0.62):
    """t: -1(船尾)..1(船首)  u: 0(竜骨)..1(舷)  → (x,y>=0,z)"""
    bw = B*(1-max(0, t)**2.7)*(1-0.30*max(0, -t)**2.0); sh = 0.34+0.085*max(0, t)**2+0.030*max(0, -t)**2; k = -0.12+0.16*max(0, t)**4+0.05*max(0, -t)**3
    fl = 0.62+0.38*u; y = bw*(1-(1-u)**2.2)**0.62*fl/1.0; z = k+(sh-k)*u**1.35; x = t*L+0.10*max(0, t)**3*u; return x, y, z
def build_boat():
    m = MB(620); nt, ns = 22, 6; T = [-1+2*i/nt for i in range(nt+1)]; th = 0.016
    for s in (1, -1):
        for k in range(ns):                                       # 鎧張りの外板
            u0, u1 = k/ns, (k+1)/ns+0.02; mt = '舟_縁' if k == ns-1 else '舟_外'; rd = m.rng.random(); V = []
            for t in T:
                x, y, z = hull(t, u0); V.append((x, s*(y+0.014*(k > 0)), z)); x, y, z = hull(t, min(1, u1)); V.append((x, s*y, z)); x, y, z = hull(t, min(1, u1)); V.append((x, s*max(0, y-th), z)); x, y, z = hull(t, u0); V.append((x, s*max(0, y-th), z+0.004))
            fo, fi, fb = [], [], []
            for i in range(nt): a, b = i*4, (i+1)*4; fo.append([a, b, b+1, a+1]); fi.append([a+2, b+2, b+3, a+3]); fb.append([a+3, b+3, b, a])
            if s > 0: fo, fi, fb = [[f[::-1] for f in q] for q in (fo, fi, fb)]
            fo, fi, fb = [[f[::-1] for f in q] for q in (fo, fi, fb)]; m.add(V, fo, mt, rd, smooth=True); m.add(V, fi, '舟_内', rd, smooth=True); m.add(V, fb, mt, rd)
        m.tube([(lambda p: (p[0], s*(p[1]+0.004), p[2]+0.004))(hull(t, 1.0)) for t in T], 0.021, 6, '舟_縁', 0.4)
        for t in (-0.72, -0.45, -0.18, 0.10, 0.36, 0.60): m.tube([(lambda p: (p[0], s*max(0, p[1]-0.026), p[2]+0.008))(hull(t, u)) for u in (0.03, 0.2, 0.4, 0.6, 0.8, 0.97)], 0.012, 4, '舟_内')
        x, y, z = hull(-0.02, 1.0); m.box(x-0.09, x+0.09, s*y-0.03, s*y+0.03, z+0.01, z+0.045, '舟_内'); m.cyl((x, s*y, z+0.04), (x, s*y, z+0.075), 0.012, 0.012, 6, '金物_黒')
        m.tube([(x+0.040*math.cos(a), s*y, z+0.115-0.040*math.sin(a)) for a in [-0.5+i*(math.pi+1)/8 for i in range(9)]], 0.008, 5, '金物_黒')
    # 船尾板・竜骨・水押
    P = [hull(-1, u) for u in [i/10 for i in range(11)]]; f = Fr((P[0][0], 0, 0), (0, -1, 0), (0, 0, 1), (-1, 0, 0)); pr = [(-y, z) for _, y, z in P[::-1]]+[(y, z) for _, y, z in P[1:]]; pr = pr[:10]+[(0, P[-1][2]+0.05)]+[] if False else pr; m.extrude([clean(pr)], '舟_外', f, -0.03, 0.012, 0.5)
    m.tube([(lambda p: (p[0], 0, p[2]-0.012))(hull(t, 0)) for t in T], 0.022, 6, '舟_外', 0.3); m.tube([(lambda p: (p[0]+0.012, 0, p[2]))(hull(1, u)) for u in (0, 0.3, 0.6, 0.9, 1.05)], 0.026, 6, '舟_外', 0.3)
    m.tube([(1.60, 0, 0.40)]+[(1.60+0.05*math.sin(a), 0.05*math.cos(a), 0.40) for a in [i*math.pi/5 for i in range(11)]], 0.007, 5, '金物_黒')
    for t0, t1, u in ((-0.99, -0.68, 0.74), (-0.36, -0.20, 0.74), (0.24, 0.40, 0.76), (0.68, 0.80, 0.86)):       # 腰掛け
        a0, a1 = hull(t0, u), hull(t1, u); z = min(a0[2], a1[2]); m.add([(a0[0], -a0[1]+.015, z), (a1[0], -a1[1]+.015, z), (a1[0], a1[1]-.015, z), (a0[0], a0[1]-.015, z), (a0[0], -a0[1]+.015, z+.026), (a1[0], -a1[1]+.015, z+.026), (a1[0], a1[1]-.015, z+.026), (a0[0], a0[1]-.015, z+.026)], [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], '舟_内')
    for i in range(4): y = -0.21+i*0.14; m.box(-1.25, 0.95, y-0.062, y+0.062, -0.075, -0.058, '舟_内')
    e = empty('ボート_移動', f'{SC}/ボート', (-1.9, -23.95, 0), 0.9, 'ARROWS'); e.rotation_euler = (0, 0, math.radians(183)); e['使い方'] = '位置X・Yと回転Zにキーを打つとボートが進みます (+X=船首). 高さと揺れは自動'
    o = m.obj('ボート', f'{SC}/ボート', sharp=50); o.parent = e; w = '(-5+1.5*tide)'; ctrl.drv(o, 'location', f'{w}+0.03+0.016*wind*sin(frame*0.082)+0.007*wind*sin(frame*0.19)', 2); o.rotation_mode = 'XYZ'; ctrl.drv(o, 'rotation_euler', '0.026*wind*sin(frame*0.071+1)', 0); ctrl.drv(o, 'rotation_euler', '0.014*wind*sin(frame*0.063)', 1)
    def oar(m):                                                   # 原点=支点. +Y へ伸びる
        m.tube([(0, -0.78, 0), (0, -0.62, 0), (0, -0.60, 0), (0, 0.0, 0), (0, 1.05, 0)], [0.016, 0.016, 0.022, 0.024, 0.017], 8, '舟_櫂', 0.3); m.lathe([(0.027, -0.05), (0.030, 0), (0.027, 0.05)], 8, Matrix.Rotation(math.radians(-90), 4, 'X'), '革_茶', 0.4)
        V = []; 
        for y, w_, t in ((1.00, 0.020, 0.016), (1.12, 0.055, 0.012), (1.30, 0.075, 0.008), (1.52, 0.078, 0.006), (1.56, 0.066, 0.004)): V += [(-w_, y, 0), (0, y, t), (w_, y, 0), (0, y, -t)]
        F_ = [[a*4+j, a*4+(j+1) % 4, (a+1)*4+(j+1) % 4, (a+1)*4+j] for a in range(4) for j in range(4)]; m.add(V, [f[::-1] for f in F_], '舟_櫂', 0.5); m.poly(V[-4:], '舟_櫂', 0.5)
    x, y, z = hull(-0.02, 1.0)
    for s, nm in ((1, '左'), (-1, '右')):
        mm = MB(621); oar(mm); q = mm.obj(f'オール_{nm}', f'{SC}/ボート', sharp=50); q.parent = o; q.location = (x, s*y, z+0.105); q.delta_rotation_euler = (0, 0, 0 if s > 0 else math.pi); q.rotation_euler = (0, math.radians(0), math.radians(-86*s)); q['使い方'] = '今は舷に沿わせて収納した姿勢. 回転を(0,0,0)にすると真横に出た漕ぐ姿勢. 回転Z=前後に漕ぐ / 回転X=水から上げ下げ / 回転Y=水かきの返し'

# ------------------------------------------------ 北門・柵・石畳・飛石
FENCE_W = [(-22.6, 33.7), (-20.9, 33.6), (-17.8, 33.4), (-14.5, 33.3), (-11.2, 33.0), (-7.5, 32.85), (-3.9, 32.8), (-0.45, 32.8)]
FENCE_E = [(4.05, 32.7), (7.3, 32.6), (11.1, 32.4), (14.8, 32.0), (18.4, 31.3), (21.8, 30.2), (25.3, 29.2), (28.8, 28.7)]
PATH = [(1.80, 32.9), (1.55, 29.9), (0.65, 26.7), (0.0, 23.4), (-0.18, 20.6), (0.1, 17.5), (0.05, 14.5), (0.05, 12.75)]
STEPS_NW = [(-2.2, 23.9), (-4.8, 23.7), (-7.2, 23.8), (-9.2, 24.2), (-10.6, 24.8), (-12.0, 25.0)]; STEPS_E = [(1.7, 14.2), (3.3, 14.0), (4.6, 13.1), (5.6, 12.1), (6.5, 11.1), (7.1, 9.6)]
STEPS_S = [(-1.12, -9.3), (-1.1, -10.6), (-1.3, -12.0), (-2.0, -12.9), (-3.2, -13.4), (-4.0, -14.1), (-4.2, -14.75)]
def build_yard():
    m = MB(630)
    for P in (FENCE_W, FENCE_E):
        for i, (x, y) in enumerate(P):
            if 0 < i < len(P)-1 or (P is FENCE_W and i == 0) or (P is FENCE_E and i == len(P)-1):
                z = Z(x, y); m.box(x-0.09, x+0.09, y-0.09, y+0.09, z-0.4, z+1.18, '柵_木'); m.box(x-0.12, x+0.12, y-0.12, y+0.12, z+1.18, z+1.23, '柵_木'); m.lathe([(0.10, 0), (0.0, 0.09)], 4, TR(x, y, z+1.23) @ rotz(math.pi/4), '柵_木', None, False)
        for (x0, y0), (x1, y1) in zip(P[:-1], P[1:]):
            z0, z1 = Z(x0, y0), Z(x1, y1)
            for h in (0.42, 0.95): m.beam((x0, y0, z0+h), (x1, y1, z1+h), 0.045, 0.11, '柵_木')
            n = max(2, int(math.hypot(x1-x0, y1-y0)/0.17))
            for k in range(1, n): t = k/n; x, y, z = x0+(x1-x0)*t, y0+(y1-y0)*t, z0+(z1-z0)*t; m.beam((x, y-0.04, z+0.10), (x, y-0.04, z+1.08+0.015*(k % 2)), 0.055, 0.022, '柵_木', up=(0, 1, 0))
    m.obj('柵', f'{SC}/門と柵')
    m = MB(631); F = Fr((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1))
    for x, y in ((-0.12, 32.8), (3.72, 32.7)):
        for i in range(6):
            z = -0.2+i*0.36
            for a, b, c, d in ((-.32, .02, -.32, .32), (.03, .32, -.32, .32)) if i % 2 else ((-.32, .32, -.32, -.01), (-.32, .32, .0, .32)): m.chamfer_box(F, x+a+.004, x+b-.004, y+c+.004, y+d-.004, z+.004, z+.356, 0.014, '門柱石')
        m.chamfer_box(F, x-.40, x+.40, y-.40, y+.40, 1.96, 2.06, 0.02, '笠石'); m.lathe([(0.50, 0), (0.30, 0.14), (0.10, 0.20)], 4, TR(x, y, 2.06) @ rotz(math.pi/4), '笠石', None, False); m.cyl((x, y, 2.24), (x, y, 2.34), 0.05, 0.04, 10, '金物_黒')
    m.obj('門柱', f'{SC}/門と柵', sharp=40)
    import furniture as F_
    for i, (x, y) in enumerate(((-0.12, 32.8), (3.72, 32.7))): o = F_.place(f'門灯_{"西東"[i]}', '外', x, y, 2.33, 0, 'lantern_gate', F_.lantern()); F_.lit(o, '外灯'); ctrl.lamp(f'光_門灯_{"西東"[i]}', '外灯', (x, y, 2.75), 24, (1.0, 0.66, 0.34), size=0.08); move(o, f'{SC}/門と柵')
    W = (3.72-0.12*1-0.0-0.64-0.0)/2+0.045; W = (3.40-0.20)/2-0.012
    b = lambda m: iron_leaf(m, XZ, W, 1.45, 0.30, '鉄_濃緑', 9, r=0.014)
    movable('北門の扉_西', f'{SC}/門と柵', b, (0.205, 32.75, 0.09), 0, '回転Z: - で庭(南)へ開く'); movable('北門の扉_東', f'{SC}/門と柵', b, (3.395, 32.75, 0.09), 180, '回転Z: + で庭(南)へ開く')
    # 石畳
    m = MB(632); L = Line(PATH); r = random.Random(8); d = 0.0; k = 0
    while d < L.L-0.05:
        h = min(r.uniform(0.34, 0.50), L.L-d); w0 = 1.72+0.10*math.sin(d*0.6); a = -w0-r.uniform(0, 0.16)
        while a < w0-0.12:
            w = r.uniform(0.45, 0.95); w = min(w, w0+r.uniform(0, 0.16)-a); w = max(w, 0.22); q = []
            for dd, aa in ((d+.007, a+.007), (d+h-.007, a+.007), (d+h-.007, a+w-.007), (d+.007, a+w-.007)): p, n = L.xy(dd), L.n(dd); q.append((p[0]-n[0]*aa, p[1]-n[1]*aa))
            m.quad_block(F, [(x+r.uniform(-.008, .008), y+r.uniform(-.008, .008)) for x, y in q[::-1]] if Polygon(q).exterior.is_ccw is False else q, -0.12, 0.060+r.uniform(-.010, .012), 0.016, '石畳'); a += w
        d += h; k += 1
    n = 40; V = []
    for i in range(n+1): p, nn = L.xy(L.L*i/n), L.n(L.L*i/n); V += [(p[0]-nn[0]*1.9, p[1]-nn[1]*1.9, 0.034), (p[0]+nn[0]*1.9, p[1]+nn[1]*1.9, 0.034)]
    m.add(V, [[2*i+2, 2*i, 2*i+1, 2*i+3][::-1] for i in range(n)], '村_砂利道', 0.4); m.obj('石畳', f'{SC}/庭', sharp=40)
    m = MB(633)
    for P in (STEPS_NW, STEPS_E, STEPS_S):
        L = Line(P); n = int(L.L/0.60)
        for i in range(n+1):
            d = L.L*i/n; p, nn = L.xy(d), L.n(d); a = math.atan2(-nn[0], nn[1])+r.uniform(-.12, .12)+math.pi/2; w, h = r.uniform(.30, .40), r.uniform(.19, .25); q = [(p[0]+math.cos(a)*u*w*k_-math.sin(a)*v*h*k_, p[1]+math.sin(a)*u*w*k_+math.cos(a)*v*h*k_) for u, v, k_ in ((-1, -1, r.uniform(.86, 1)), (1, -1, r.uniform(.86, 1)), (1, 1, r.uniform(.86, 1)), (-1, 1, r.uniform(.86, 1)))]; m.quad_block(F, q, -0.10, Z(*p)+0.055+r.uniform(0, .02), 0.025, '飛石')
    m.obj('飛石', f'{SC}/庭', sharp=40)
def move(o, coll):
    for c in list(o.users_collection): c.objects.unlink(o)
    coll_get(coll).objects.link(o)

# ------------------------------------------------ 蔵
def kawara(m, p0, p1, up, out, L, slope, th=0.10, pitch=0.29, course=0.30, seed=1):
    """瓦屋根1面. p0→p1=軒の線, up=水平に棟へ向かう単位ベクトル, L=水平長さ"""
    p0, p1, up = Vector(p0), Vector(p1), Vector(up); a = (p1-p0); W = a.length; a.normalize(); nx = max(3, round(W/pitch)); px = W/nx; n = max(3, round(L*math.hypot(1, slope)/course)); r = random.Random(seed); nrm = a.cross((up+Vector((0, 0, slope))).normalized()).normalized(); nrm = nrm if nrm.z > 0 else -nrm; flip = a.cross(up).z < 0
    prof = [(0, 0.052), (0.10, 0.030), (0.22, 0.006), (0.40, -0.004), (0.58, 0.006), (0.70, 0.030), (0.80, 0.052), (0.90, 0.060), (1.0, 0.052)]
    for j in range(n):
        s0, s1 = L*j/n, L*(j+1)/n+0.015
        for i in range(nx):
            V = [p0+a*((i+u)*px)+up*s+Vector((0, 0, slope*s))+nrm*(c+(0.030 if k == 0 else 0.0)) for k, s in enumerate((s0-0.01, s1)) for u, c in prof]; N = len(prof); f = [[q, q+1, N+q+1, N+q] for q in range(N-1)]; f = [x[::-1] for x in f] if flip else f; m.add(V, f, '瓦', r.random(), smooth=True)
            V2 = V[:N]+[v-nrm*0.05 for v in V[:N]]; f = [[q+1, q, N+q, N+q+1] for q in range(N-1)]; f = [x[::-1] for x in f] if flip else f; m.add(V2, f, '瓦', 0.2)
def kura(name, x0, x1, y0, y1, axis, ze, slope, belt, wins, door=None, darkside=None, notch=None):
    m = MB(hash_(name)); rx = 'x' == axis; oh, og = 0.55, 0.42; W = (y1-y0 if rx else x1-x0)/2; zr = ze+slope*W; cx, cy = (x0+x1)/2, (y0+y1)/2
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; sides = {'S': (corners[0], corners[1]), 'E': (corners[1], corners[2]), 'N': (corners[2], corners[3]), 'W': (corners[3], corners[0])}
    for k, (p, q) in sides.items():
        fr, L = wall_frame(p, q); g = (k in 'EW') == rx; op = [w for w in wins if w[0] == k]; poly = Polygon([(0, 0), (L, 0), (L, ze)]+([(L/2, zr)] if g else [])+[(0, ze)]); mt = '蔵_板' if k == darkside else '蔵_漆喰'
        if door and door[0] == k: poly = poly.difference(sbox(door[1]-0.75, 0, door[1]+0.75, 2.25))
        for _, a, z, w, h in op: poly = poly.difference(sbox(a-w/2, z, a+w/2, z+h))
        m.tri_poly(loops(poly), mt, 0.5, fr, 0.0)
        if k == darkside:
            n = int(L/0.24)
            for i in range(n): m.fbox(fr, L*i/n+0.004, L*(i+1)/n-0.004, 0.35, ze-0.25, 0, 0.022+0.006*(i % 2), mt)
        m.fbox(fr, -0.03, L+0.03, 0, 0.35, 0, 0.05, '腰石'); m.fbox(fr, -0.04, L+0.04, belt, belt+0.10, 0, 0.045, '蔵_枠'); m.fbox(fr, -0.02, L+0.02, belt+0.10, belt+0.16, 0, 0.025, '蔵_枠')
        if g:                                                     # 破風の二重線
            for d, w_, c in ((0.0, 0.34, 0.16), (0.34, 0.10, 0.09)):
                for s in (0, 1): f = lambda a: L-a if s else a; pts = [(f(-0.02), ze-d-0.02), (f(L/2), zr-d), (f(L/2), zr-d-w_*1.3), (f(-0.02), ze-d-w_*1.3)]; m.extrude([pts if not s else pts[::-1]], '蔵_枠' if d == 0 else '蔵_板', fr, 0, c, 0.5)
        else: m.fbox(fr, -0.1, L+0.1, ze-0.28, ze+0.05, 0, 0.18, '蔵_枠'); m.fbox(fr, -0.1, L+0.1, ze-0.10, ze+0.08, 0.18, 0.34, '蔵_枠')
        for _, a, z, w, h in op:                                 # 観音扉の小窓と庇
            m.fbox(fr, a-w/2-.12, a+w/2+.12, z-.10, z, 0, .10, '蔵_枠'); [m.fbox(fr, a+s*(w/2+.06)-.06, a+s*(w/2+.06)+.06, z, z+h, 0, .08, '蔵_枠') for s in (-1, 1)]; m.fbox(fr, a-w/2, a+w/2, z, z+h, -.10, -.06, '蔵_窓'); m.fbox(fr, a-.012, a+.012, z, z+h, -.06, -.045, '蔵_板')
            for i in range(4): u = a-w/2+w*(i+.5)/4; m.fbox(fr, u-.014, u+.014, z, z+h, -.05, -.02, '金物_黒')
            zz = z+h+.10; m.sweep([(0, 0), (.42, -.13), (.42, -.18), (0, -.07)], fr.P(a-w/2-.28, zz+.12, 0), fr.P(a+w/2+.28, zz+.12, 0), (0, 0, 1), fr.c, '蔵_枠')
            nt = max(3, round((w+.56)/.2)); [m.cyl(fr.P(a-w/2-.28+(w+.56)*(i+.5)/nt, zz+.145, .0), fr.P(a-w/2-.28+(w+.56)*(i+.5)/nt, zz-.005, .45), .055, .055, 7, '瓦') for i in range(nt)]
    # 屋根
    if rx: kawara(m, (x0-og, y0-oh, ze-slope*oh+.10), (x1+og, y0-oh, ze-slope*oh+.10), (0, 1, 0), None, W+oh, slope, seed=1); kawara(m, (x1+og, y1+oh, ze-slope*oh+.10), (x0-og, y1+oh, ze-slope*oh+.10), (0, -1, 0), None, W+oh, slope, seed=2); R0, R1 = (x0-og-.05, cy, zr+.10), (x1+og+.05, cy, zr+.10); E = [((x, cy, zr+.02), (x, y, ze-slope*oh+.02)) for x in (x0-og, x1+og) for y in (y0-oh, y1+oh)]
    else: kawara(m, (x0-oh, y1+og, ze-slope*oh+.10), (x0-oh, y0-og, ze-slope*oh+.10), (1, 0, 0), None, W+oh, slope, seed=1); kawara(m, (x1+oh, y0-og, ze-slope*oh+.10), (x1+oh, y1+og, ze-slope*oh+.10), (-1, 0, 0), None, W+oh, slope, seed=2); R0, R1 = (cx, y0-og-.05, zr+.10), (cx, y1+og+.05, zr+.10); E = [((cx, y, zr+.02), (x, y, ze-slope*oh+.02)) for y in (y0-og, y1+og) for x in (x0-oh, x1+oh)]
    for a, b in E: m.beam(a, b, 0.12, 0.17, '瓦', ext=0.02); m.cyl(Vector(a)+Vector((0, 0, .11)), Vector(b)+Vector((0, 0, .11)), .085, .085, 8, '瓦')
    for a, b in ((0, 1), (2, 3)):                                 # 屋根の裏板
        p, q, s = E[a][0], E[a][1], E[b][0]; 
    for sgn in (0, 1):
        i0, i1 = (sgn, 2+sgn); q = [E[i0][0], E[i0][1], E[i1][1], E[i1][0]]; q = [(x, y, z-.03) for x, y, z in q]; n = (Vector(q[1])-Vector(q[0])).cross(Vector(q[2])-Vector(q[0])); m.poly(q if n.z < 0 else q[::-1], '蔵_枠', .4)
    d = (Vector(R1)-Vector(R0)); 
    for w_, z0, z1 in ((.40, -.02, .08), (.34, .08, .16), (.28, .16, .24), (.22, .24, .31)): m.beam(Vector(R0)+Vector((0, 0, (z0+z1)/2)), Vector(R1)+Vector((0, 0, (z0+z1)/2)), w_, z1-z0, '瓦')
    m.cyl(Vector(R0)+Vector((0, 0, .34)), Vector(R1)+Vector((0, 0, .34)), .10, .10, 10, '瓦')
    for P, s in ((Vector(R0), -1), (Vector(R1), 1)): dd = d.normalized()*s; m.cyl(P-dd*.02+Vector((0, 0, .18)), P+dd*.10+Vector((0, 0, .18)), .27, .24, 14, '瓦'); m.ball(P+dd*.10+Vector((0, 0, .18)), .11, '瓦', 10, 6); m.cyl(P-dd*.02+Vector((0, 0, .46)), P+dd*.05+Vector((0, 0, .46)), .13, .11, 12, '瓦')
    o = m.obj(name, f'{SC}/蔵', sharp=40)
    if door:
        p, q = sides[door[0]]; fr, L = wall_frame(p, q); a = door[1]; m = MB(7); m.fbox(fr, a-.95, a+.95, 2.25, 2.45, 0, .16, '蔵_枠'); [m.fbox(fr, a+s*.85-.10, a+s*.85+.10, 0, 2.25, 0, .14, '蔵_枠') for s in (-1, 1)]; m.fbox(fr, a-.95, a+.95, -.05, .06, -.5, .35, '腰石'); m.fbox(fr, a-.75, a+.75, 0, 2.25, -.9, -.88, '蔵_窓'); [m.fbox(fr, a+s*.75-.01, a+s*.75+.01, 0, 2.25, -.9, 0, '蔵_板') for s in (-1, 1)]; m.fbox(fr, a-.75, a+.75, 2.24, 2.26, -.9, 0, '蔵_板'); m.obj(f'{name}_戸口', f'{SC}/蔵')
        ang = math.degrees(math.atan2(fr.a.y, fr.a.x))
        for s, nm in ((-1, '左'), (1, '右')):
            def b(m, s=s):
                f = Fr((0, 0, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0)); m.fbox(f, 0, .735, .03, 2.22, 0, .10, '蔵_漆喰'); m.fbox(f, .06, .675, .10, 2.15, .10, .125, '蔵_枠'); m.fbox(f, .12, .615, .16, 2.09, .125, .145, '蔵_漆喰')
                for z in (.45, 1.75): m.fbox(f, 0, .40, z, z+.07, .145, .16, '金物_黒')
                m.tube([f.P(.62+.05*math.cos(t), 1.10+.05*math.sin(t), .16) for t in [i*math.pi/5 for i in range(11)]], .010, 5, '金物_黒')
            if s < 0: movable(f'{name}_扉_{nm}', f'{SC}/蔵', b, fr.P(a-.745, 0, .02), ang, '回転Z: - で手前へ開く')
            else:
                def b2(m, b=b): t = MB(3); b(t); m.merge(t, Matrix.Scale(-1, 4, (1, 0, 0)))
                movable(f'{name}_扉_{nm}', f'{SC}/蔵', b2, fr.P(a+.745, 0, .02), ang, '回転Z: + で手前へ開く')

def build_site():
    build_terrain(); build_walls(); build_gate_and_dock(); build_boat(); build_yard()
    kura('蔵_西', -22.0, -16.3, 0.9, 11.3, 'y', 5.45, 1.02, 2.95, [('S', 2.55, 4.25, 0.62, 0.72), ('S', 1.45, 1.05, 0.62, 0.8), ('S', 4.35, 1.05, 0.62, 0.8), ('N', 2.85, 4.25, 0.62, 0.72), ('W', 2.6, 3.7, 0.62, 0.7), ('W', 7.8, 3.7, 0.62, 0.7)], ('E', 7.4), 'E')
    kura('蔵_北', -20.3, -12.7, 20.6, 27.1, 'x', 4.35, 0.86, 2.55, [('S', 2.0, 3.35, 0.6, 0.62), ('S', 5.6, 3.35, 0.6, 0.62), ('S', 3.8, 0.95, 0.62, 0.8), ('W', 3.25, 3.9, 0.6, 0.66), ('N', 3.8, 3.35, 0.6, 0.62)], ('E', 4.35))
