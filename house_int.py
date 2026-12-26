"""屋敷の内装: 間取り図(図1)の部屋・階段・暖炉・扉"""
from walls import *
import openings as O, furniture as F, ctrl
CI = '20_屋敷_内装'

def op_frame(op, co=None):
    co = op.out if co is None else co
    return {'S': Fr((op.a0, co, op.z0), (1, 0, 0), (0, 0, 1), (0, -1, 0)), 'N': Fr((op.a1, co, op.z0), (-1, 0, 0), (0, 0, 1), (0, 1, 0)),
            'E': Fr((co, op.a0, op.z0), (0, 1, 0), (0, 0, 1), (1, 0, 0)), 'W': Fr((co, op.a1, op.z0), (0, -1, 0), (0, 0, 1), (-1, 0, 0))}[op.face]
def back_frame(fr, w, T): return Fr(fr.P(w, 0, -T), -fr.a, fr.b, -fr.c)

DOORT = ('door1', 'door2', 'glass2', 'arch', 'fold4', 'panel', 'entryN', 'entryS', 'archD')
def on_edge(p0, p1, z0, z1):
    """部屋の壁(p0→p1, 室内から見て左→右)に開く建具 [(op, s0, s1)]"""
    fr, L = wall_frame(p0, p1); out = []
    ax = 'x' if abs(fr.a.x) > 0.99 else 'y' if abs(fr.a.y) > 0.99 else None
    if ax is None: return fr, L, out
    co = p0[1] if ax == 'x' else p0[0]; sgn = fr.a.x if ax == 'x' else fr.a.y; b0 = p0[0] if ax == 'x' else p0[1]
    for op in EXT+INT:
        if op.axis != ax: continue
        ext = op in EXT
        if not (abs(op.inn-co) < 0.07 or (not ext and abs(op.out-co) < 0.07)): continue
        # 室内側の向き: 外部建具は外向きの逆
        if ext and {'S': (0, 1), 'N': (0, -1), 'E': (-1, 0), 'W': (1, 0)}[op.face] != (round(fr.c.x), round(fr.c.y)): continue
        s0, s1 = sorted(((op.a0-b0)*sgn, (op.a1-b0)*sgn))
        if s0 < -0.05 or s1 > L+0.05 or op.z1 < z0+0.05 or op.z0 > z1-0.05: continue
        out.append((op, s0, s1))
    return fr, L, out

def trim_window(m, fr, w, h, mat, arch=False, cw=0.10, sill=True):
    """室内側の額縁 (隣り合う額縁が同一平面にならないよう少しずらす)"""
    r = m.rng.random(); trim_window.k += 1; fr = fr.sub(0, 0, 0.004*(trim_window.k % 2))
    if arch:
        a = O.arch_pts(w, h); b = [(x*(w+2*cw)/w-cw, y if y < 1e-6 else y*(h+cw)/h) for x, y in a]
        m.extrude([b, a[::-1]], mat, fr, 0, 0.028, r, back=False)
    else:
        m.fbox(fr, -cw, 0, 0, h, 0, 0.028, mat, r); m.fbox(fr, w, w+cw, 0, h, 0, 0.028, mat, r); m.fbox(fr, -cw-0.01, w+cw+0.01, h, h+0.12, 0, 0.034, mat, r); m.fbox(fr, -cw-0.04, w+cw+0.04, h+0.12, h+0.155, 0, 0.065, mat, r)
    if sill: m.fbox(fr, -cw-0.04, w+cw+0.04, -0.035, 0, -0.03, 0.075, mat, r); m.fbox(fr, -cw, w+cw, -0.12, -0.035, 0, 0.022, mat, r)

