"""遠景: 南岸の村 (図8). 家・郵便局・道・桟橋・防波堤と灯台・電柱"""
from site_build import *
def zg(x, y): return float(TE.ground(x, y))
def house(m, x, y, rot, w, d, h, roof, wall, pitch=0.55, hip=False, chim=False, porch=False, seed=0):
    r = random.Random(seed or int(abs(x*7+y*3))); M = TR(x, y, zg(x, y)-0.15) @ rotz(math.radians(rot)); t = MB(1); W, D = w/2, d/2; o = 0.45; zr = h+pitch*(D+o)
    t.box(-W, W, -D, D, -0.6, h, wall, 0.5, 'b+'); t.box(-W-.04, W+.04, -D-.04, D+.04, -0.6, 0.3, '村_石', 0.4)
    e = h-pitch*o*0.4; hx = D*0.9 if hip else 0
    A = [(-W-o, -D-o, e), (W+o, -D-o, e), (W+o, D+o, e), (-W-o, D+o, e)]; R = [(-W-o+hx, 0, zr), (W+o-hx, 0, zr)]; T_ = 0.16; up = lambda P: [(a, b, c+T_) for a, b, c in P]
    V = up(A)+up(R); rr = r.random(); t.add(V, [[0, 1, 5, 4], [2, 3, 4, 5]]+([[1, 2, 5], [3, 0, 4]] if hip else []), roof, rr); t.add(A+up(A), [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [3, 2, 1, 0]], '村_白', 0.3)
    if not hip:
        for s in (-1, 1): p = [(s*W, -D, h-.05), (s*W, D, h-.05), (s*W, 0, zr-.05)]; t.poly(p if s > 0 else p[::-1], wall, 0.5); q = [(s*(W+o), -D-o, e), (s*(W+o), D+o, e), (s*(W+o), 0, zr)]; q = q+[(a, b, c+T_) for a, b, c in q]; t.add(q, [[0, 2, 5, 3], [2, 1, 4, 5]] if s > 0 else [[2, 0, 3, 5], [1, 2, 5, 4]], '村_白', .3)
    fl = 2 if h > 4.2 else 1
    for f in range(fl):
        z = 1.0+f*2.75
        for s in (-1, 1):
            n = max(2, int(w/2.3))
            for i in range(n):
                a = -W+w*(i+.5)/n
                if r.random() < 0.14: continue
                t.fbox(Fr((a, s*D, z), (s*-1*-1, 0, 0), (0, 0, 1), (0, s, 0)) if s < 0 else Fr((a, D, z), (-1, 0, 0), (0, 0, 1), (0, 1, 0)), -.62, .62, -.06, 1.16, 0, .035, '村_白', .3); fr = Fr((a, s*D, z), (-s, 0, 0), (0, 0, 1), (0, s, 0)); t.fbox(fr, -.54, .54, 0, 1.08, .035, .05, '村_窓', None); t.fbox(fr, -.025, .025, 0, 1.08, .05, .065, '村_白', .3)
        for s in (-1, 1): fr = Fr((s*W, 0, z), (0, s, 0), (0, 0, 1), (s, 0, 0)); t.fbox(fr, -.56, .56, -.06, 1.14, 0, .035, '村_白', .3); t.fbox(fr, -.48, .48, 0, 1.06, .035, .05, '村_窓', None)
    fr = Fr((W*0.35, -D, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0)); t.fbox(fr, -.55, .55, .1, 2.15, .04, .08, '村_木', .4); t.sweep([(0, 0), (.9, -.25), (.9, -.33), (0, -.10)], fr.P(-.9, 2.55), fr.P(.9, 2.55), (0, 0, 1), (0, -1, 0), roof)
    if chim: t.box(-W*.5-.28, -W*.5+.28, .3, .86, h, zr+1.0, '村_石')
    if porch: t.sweep([(0, 0), (1.7, -.55), (1.7, -.72), (0, -.14)], (-W-.3, -D, 2.95), (W+.3, -D, 2.95), (0, 0, 1), (0, -1, 0), roof); [t.box(q-.06, q+.06, -D-1.55, -D-1.43, 0, 2.3, '村_白', .4) for q in (-W, -W*.33, W*.33, W)]
    m.merge(t, M)
def ribbon(m, L, w, dz, mat, step=4.0, smooth=True, s0=0, s1=None):
    L = Line(L, smooth) if not isinstance(L, Line) else L; s1 = s1 or L.L; n = max(2, int((s1-s0)/step)); P = [L.xy(s0+(s1-s0)*i/n) for i in range(n+1)]; N = [L.n(s0+(s1-s0)*i/n) for i in range(n+1)]; K = (-1, -.33, .33, 1); X = np.array([[p-q*k*w for k in K] for p, q in zip(P, N)]); zz = TE.ground(X[..., 0], X[..., 1]); zz = np.maximum(zz, np.max(zz, 1)[:, None]-0.35)+dz
    V = [(X[i, j, 0], X[i, j, 1], zz[i, j]) for i in range(n+1) for j in range(4)]; m.add(V, [[i*4+j, (i+1)*4+j, (i+1)*4+j+1, i*4+j+1] for i in range(n) for j in range(3)], mat, 0.5, smooth=True)