trim_window.k = 0
def floor_planks(m, poly, z, along, mat, w=0.125):
    th = math.radians(along); c, s = math.cos(th), math.sin(th); q = affinity.rotate(poly, -along, origin=(0, 0)); pp = prep(q); x0, y0, x1, y1 = q.bounds; y = math.floor(y0/w)*w; R = lambda u, v: (u*c-v*s, u*s+v*c, z)
    m.tri_poly(loops(poly), '煤', 0.5, None, z-0.004)
    while y < y1:
        x = x0-m.rng.random()*1.8
        while x < x1:
            l = m.rng.uniform(1.1, 2.4); b = sbox(x+0.0012, y+0.0012, x+l-0.0012, y+w-0.0012); x += l
            if not pp.intersects(b): continue
            for g in ([b] if pp.contains(b) else polys(q.intersection(b))):
                if g.area < 1e-3 or g.interiors: continue
                p = clean(ring(g)); m.poly([R(u, v) for u, v in p], mat, m.rng.random(), [(u, v) for u, v in p])
        y += w
def floor_tiles(m, poly, z, t, ma, mb=None, diag=False):
    q = affinity.rotate(poly, -45, origin=(0, 0)) if diag else poly; pp = prep(q); x0, y0, x1, y1 = q.bounds; k = math.sqrt(0.5) if diag else 1
    R = (lambda u, v: (k*(u-v), k*(u+v), z)) if diag else (lambda u, v: (u, v, z)); m.tri_poly(loops(poly), '目地', 0.5, None, z-0.004)
    for i in range(math.floor(x0/t), math.ceil(x1/t)):
        for j in range(math.floor(y0/t), math.ceil(y1/t)):
            b = sbox(i*t+0.002, j*t+0.002, (i+1)*t-0.002, (j+1)*t-0.002)
            if not pp.intersects(b): continue
            for g in ([b] if pp.contains(b) else polys(q.intersection(b))):
                if g.area > 1e-3 and not g.interiors: m.poly([R(u, v) for u, v in clean(ring(g))], ma if (mb is None or (i+j) % 2) else mb, m.rng.random())

FL, CE = {1: MB(301), 2: MB(302)}, {1: MB(311), 2: MB(312)}
ROOMS = {}
def room(name, storey, poly, z0, z1, wall, floor, trim='木_濃茶', wains=None, base=0.16, crown=0.10, ceil='天井', opens=(), ceil_cut=None, floor_add=None, curtain=None, ceil_z=None, nofloor=False, upper=None):
    """poly: 室内の輪郭. opens=[(p0,p1,za,zb)] 壁のない区間. wains=(高さ, 材)"""
    pg = Polygon(poly); cw = [(x, y) for x, y in list(pg.exterior.coords)[:-1]]
    if pg.exterior.is_ccw: cw = cw[::-1]            # 時計回り = 室内が右手
    m = MB(400+len(ROOMS)); n = len(cw); ROOMS[name] = dict(poly=pg, z0=z0, z1=z1, curtain=curtain)
    turn = lambda i: (cw[i][0]-cw[i-1][0])*(cw[(i+1) % n][1]-cw[i][1])-(cw[i][1]-cw[i-1][1])*(cw[(i+1) % n][0]-cw[i][0])        # <0 = 入隅
    for i in range(n):
        p0, p1 = cw[i], cw[(i+1) % n]; fr, L, ops = on_edge(p0, p1, z0, z1)
        if L < 0.02: continue
        H = Polygon([(0, z0), (L, z0), (L, z1), (0, z1)]); xs, zs, cuts, lowcuts = [], [], [], []
        for op, a, b in ops:
            if op.typ == 'arch': g = Polygon([(a+x, op.z0+y) for x, y in O.arch_pts(op.w, op.h, 0.42)])
            elif op.typ == 'bay': g = sbox(a, 5.72, b, 8.50)
            else: g = op_poly(op, a)
            H = H.difference(g); xs += [a, b]; zs += [op.z0, op.z1]
            if op.typ in DOORT: cuts.append((a-0.11, b+0.11)); lowcuts.append((a-0.11, b+0.11))
            elif wains and (op.z0 if op.typ != 'bay' else 5.72) < z0+wains[0]-0.02: lowcuts.append((a-0.11, b+0.11))
            f = fr.sub(a, op.z0)
            if op.typ in ('dh', 'dh2', 'cas2', 'cas3', 'cas2T'): trim_window(m, f, op.w, op.h, trim)
            elif op.typ in ('archW', 'archD'): trim_window(m, f, op.w, op.h, trim, True, sill=op.typ == 'archW')
            elif op.typ in ('entryN', 'entryS', 'panel'): trim_window(m, f, op.w, op.h, trim, sill=False)
        for q0, q1, za, zb in opens:
            d = Vector((p1[0]-p0[0], p1[1]-p0[1])).normalized(); s0, s1 = sorted(((q[0]-p0[0])*d.x+(q[1]-p0[1])*d.y for q in (q0, q1))); off = abs((q0[0]-p0[0])*d.y-(q0[1]-p0[1])*d.x)+abs((q1[0]-p0[0])*d.y-(q1[1]-p0[1])*d.x)
            if off > 0.02 or s1 < 0.01 or s0 > L-0.01: continue
            H = H.difference(sbox(s0-1e-4 if s0 < 0.01 else s0, za-(0.01 if za <= z0 else 0), s1+1e-4 if s1 > L-0.01 else s1, zb+(0.01 if zb >= z1 else 0))); xs += [s0, s1]; zs += [za, zb]
            if za <= z0+0.01: cuts.append((s0-0.01, s1+0.01)); lowcuts.append((s0-0.01, s1+0.01))
        if not H.is_empty and not upper: grid_fill(m, fr, H, xs, zs, wall, 0.0, 0.5)
        elif not H.is_empty:                         # upper=(高さ, 上部の材): 長押から上を別の仕上げに
            zu, um = upper; lo, hi = H.intersection(sbox(-1, z0, L+1, zu)), H.intersection(sbox(-1, zu, L+1, z1))
            if not lo.is_empty: grid_fill(m, fr, lo, xs, zs, wall, 0.0, 0.5)
            if not hi.is_empty: grid_fill(m, fr, hi, xs, zs, um, 0.0, 0.5)
            hc = [(a-0.02, b+0.02) for op, a, b in ops if (op.z1 if op.typ != 'bay' else 8.5) > zu]
            for a, b in subtract((0.04 if turn(i) < 0 else 0, L), hc): m.fbox(fr, a, b, zu-0.02, zu+0.16, 0, 0.032, trim, None, 'c-'); m.fbox(fr, a, b, zu+0.16, zu+0.20, 0, 0.062, trim, None, 'c-'); m.fbox(fr, a, b, zu-0.05, zu-0.02, 0, 0.046, trim, None, 'c-')
        # 幅木・腰壁・廻り縁 (入隅は片側だけ通す)
        def runs(t, cu): 
            a0 = t if turn(i) < 0 else (-0.0); b0 = L if turn((i+1) % n) < 0 else L+t
            return subtract((a0, b0), cu)
        if wains:
            wh, wm = wains; ops_c = lowcuts
            for a, b in runs(0.03, ops_c):
                m.fbox(fr, a, b, z0, z0+wh, 0, 0.012, wm, None, 'c-'); m.fbox(fr, a, b, z0, z0+0.17, 0.012, 0.028, wm, None, 'c-'); m.fbox(fr, a, b, z0+wh-0.12, z0+wh-0.03, 0.012, 0.026, wm, None, 'c-'); m.fbox(fr, a, b, z0+wh-0.03, z0+wh+0.012, 0, 0.055, wm)
                k = max(1, round((b-a)/0.42))
                for j in range(k+1): x = a+(b-a)*j/k; m.fbox(fr, max(a, x-0.035), min(b, x+0.035), z0+0.17, z0+wh-0.12, 0.012, 0.024, wm, None, 'c-')
        elif base:
            for a, b in runs(0.022, cuts): m.fbox(fr, a, b, z0, z0+base, 0, 0.022, trim, None, 'c-'); m.fbox(fr, a, b, z0+base, z0+base+0.018, 0, 0.014, trim, None, 'c-')
        if crown:
            full = [(s0, s1) for q0, q1, za, zb in opens if zb >= z1-0.01 for s0, s1 in [sorted(((q[0]-p0[0])*fr.a.x+(q[1]-p0[1])*fr.a.y for q in (q0, q1)))] if abs((q0[0]-p0[0])*fr.a.y-(q0[1]-p0[1])*fr.a.x) < 0.02]
            for a, b in runs(crown, full): m.fbox(fr, a, b, z1-crown*0.45, z1, 0, crown, trim, None, 'c- b+'); m.fbox(fr, a, b, z1-crown*1.1, z1-crown*0.45, 0, crown*0.5, trim, None, 'c-'); m.fbox(fr, a, b, z1-crown*1.45, z1-crown*1.1, 0, crown*0.2, trim, None, 'c-')
        if curtain:
            for op, a, b in ops:
                if op.typ in ('dh', 'dh2', 'cas2', 'cas3', 'cas2T'): curtain_pair(op, fr.sub(a, op.z0), op.w, op.h, curtain, name)
    m.obj('内壁_'+name, f'{CI}/{storey}階/壁')
    if not nofloor:
        k = floor[0]; fp = pg if floor_add is None else unary_union([pg, floor_add])
        if k == 'plank': floor_planks(FL[storey], fp, z0, floor[1], floor[2])
        else: floor_tiles(FL[storey], fp, z0, floor[1], floor[2], floor[3] if len(floor) > 3 else None, len(floor) > 4)
    cp = pg if ceil_cut is None else pg.difference(ceil_cut)
    for g in polys(cp): CE[storey].tri_poly(loops(g), ceil, 0.5, None, z1, flip=True)
    return m