def build_village():
    m = MB(701)                                                   # 道
    ribbon(m, TE.ROAD_S, 2.6, 0.10, '村_道'); ribbon(m, TE.ROAD_S2, 1.9, 0.12, '村_道'); ribbon(m, TE.ROAD_N, 2.2, 0.07, '村_砂利道', 3.0); ribbon(m, [(1.8, 37.6), (1.8, 34.5), (1.8, 32.6)], 1.75, 0.05, '村_砂利道', 0.8, False)
    ribbon(m, [(68, -304), (92, -296), (118, -268), (134, -232), (128, -196), (112, -176)], 1.0, 0.10, '村_砂利道', 2.5)
    o = m.obj('村の道', f'{FC}/村')
    # 家 (図8の画面位置から逆投影)
    H = [(58, -352, 25, 9.0, 7.4, 5.6, '村_屋根青', '村_白', dict(hip=True, porch=True)), (34, -386, 15, 11, 8, 5.4, '村_屋根灰', '村_壁茶', dict(chim=True)), (20, -362, -12, 9, 7.5, 5.6, '村_屋根灰', '村_壁黄', {}), (34, -312, 8, 7, 5, 3.0, '村_屋根茶', '村_木', {}), (24, -306, 20, 5, 4, 2.6, '村_屋根灰', '村_木', {}), (22, -330, 40, 5, 4, 2.8, '村_屋根赤', '村_壁白', {}),
         (-92, -352, 5, 8, 6, 3.2, '村_屋根茶', '村_壁茶', {}), (-128, -345, 12, 10, 7, 5.4, '村_屋根灰', '村_壁灰', dict(chim=True)), (-164, -336, 18, 9, 7, 5.2, '村_屋根赤', '村_壁白', {}), (-150, -330, 8, 8, 6, 3.2, '村_屋根緑', '村_壁白', {}), (-222, -352, 14, 11, 8, 5.5, '村_屋根茶', '村_壁黄', {}), (-246, -372, 24, 9, 7, 5.2, '村_屋根灰', '村_壁茶', {}),
         (-102, -466, 0, 10, 8, 5.4, '村_屋根緑', '村_壁白', dict(chim=True)), (-138, -458, 10, 10, 8, 5.4, '村_屋根茶', '村_壁黄', {}), (-168, -450, 6, 9, 7, 5.2, '村_屋根緑', '村_壁白', {}), (-36, -452, -8, 9, 8, 5.2, '村_屋根茶', '村_壁黄', {}), (-300, -520, 12, 11, 8, 5.5, '村_屋根緑', '村_壁白', {}), (-318, -300, 14, 9, 7, 5.2, '村_屋根青', '村_壁白', {}), (-352, -308, 20, 9, 7, 3.2, '村_屋根茶', '村_壁茶', {}), (-392, -300, 20, 9, 7, 5.2, '村_屋根赤', '村_壁白', {}),
         (128, -390, 60, 12, 8.5, 5.6, '村_屋根灰', '村_壁白', dict(chim=True)), (150, -330, -20, 9, 7, 5.2, '村_屋根赤', '村_壁黄', {}), (165, -300, 10, 9, 7, 3.2, '村_屋根青', '村_壁灰', {})]
    m = MB(702)
    for i, (x, y, rt, w, d, h, rf, wl, kw) in enumerate(H): house(m, x, y, rt, w, d, h, rf, wl, seed=i+3, **kw)
    r = random.Random(12); L = Line(TE.ROAD_S); i = 0
    for k in range(64):                                           # 奥の町並み
        d = 520+k*15.5+r.uniform(-4, 4)
        if d > L.L-20: break
        p, n = L.xy(d), L.n(d); s = -1 if r.random() < 0.0 else 1; off = -(9+r.uniform(0, 8)+(26 if k % 3 == 1 else 0)+(48 if k % 5 == 2 else 0)); q = p-n*off*1.0 if False else p+np.array([-n[0], -n[1]])*off*(-1 if n[1] > 0 else 1)
        if TE.inside(TE.BAY, np.array([q[0]]), np.array([q[1]]))[0]: q = p*2-q
        if TE.inside(TE.BAY, np.array([q[0]]), np.array([q[1]]))[0]: continue
        house(m, q[0], q[1], math.degrees(math.atan2(n[0], -n[1]))+r.uniform(-14, 14), r.uniform(8, 12), r.uniform(6.5, 8.5), r.choice((3.2, 5.2, 5.4)), r.choice(['村_屋根青', '村_屋根赤', '村_屋根灰', '村_屋根茶', '村_屋根緑']), r.choice(['村_壁白', '村_壁黄', '村_壁灰', '村_壁白']), seed=100+k)
    m.obj('村の家', f'{FC}/村')
    m = MB(703)                                                   # 郵便ポスト・電柱・ガードポスト・畑・鳥居
    x, y = 66.0, -343.5; z = zg(x, y); m.cyl((x, y, z), (x, y, z+1.15), .19, .19, 12, '村_赤', .5); m.lathe([(.24, 1.15), (.24, 1.22), (.12, 1.34), (0.001, 1.38)], 12, TR(x, y, z), '村_赤', .5)
    for ln, off, st in ((Line(TE.ROAD_S), 4.0, 34), (Line(TE.ROAD_S2), -3.4, 36)):
        P = []
        for k in range(int(min(ln.L, 900)/st)):
            p, n = ln.xy(12+k*st), ln.n(12+k*st); q = p+n*off*(-1 if ln.xy(12+k*st)[1] < -200 and n[1] < 0 else 1); z = zg(*q); m.cyl((q[0], q[1], z-.3), (q[0], q[1], z+7.4), .13, .09, 7, '村_木'); d = Vector((n[0], n[1], 0)); c = Vector((q[0], q[1], z+6.9)); m.beam(c-d*.8, c+d*.8, .1, .1, '村_木'); P.append((c, d))
        for (a, da), (b, db) in zip(P[:-1], P[1:]):
            for s in (-.7, .7): p, q = a+da*s, b+db*s*(1 if da.dot(db) > 0 else -1); m.tube([p.lerp(q, t)-Vector((0, 0, 1.1*4*t*(1-t))) for t in (0, .25, .5, .75, 1)], .022, 3, '村_木', cap=False)
    ln = Line(TE.ROAD_S)
    for k in range(95): d = 120+k*3.2; p, n = ln.xy(d), ln.n(d); s = 1 if TE.dist(TE.BAY.exterior, *(p+n*3.4)) < TE.dist(TE.BAY.exterior, *(p-n*3.4)) else -1; q = p+n*3.4*s; z = zg(*q); m.box(q[0]-.09, q[0]+.09, q[1]-.09, q[1]+.09, z-.2, z+.85, '村_白', .5)
    for k in range(14): x0, y0 = -44+k*1.5, -334; z = zg(x0, y0); m.beam((x0, y0, z+.1), (x0+5, y0-17, zg(x0+5, y0-17)+.1), 1.0, .28, '村_畑' if k % 3 else '村_作物', rnd=k/14)
    x, y = -52, -383; z = zg(x, y)
    for s in (-1, 1): m.cyl((x+s*1.7, y, z-.2), (x+s*1.5, y, z+4.0), .17, .14, 10, '村_白', .4)
    m.beam((x-2.5, y, z+4.1), (x+2.5, y, z+4.1), .34, .26, '村_白'); m.beam((x-1.9, y, z+3.2), (x+1.9, y, z+3.2), .2, .22, '村_白'); m.obj('村の小物', f'{FC}/村')
    m = MB(704)                                                   # 桟橋・防波堤・灯台
    a, b = Vector((-318, -258, -2.3)), Vector((-326, -212, -2.3)); m.beam(a, b, 2.4, .22, '村_木')
    for k in range(9): p = a.lerp(b, k/8); [m.cyl((p.x+s*1.1, p.y, -6), (p.x+s*1.1, p.y, -1.4), .14, .14, 7, '村_木') for s in (-1, 1)]
    a, b = Vector((-1172, 40, -1.2)), Vector((-1200, 214, -1.2)); m.beam(a, b, 8, 6, '村_石'); x, y = -1198, 206; m.cyl((x, y, 1.8), (x, y, 3.2), 5, 4.6, 16, '村_石'); m.cyl((x, y, 3.2), (x, y, 15), 2.0, 1.45, 16, '村_白', .5); m.cyl((x, y, 15), (x, y, 15.5), 2.2, 2.2, 16, '村_赤', .5); m.cyl((x, y, 15.5), (x, y, 17.6), 1.1, 1.1, 12, '灯台灯', .5); m.lathe([(1.5, 17.6), (0.9, 18.4), (0.01, 18.9)], 12, TR(x, y, 0), '村_赤', .5)
    m.obj('桟橋と灯台', f'{FC}/村')
    m = MB(705)                                                   # 沖の小舟
    for x, y, a in ((-250, -170, .4), (-355, -205, 1.8), (-520, -60, .9), (-820, 60, 2.4)):
        M = TR(x, y, 0) @ rotz(a); V = []
        for t in range(9): u = -1+t/4; w = .85*(1-max(0, u)**2.6)*(1-.25*max(0, -u)); V += [M @ Vector((u*2.6, -w, .55+.2*max(0, u)**2)), M @ Vector((u*2.6, 0, -.25)), M @ Vector((u*2.6, w, .55+.2*max(0, u)**2))]
        m.add(V, [[3*i+j, 3*i+3+j, 3*i+4+j, 3*i+1+j][::-1] for i in range(8) for j in range(2)]+[[3*i, 3*i+2, 3*i+5, 3*i+3][::-1] for i in range(8)], '村_白', .5); m.box(x-.5, x+.5, y-.4, y+.4, .4, 1.3, '村_壁茶')
    o = m.obj('沖の小舟', f'{FC}/村'); ctrl.drv(o, 'location', '-5+1.5*tide+0.03*sin(frame*0.06)', 2)