from shapely.ops import unary_union

# ---------------------------------------------------------------- カーテン
def curtain_mesh(m, x0, x1, zt, zb, tie, side, mat, y=0.0, folds=9, amp=0.028, gather=0.30, nz=16, uvm=True, off=0.0):
    """左右に寄せて束ねた布. side=-1 左 / +1 右. (x=横, z=上, y=室内側へ負)"""
    n = folds*4; V, F, U = [], [], []
    for j in range(nz+1):
        v = j/nz; z = zt+(zb-zt)*v; t = (zt-z)/(zt-tie) if tie else 0
        if tie is None: k = 1.0
        elif z >= tie: k = 1-(1-gather)*(max(0, t)**2.2)
        else: k = gather+(0.52-gather)*min(1, (tie-z)/max(0.01, tie-zb))**0.6
        w = (x1-x0)*k
        for i in range(n+1):
            u = i/n; x = (x0+w*u) if side < 0 else (x1-w*u); a = amp*(0.55+0.45*min(1, v*3))*(0.75+0.25*math.sin(i*1.7)); V.append((x, y+off-a*math.sin(2*math.pi*folds*u)-a, z)); U.append((u*(x1-x0)*1.6, z))
    N = n+1
    for j in range(nz):
        for i in range(n): q = [j*N+i, j*N+i+1, (j+1)*N+i+1, (j+1)*N+i]; F.append(q if side > 0 else q[::-1])
    m.add(V, F, mat, 0.5, [[U[k] for k in f] for f in F] if uvm else None, True)
_cur = {}
def curtain_pair(op, fr, w, h, spec, room_):
    """窓ひとつ分のカーテン (メッシュはサイズごとに共有)"""
    mat, style = spec; key = (mat, style, round(w, 2), round(h, 2))
    if key not in _cur:
        m = MB(77); e = 0.14; y = -0.09; zt = h+0.10
        m.cyl((-e-0.08, y-0.02, zt+0.03), (w+e+0.08, y-0.02, zt+0.03), 0.014, 0.014, 8, '金物_真鍮')
        for x in (-e-0.09, w+e+0.09): m.ball((x, y-0.02, zt+0.03), 0.028, '金物_真鍮', 8, 6)
        zb = -0.22 if style != 'long' else -op.z0+(F1 if op.z0 < 4 else F2)+0.02; half = (w+2*e)*0.5
        for sd in (-1, 1):
            a, b = (-e, -e+half*0.98) if sd < 0 else (w+e-half*0.98, w+e)
            curtain_mesh(m, a, b, zt, zb, 0.28*h if style != 'straight' else None, sd, mat, y, folds=5 if w < 1.2 else 8, gather=0.26) if style != 'straight' else curtain_mesh(m, a if sd < 0 else b-half*0.30, a+half*0.30 if sd < 0 else b, zt, zb, None, sd, mat, y, folds=4, nz=4)
        _cur[key] = m.mesh('カーテン_%s_%dx%d' % (mat[5:], w*100, h*100))
    o = bpy.data.objects.new('カーテン_'+op.name, _cur[key]); o.matrix_world = Fr(fr.o, fr.a, -fr.c, fr.b).mat(); coll_get(f'{CI}/カーテン').objects.link(o); return o

# ---------------------------------------------------------------- 暖炉
def fireplace(name, storey, fr, w, d, zc, wall, mantel='木_濃茶', slip='大理石', ow=0.92, oh=0.86, mh=1.28, lit=True):
    """fr: 壁面の床中心 (a=壁沿い, b=上, c=室内側)"""
    m = MB(sum(map(ord, name))); W = w/2; o = ow/2; zc = zc-fr.o.z+0.002      # zc は天井の絶対高さ
    H = Polygon([(-W, 0), (W, 0), (W, zc), (-W, zc)]).difference(sbox(-o, -0.01, o, oh)); m.tri_poly(loops(H), wall, 0.5, fr, d); 
    for sg in (-1, 1): m.poly([fr.P(sg*W, 0, 0), fr.P(sg*W, 0, d), fr.P(sg*W, zc, d), fr.P(sg*W, zc, 0)][::sg], wall, 0.5)
    i = o*0.72; P = fr.P; b = 0.03
    m.poly([P(-i, 0, b), P(i, 0, b), P(i, oh, b), P(-i, oh, b)], '煤', 0.4); m.poly([P(-o, 0, d), P(-i, 0, b), P(-i, oh, b), P(-o, oh, d)], '炉煉瓦', 0.5); m.poly([P(i, 0, b), P(o, 0, d), P(o, oh, d), P(i, oh, b)], '炉煉瓦', 0.5); m.poly([P(-o, oh, d), P(-i, oh, b), P(i, oh, b), P(o, oh, d)], '煤', 0.4); m.poly([P(-o, 0.02, d), P(o, 0.02, d), P(i, 0.02, b), P(-i, 0.02, b)], '炉煉瓦', 0.3)
    s = 0.14; m.fbox(fr, -o-s, -o, 0, oh+s, d, d+0.02, slip); m.fbox(fr, o, o+s, 0, oh+s, d, d+0.02, slip); m.fbox(fr, -o, o, oh, oh+s, d, d+0.02, slip)
    e = min(W+0.02, o+s+0.24)
    for sg in (-1, 1): a0, a1 = sorted((sg*(o+s), sg*e)); m.fbox(fr, a0, a1, 0, mh-0.22, d, d+0.07, mantel); m.fbox(fr, a0-0.015, a1+0.015, 0, 0.16, d, d+0.09, mantel); m.fbox(fr, a0+0.03, a1-0.03, 0.24, mh-0.34, d+0.07, d+0.08, mantel); m.fbox(fr, a0-0.015, a1+0.015, mh-0.30, mh-0.22, d, d+0.10, mantel)
    m.fbox(fr, -e, e, mh-0.22, mh-0.05, d, d+0.06, mantel); m.fbox(fr, -e-0.03, e+0.03, mh-0.05, mh-0.02, d, d+0.13, mantel); m.fbox(fr, -e-0.07, e+0.07, mh-0.02, mh+0.02, 0 if e > W else d-0.01, d+0.19, mantel)
    m.fbox(fr, -o-0.05, o+0.05, 0, 0.035, d, d+0.46, slip)
    for k in range(3): m.beam(fr.P(-0.24+0.05*k, 0.13+0.05*(k == 1), d*0.5+0.05*(k-1)), fr.P(0.24-0.06*(k == 1), 0.14+0.06*(k == 1), d*0.5+0.05*(k-1)-0.02), 0.075, 0.075, '薪', fr.b)
    m.fbox(fr, -0.26, 0.26, 0.02, 0.09, d*0.5-0.10, d*0.5+0.11, '熾火' if lit else '煤')
    for x in (-0.28, 0.28): m.fbox(fr, x-0.012, x+0.012, 0.02, 0.26, d*0.5+0.12, d*0.5+0.145, '金物_黒'); m.ball(fr.P(x, 0.29, d*0.5+0.13), 0.03, '金物_真鍮', 8, 6)
    m.obj('暖炉_'+name, f'{CI}/{storey}階/暖炉')

# ---------------------------------------------------------------- 室内扉
def build_int(m, op, coll):
    fr = op_frame(op); w, h, T = op.w, op.h, abs(op.out-op.inn); tm = '木_濃茶' if op.z0 < 4 else '木_中茶'
    if op.name in ('扉2F_マーニーの部屋',): tm = '木_濃茶'
    if op.typ == 'iwin': tm = '木_白'
    if op.typ == 'glass2': tm = '木_白'
    n = op.name
    if op.typ == 'arch':
        ap = O.arch_pts(w, h, 0.42)
        for i in range(1, len(ap)): (x1, y1), (x2, y2) = ap[i], ap[(i+1) % len(ap)]; m.poly([fr.P(x1, y1, 0), fr.P(x2, y2, 0), fr.P(x2, y2, -T), fr.P(x1, y1, -T)], tm, 0.5)
        for f in (fr, back_frame(fr, w, T)): b = [(x*(w+0.22)/w-0.11, y if y < 1e-6 else y*(h+0.11)/h) for x, y in ap]; m.extrude([b, ap[::-1]], tm, f, 0, 0.03, 0.5, back=False)
    else:
        O.lining(m, fr, w, h, T, tm, 0.03, bottom=(op.typ == 'iwin'))
        for f in (fr, back_frame(fr, w, T)): trim_window(m, f, w, h, tm, sill=op.typ == 'iwin')
    if op.typ != 'iwin': m.fbox(fr, 0, w, -0.03, 0.004, -T, 0, tm)
    c0 = -0.045; iw = w-0.06; hh = h-0.045
    dm = '室内扉' if op.z0 > 4 else '木_中茶'
    if op.typ == 'door1':
        r = op.kw.get('swing', 1) < 0; O.leaf(n, coll, fr.sub(0.03, 0.008, c0), iw, hh, '室内扉_'+dm, O.door_panel(dm), right=r, open_sign=-1)
    elif op.typ in ('door2', 'glass2'):
        b = O.door_panel(dm) if op.typ == 'door2' else O.door_glass('木_白', 0.72, (3, 4))
        for r in (False, True): O.leaf(f'{n}_{"右" if r else "左"}', coll, fr.sub(w/2+0.002 if r else 0.03, 0.008, c0), iw/2-0.003, hh, ('室内両開_'+dm) if op.typ == 'door2' else '硝子戸_白', b, right=r, open_sign=-1)
    elif op.typ == 'iwin': O.sash(m, fr.sub(0.03, 0.03, -T/2), iw, h-0.06, pat=(6, 5), mat='木_白', st=0.05)
    elif op.typ == 'fold4':
        q = iw/4; prev = None
        for i in range(4):
            right = i >= 2; k = i if i < 2 else 3-i          # 外側=0, 内側=1
            if k == 0: O.leaf(f'{n}_{"右" if right else "左"}1', coll, fr.sub(0.03+q*i, 0.008, c0), q-0.003, hh, '折戸', O.door_panel('木_白', kn=False), right=right, open_sign=-1)
        for right in (False, True):
            p = bpy.data.objects[f'{n}_{"右" if right else "左"}1']; o = O.leaf(f'{n}_{"右" if right else "左"}2', coll, Fr((0, 0, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0)), q-0.003, hh, '折戸', O.door_panel('木_白', kn=False), open_sign=-1)
            o.delta_location = (q, 0, 0); o.delta_rotation_euler = (0, 0, 0); o.parent = p; o['開く向き'] = '回転Z(親と逆向き)'

# ---------------------------------------------------------------- 階段
def flight(m, p, d, s, w, n, t, r, z0, mat='木_濃茶', tread='床板_中', close=False, first=0.0):
    """p: 上り口の角, d: 進行方向, s: 幅方向, n 段(蹴上げ数)"""
    d, s = Vector((*d, 0)), Vector((*s, 0)); f = Fr((p[0], p[1], 0), d, (0, 0, 1), s)
    pts = [(0, z0)]
    for i in range(n): pts.append((i*t, z0+(i+1)*r-0.035)); pts.append(((i+1)*t if i < n-1 else (n-1)*t+0.001, z0+(i+1)*r-0.035))
    e = (n-1)*t; pts += [(e, max(z0, z0+n*r-0.42))]; k = r/t; x = e-(z0+n*r-0.42-z0)/k if z0+n*r-0.42 > z0 else e
    if not close: pts += [(max(0.02, x), z0)]
    else: pts += [(e, z0)]
    q = Polygon(pts); q = q if q.is_valid else q.buffer(0)
    for g in polys(q): m.extrude([ring(g)], mat, f, 0, w, 0.5)
    for i in range(n-1): m.fbox(f, i*t-0.028, (i+1)*t, z0+(i+1)*r-0.035, z0+(i+1)*r, -0.012, w+0.012, tread, None)
    m.fbox(f, e-0.028, e+0.02, z0+n*r-0.035, z0+n*r, 0, w, tread)
def newel(m, x, y, z, h=1.12, mat='木_濃茶', s=0.055):
    m.box(x-s, x+s, y-s, y+s, z, z+0.32, mat, 0.5); m.lathe([(s*0.6, 0), (s*0.9, 0.03), (s*0.55, 0.08), (s*0.8, (h-0.60)*0.5), (s*0.55, h-0.66), (s*0.9, h-0.62)], 10, TR(x, y, z+0.32), mat, 0.5); m.box(x-s, x+s, y-s, y+s, z+h-0.30, z+h-0.04, mat, 0.5); m.box(x-s-0.015, x+s+0.015, y-s-0.015, y+s+0.015, z+h-0.04, z+h, mat, 0.6); m.ball((x, y, z+h+0.045), 0.052, mat, 10, 7)
def balustrade(m, a, b, mat='木_濃茶', h=0.90, sp=0.135, low=0.0):
    """a→b: 足元の線 (z は床/段鼻の高さ)"""
    a, b = Vector(a), Vector(b); L = (b-a).length; n = max(1, round(L/sp)); up = Vector((0, 0, 1)); bal = [(0.016, 0), (0.016, 0.10), (0.010, 0.13), (0.021, 0.30), (0.012, 0.52), (0.016, 0.58), (0.011, 0.62), (0.015, h-0.03)]
    for i in range(n): p = a.lerp(b, (i+0.5)/n); m.lathe([(r, z if z > 0 else low) for r, z in bal], 6, TR(*p), mat, 0.5, cap=False)
    d = (b-a).normalized(); s = d.cross(up).normalized(); u = s.cross(d); prof = [(-0.032, -0.012), (-0.036, 0.012), (-0.024, 0.036), (0, 0.044), (0.024, 0.036), (0.036, 0.012), (0.032, -0.012)]
    m.sweep(prof, a+up*h, b+up*h, u, s, mat, 0.6, smooth=False)

def build_stairs():
    r = (F2-F1)/22; m = MB(501); W = '木_濃茶'
    t = 0.285; z1 = F1+10*r; z2 = z1+6*r; t2 = 0.26; t3 = 0.30
    flight(m, (2.08, 0.21), (1, 0), (0, 1), 1.44, 10, t, r, F1, close=True)
    m.box(4.645, 6.13, 0.21, 1.80, z1-0.30, z1-0.001, W, 0.5); m.box(4.645, 6.13, 1.62, 1.80, F1, z1-0.3, W, 0.5, skip='c-'); m.box(4.645, 4.70, 0.21, 1.62, F1, z1-0.3, W, 0.5)
    flight(m, (6.13, 1.80), (0, 1), (-1, 0), 1.23, 6, t2, r, z1)
    m.box(4.40, 6.13, 3.42, 4.58, z2-0.25, z2-0.001, W, 0.5); m.box(4.90, 6.13, 3.10, 3.42, z2-0.25, z2-0.0012, W, 0.5)
    flight(m, (4.40, 4.58), (-1, 0), (0, -1), 1.18, 6, t3, r, z2)
    floor_planks(m, Polygon([(4.665, 0.21), (6.13, 0.21), (6.13, 1.80), (4.665, 1.80)]), z1+0.001, 0, '床板_中'); floor_planks(m, Polygon([(4.40, 3.40), (4.90, 3.40), (4.90, 3.12), (6.13, 3.12), (6.13, 4.58), (4.40, 4.58)]), z2+0.001, 0, '床板_中')
    m.box(1.97, 2.90, 3.40, 4.58, 4.36, F2-0.001, W, 0.5)
    y = 1.59; newel(m, 2.02, y, F1); balustrade(m, (2.08, y, F1+r), (4.70, y, F1+r+2.62*r/t), low=-0.02); newel(m, 4.80, 1.70, z1, 1.18)
    x = 4.96; balustrade(m, (x, 1.80, z1+r), (x, 3.16, z1+r+1.36*r/t2), low=-0.02); newel(m, 4.92, 3.28, z2, 1.18); balustrade(m, (4.86, 3.44, z2), (4.46, 3.44, z2)); newel(m, 4.40, 3.44, z2, 1.2)
    balustrade(m, (4.36, 3.44, z2+r), (2.96, 3.44, z2+r+1.40*r/t3), low=-0.02); newel(m, 2.88, 3.44, F2); balustrade(m, (2.82, 3.44, F2), (2.05, 3.44, F2)); newel(m, 1.95, 3.44, F2); balustrade(m, (1.93, 3.38, F2), (1.93, 0.30, F2)); newel(m, 1.93, 0.27, F2)
    m.box(1.86, 2.0, 0.21, 3.40, F2-0.002, F2+0.03, W, 0.6); m.obj('階段_広間', f'{CI}/1階/階段')
    m = MB(502); t = (6.45-1.28)/21; flight(m, (1.28, -1.58), (1, 0), (0, -1), 1.17, 22, t, r, F1, close=True)
    y = -1.64; newel(m, 1.22, y, F1); balustrade(m, (1.28, y, F1+r), (6.42, y, F1+r+5.14*r/t), low=-0.02); newel(m, 6.50, y, F2); balustrade(m, (6.50, y+0.06, F2), (6.50, -0.28, F2)); newel(m, 6.50, -0.25, F2); m.box(6.45, 6.60, -1.58, -0.19, F2-0.002, F2+0.03, W, 0.6)
    m.box(6.451, 6.62, -2.75, -1.58, F1, C1, '壁紙_廊下', 0.5, skip='c- c+'); m.obj('階段_南廊下', f'{CI}/1階/階段')
