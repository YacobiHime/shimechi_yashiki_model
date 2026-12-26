"""家具・小物. すべて原点=床の中心, 正面=-Y. 同じ形はメッシュ共有"""
from common import *
import ctrl
CF = '20_屋敷_内装/家具'
_mesh = {}; PLACED = []
def place(name, coll, x, y, z, rot, key, build, origin=(0, 0, 0), sharp=40):
    if key not in _mesh:
        m = MB(seed=sum(map(ord, key))); build(m); _mesh[key] = m.mesh('家具_'+key, sharp=sharp)
    o = bpy.data.objects.new(name, _mesh[key]); o.location = (x, y, z); o.rotation_euler = (0, 0, math.radians(rot)); coll_get(f'{CF}/{coll}').objects.link(o); PLACED.append(o); return o
def lit(o, room):
    """灯り面の点灯を部屋のプロパティに連動"""
    o['点灯'] = 1.0; ctrl.drv(o, '["点灯"]', 'r', r='灯_'+room); return o

# ------------------------------------------------ 部品
def soft(m, x0, x1, y0, y1, z0, z1, r, mat, n=2, puff=0.0, rnd=None, M=None):
    """角の丸い箱(クッション)"""
    c = Vector(((x0+x1)/2, (y0+y1)/2, (z0+z1)/2)); h = Vector((abs(x1-x0)/2, abs(y1-y0)/2, abs(z1-z0)/2)); r = min(r, *h)*0.999
    def ax(a):
        e = [-a+r*(1-math.cos(math.pi/2*i/n)) for i in range(n+1)]; mid = [] if a-r < 0.05 else [(-a+r)*(1-2*(j+1)/4) for j in range(3)]
        return e+mid+[-q for q in e[::-1]]
    G = [ax(v) for v in h]; idx = {}; V = []; F = []
    def vid(p):
        k = tuple(round(q, 5) for q in p)
        if k not in idx:
            q = Vector([max(-h[i]+r, min(h[i]-r, p[i])) for i in range(3)]); d = Vector(p)-q; w = q+d.normalized()*r if d.length > 1e-9 else Vector(p)
            if puff: w.z *= 1-puff*(max(abs(w.x)/h.x, abs(w.y)/h.y)**3); w.x *= 1-0.10*puff*(1-(w.y/h.y)**2); w.y *= 1-0.10*puff*(1-(w.x/h.x)**2)
            w = w+c; idx[k] = len(V); V.append(M @ w if M else w)
        return idx[k]
    for a in range(3):
        b, c2 = (a+1) % 3, (a+2) % 3
        for sg in (-1, 1):
            for i in range(len(G[b])-1):
                for j in range(len(G[c2])-1):
                    q = []
                    for u, v in ((i, j), (i+1, j), (i+1, j+1), (i, j+1)): p = [0, 0, 0]; p[a] = sg*h[a]; p[b] = G[b][u]; p[c2] = G[c2][v]; q.append(vid(p))
                    if len(set(q)) >= 3: q = [w for k, w in enumerate(q) if w not in q[:k]]; F.append(q if sg > 0 else q[::-1])
    m.add(V, F, mat, rnd, smooth=True)
def leg(m, x, y, z0, z1, r, mat, style=0, seg=8):
    H = z1-z0
    if style == 0: p = [(r*0.55, 0), (r*0.7, H*0.08), (r*0.55, H*0.14), (r*0.8, H*0.5), (r, H*0.78), (r*0.6, H*0.82), (r*1.05, H*0.86), (r*1.05, H)]
    else: p = [(r*0.6, 0), (r, H)]
    m.lathe(p, seg, TR(x, y, z0), mat, 0.5)
def vase(m, x, y, z, s, mat, flowers=None, seed=0):
    m.lathe([(0.03*s, 0), (0.06*s, 0.02*s), (0.075*s, 0.07*s), (0.055*s, 0.13*s), (0.035*s, 0.16*s), (0.048*s, 0.19*s)], 12, TR(x, y, z), mat, 0.5)
    if flowers:
        r = random.Random(seed)
        for i in range(16):
            a = r.uniform(0, 6.28); d = r.uniform(0.02, 0.12)*s; h = r.uniform(0.27, 0.42)*s; p = Vector((x+d*math.cos(a), y+d*math.sin(a), z+h)); m.beam((x, y, z+0.16*s), p, 0.004, 0.004, '葉_室内')
            if i % 3: m.ball(p, 0.026*s, flowers, 6, 4)
            for k in range(2): q = p-Vector((0, 0, 0.07*s*(k+1))); e = Vector((math.cos(a+k*2), math.sin(a+k*2), 0.3))*0.07*s; w = Vector((-e.y, e.x, 0))*0.3; m.poly([q, q+e*0.5+w, q+e, q+e*0.5-w], '葉_室内')
def book_row(m, x0, x1, y0, y1, z, hmax, r):
    x = x0
    while x < x1-0.02:
        w = r.uniform(0.018, 0.05); h = hmax*r.uniform(0.68, 0.96)
        if r.random() < 0.08: x += r.uniform(0.04, 0.12); continue
        if x+w > x1: break
        m.box(x, x+w-0.002, y0+r.uniform(0, 0.03), y1, z, z+h, '本', r.random()); x += w

# ------------------------------------------------ 椅子・ソファ
def chair(wood='木_濃茶', seat='布_赤', back=0.98):
    def b(m):
        for x in (-0.2, 0.2): leg(m, x, -0.19, 0, 0.44, 0.024, wood); m.beam((x, 0.19, 0), (x*0.96, 0.25, back), 0.032, 0.036, wood, (0, 1, 0), 0.5)
        m.box(-0.225, 0.225, -0.215, 0.215, 0.39, 0.45, wood, 0.5); soft(m, -0.215, 0.215, -0.205, 0.19, 0.44, 0.50, 0.028, seat)
        for z, h, w in ((back-0.06, 0.11, 0.0), (0.60, 0.05, 0.0)): m.box(-0.2, 0.2, 0.205+z*0.045, 0.232+z*0.045, z-h/2, z+h/2, wood, 0.6)
        for x in (-0.09, 0, 0.09): m.box(x-0.022, x+0.022, 0.222, 0.242, 0.6, back-0.08, wood, 0.4)
        for y in (-0.19, 0.2): m.box(-0.2, 0.2, y-0.01, y+0.01, 0.17, 0.2, wood, 0.5)
        for x in (-0.2, 0.2): m.box(x-0.01, x+0.01, -0.19, 0.2, 0.20, 0.23, wood, 0.5)
        for x in (-0.2, 0.2): m.ball((x*0.96, 0.25, back+0.012), 0.022, wood, 8, 5)
    return b
def armchair(fab='布_緑', wood='木_濃茶', w=0.80, seats=1):
    def b(m):
        W = w/2
        soft(m, -W+0.03, W-0.03, -0.36, 0.36, 0.14, 0.34, 0.04, fab, rnd=0.4)
        k = (2*W-0.32)/seats
        for i in range(seats): soft(m, -W+0.16+i*k+0.004, -W+0.16+(i+1)*k-0.004, -0.40, 0.18, 0.33, 0.47, 0.055, fab, rnd=0.6); soft(m, -W+0.16+i*k+0.004, -W+0.16+(i+1)*k-0.004, 0.10, 0.30, 0.44, 0.88, 0.07, fab, rnd=0.5)
        soft(m, -W+0.05, W-0.05, 0.22, 0.42, 0.18, 0.93, 0.08, fab, rnd=0.4)
        for sg in (-1, 1): x0, x1 = sorted((sg*(W-0.17), sg*W)); soft(m, x0, x1, -0.37, 0.36, 0.16, 0.62, 0.08, fab, rnd=0.45)
        for x in (-W+0.08, W-0.08):
            for y in (-0.3, 0.32): m.lathe([(0.02, 0), (0.032, 0.14)], 8, TR(x, y), wood, 0.5)
    return b
def chaise(fab='布_生成', wood='木_濃茶'):
    def b(m):
        soft(m, -0.95, 0.9, -0.34, 0.34, 0.28, 0.45, 0.06, fab); M = TR(-0.78, 0, 0.42) @ Matrix.Rotation(math.radians(-28), 4, 'Y'); soft(m, -0.09, 0.09, -0.34, 0.34, 0, 0.58, 0.07, fab, M=M)
        m.box(-0.95, 0.9, -0.33, 0.33, 0.22, 0.29, wood, 0.5)
        for x in (-0.86, 0.82):
            for y in (-0.27, 0.27): leg(m, x, y, 0, 0.22, 0.03, wood)
        soft(m, -0.72, -0.42, -0.24, 0.24, 0.45, 0.58, 0.06, '布_黄緑', puff=0.3)
    return b
def stool(fab='布_黄緑', wood='木_濃茶'):
    def b(m):
        for x in (-0.17, 0.17):
            for y in (-0.14, 0.14): leg(m, x, y, 0, 0.40, 0.022, wood)
        m.box(-0.20, 0.20, -0.17, 0.17, 0.36, 0.41, wood, 0.5); soft(m, -0.20, 0.20, -0.17, 0.17, 0.40, 0.48, 0.035, fab)
    return b
def bench(fab='布_青', wood='木_濃茶', cushion='布_黄緑'):
    def b(m):
        W = 0.58
        for x in (-W, W):
            m.box(x-0.03, x+0.03, -0.24, -0.18, 0, 0.62, wood, 0.5); m.box(x-0.03, x+0.03, 0.17, 0.23, 0, 0.92, wood, 0.5); m.ball((x, 0.20, 0.95), 0.036, wood, 8, 6); m.ball((x, -0.21, 0.65), 0.032, wood, 8, 6)
            m.box(x-0.022, x+0.022, -0.2, 0.2, 0.55, 0.60, wood, 0.6)
        m.box(-W, W, -0.23, 0.22, 0.36, 0.41, wood, 0.5); soft(m, -W+0.04, W-0.04, -0.22, 0.17, 0.40, 0.49, 0.03, fab); m.box(-W, W, 0.185, 0.215, 0.80, 0.89, wood, 0.5); soft(m, -W+0.06, W-0.06, 0.15, 0.20, 0.56, 0.80, 0.02, fab)
        M = TR(0.0, 0.10, 0.62) @ Matrix.Rotation(math.radians(-18), 4, 'X'); soft(m, -0.40, -0.10, -0.06, 0.06, -0.14, 0.15, 0.055, cushion, M=M)
    return b
# ------------------------------------------------ 机・テーブル
def round_table(r=0.5, h=0.72, wood='木_濃茶', cloth=None, legs=0):
    def b(m):
        m.lathe([(r-0.012, h-0.035), (r, h-0.022), (r, h-0.008), (r-0.010, h)], 32, Matrix(), wood, 0.5)
        if legs:
            for i in range(legs): a = math.pi*2*i/legs+math.pi/4; leg(m, 0.7*r*math.cos(a), 0.7*r*math.sin(a), 0, h-0.035, 0.028, wood)
            m.lathe([(0.62*r, h-0.10), (0.72*r, h-0.10), (0.72*r, h-0.03)], 24, Matrix(), wood, 0.5, False); m.box(-0.5*r, 0.5*r, -0.012, 0.012, 0.16, 0.19, wood); m.box(-0.012, 0.012, -0.5*r, 0.5*r, 0.161, 0.191, wood)
        else:
            m.lathe([(0.05, 0.12), (0.07, 0.2), (0.045, 0.3), (0.06, 0.45), (0.035, 0.52), (0.09, h-0.05), (0.12, h-0.03)], 12, Matrix(), wood, 0.5)
            for i in range(4): a = math.pi*2*i/4+math.pi/4; c, s = math.cos(a), math.sin(a); m.tube([(0.03*c, 0.03*s, 0.17), (0.14*c, 0.14*s, 0.15), (0.24*c, 0.24*s, 0.07), (0.32*c, 0.32*s, 0.025)], [0.03, 0.028, 0.024, 0.02], 6, wood, 0.5)
        if cloth:
            R = r+0.015; n = 48; V = []; F = []; drop = 0.28
            V.append((0, 0, h+0.004))
            for k, (rr, zz, am) in enumerate([(R, h+0.004, 0), (R+0.012, h-0.02, 0.004), (R+0.02, h-drop*0.5, 0.018), (R+0.03, h-drop, 0.034)]):
                for i in range(n): a = 2*math.pi*i/n; q = rr+am*math.cos(12*a); V.append((q*math.cos(a), q*math.sin(a), zz-(0.012*math.cos(12*a) if k == 3 else 0)))
            F += [[0, 1+i, 1+(i+1) % n] for i in range(n)]
            for k in range(3): F += [[1+k*n+i, 1+(k+1)*n+i, 1+(k+1)*n+(i+1) % n, 1+k*n+(i+1) % n] for i in range(n)]
            m.add(V, F, cloth, 0.5, smooth=True)
    return b
def table(w, d, h=0.74, wood='木_濃茶', r=0.045, runner=None):
    def b(m):
        m.box(-w/2, w/2, -d/2, d/2, h-0.035, h, wood, 0.6); m.box(-w/2+0.06, w/2-0.06, -d/2+0.06, d/2-0.06, h-0.13, h-0.035, wood, 0.45)
        for x in (-w/2+0.10, w/2-0.10):
            for y in (-d/2+0.10, d/2-0.10): leg(m, x, y, 0, h-0.05, r, wood)
        if runner: m.box(-0.20 if d > w else -w/2-0.012, 0.20 if d > w else w/2+0.012, -d/2-0.012 if d > w else -0.18, d/2+0.012 if d > w else 0.18, h, h+0.006, runner)
    return b
def desk(w=1.6, d=0.8, wood='木_濃茶'):
    def b(m):
        h = 0.76; m.box(-w/2, w/2, -d/2, d/2, h-0.04, h, wood, 0.6); m.box(-w/2+0.12, w/2-0.12, -d/2+0.1, d/2-0.1, h, h+0.004, '布_緑')
        for sg in (-1, 1):
            x0, x1 = sorted((sg*(w/2-0.04), sg*(w/2-0.46))); m.box(x0, x1, -d/2+0.04, d/2-0.04, 0.05, h-0.04, wood, 0.45)
            for i in range(4): z = 0.09+i*0.155; m.box(x0+0.02, x1-0.02, d/2-0.042, d/2-0.028, z, z+0.14, wood, 0.7); m.ball(((x0+x1)/2, d/2-0.02, z+0.07), 0.014, '金物_真鍮', 8, 5)
        m.box(-w/2+0.46, w/2-0.46, -d/2+0.05, -d/2+0.07, 0.25, h-0.04, wood, 0.4)
        m.box(-0.45, -0.15, 0.05, 0.27, h+0.004, h+0.03, '革_茶'); m.box(0.2, 0.42, -0.05, 0.25, h+0.004, h+0.012, '紙'); m.cyl((0.55, -0.2, h), (0.55, -0.2, h+0.09), 0.03, 0.03, 10, '陶器_青')
    return b
# ------------------------------------------------ 収納
def cabinet(w, d, h, wood='木_濃茶', doors=2, drawers=1, top=None, legs=0.08):
    def b(m):
        y = -d/2; m.box(-w/2, w/2, -d/2, d/2, legs, h-0.03, wood, 0.45); m.box(-w/2-0.02, w/2+0.02, -d/2-0.02, d/2, h-0.03, h, wood, 0.6)
        if legs: m.box(-w/2+0.02, w/2-0.02, -d/2+0.02, d/2-0.02, 0, legs, wood, 0.3)
        dh = 0.16 if drawers else 0; cw = w/doors
        for i in range(doors):
            x0, x1 = -w/2+i*cw+0.02, -w/2+(i+1)*cw-0.02; z0, z1 = legs+0.03, h-0.05-dh
            m.box(x0, x1, y-0.014, y, z0, z1, wood, 0.6); m.box(x0+0.06, x1-0.06, y-0.024, y-0.012, z0+0.06, z1-0.06, wood, 0.8)
            m.ball(((x1-0.03 if i % 2 == 0 else x0+0.03), y-0.028, (z0+z1)/2), 0.014, '金物_真鍮', 8, 5)
            if drawers: m.box(x0, x1, y-0.016, y, h-0.04-dh, h-0.045, wood, 0.7); m.ball(((x0+x1)/2, y-0.028, h-0.04-dh/2), 0.014, '金物_真鍮', 8, 5)
        if top: top(m, h)
    return b
def bookcase(w, h, d=0.32, shelves=5, wood='木_濃茶', seed=1, fill=1.0):
    def b(m):
        r = random.Random(seed); t = 0.028
        for x in (-w/2, w/2-t): m.box(x, x+t, -d/2, d/2, 0, h, wood, 0.5)
        m.box(-w/2, w/2, d/2-0.012, d/2, 0.05, h, wood, 0.3); m.box(-w/2-0.025, w/2+0.025, -d/2-0.025, d/2, h, h+0.05, wood, 0.6); m.box(-w/2+t, w/2-t, -d/2+0.01, d/2, 0, 0.08, wood, 0.4)
        e = (h-0.08)/shelves
        for i in range(shelves+1): m.box(-w/2+t, w/2-t, -d/2+0.004, d/2-0.012, 0.08+i*e-t/2, 0.08+i*e+t/2, wood, 0.5)
        for i in range(shelves):
            if r.random() < fill: book_row(m, -w/2+t+0.01, w/2-t-0.01, -d/2+0.05, d/2-0.02, 0.08+i*e+t/2, e-t, r)
    return b
def wardrobe(w=1.2, h=2.1, d=0.58, wood='木_中茶'):
    def b(m):
        m.box(-w/2, w/2, -d/2, d/2, 0.06, h, wood, 0.45); m.box(-w/2-0.04, w/2+0.04, -d/2-0.04, d/2, h, h+0.07, wood, 0.6); m.box(-w/2+0.02, w/2-0.02, -d/2+0.02, d/2, 0, 0.06, wood, 0.3)
        for sg in (-1, 1):
            x0, x1 = sorted((sg*0.006, sg*(w/2-0.02))); y = -d/2; m.box(x0, x1, y-0.02, y, 0.32, h-0.04, wood, 0.6)
            for a, c in ((0.38, 1.0), (1.06, h-0.10)): m.box(x0+0.07, x1-0.07, y-0.03, y-0.018, a, c, wood, 0.8)
            m.box(x0, x1, y-0.02, y, 0.09, 0.30, wood, 0.7); m.ball((sg*0.04, y-0.035, 1.03), 0.016, '金物_真鍮', 8, 5); m.ball(((x0+x1)/2, y-0.035, 0.2), 0.016, '金物_真鍮', 8, 5)
    return b
def secretary():
    """図6: 折りたたみ机+本棚 (左=引出し付き机, 右=棚付き)"""
    wood = '木_濃茶'
    def b(m):
        r = random.Random(6); y0, y1 = -0.29, 0.26; h = 0.76; W = 1.04
        m.box(-W, W, y0-0.02, y1, h-0.03, h, wood, 0.65)
        m.box(-W+0.02, -0.28, y0, y1, 0.05, h-0.03, wood, 0.45); m.box(W-0.42, W-0.02, y0, y1, 0.05, h-0.03, wood, 0.45)           # 袖
        for i in range(4):
            z = 0.08+i*0.16; m.box(-W+0.04, -0.30, y0-0.014, y0, z, z+0.145, wood, 0.75)
            for x in (-W+0.2, -0.46): m.ball((x, y0-0.024, z+0.07), 0.013, '金物_真鍮', 8, 5)
        m.box(W-0.40, W-0.04, y0-0.014, y0, 0.09, 0.68, wood, 0.7); m.box(W-0.35, W-0.09, y0-0.024, y0-0.012, 0.15, 0.62, wood, 0.9)
        for k in range(3): m.lathe([(0.05-0.012*k, 0), (0.052-0.012*k, 0.008)], 12, TR(W-0.22, y0-0.022, 0.38) @ Matrix.Rotation(math.pi/2, 4, 'X'), wood, 0.3)
        # 右: 斜めの側板と小棚
        xa, xb = -0.02, W-0.03
        for x in (xa, xb-0.03): m.extrude([[(y0, h), (y1, h), (y1, 2.02), (0.02, 2.02), (0.02, 1.28), (y0+0.1, h+0.06)]], wood, Fr((x, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)), 0, 0.03, 0.5)
        m.box(xa, xb, y1-0.014, y1, h, 2.02, wood, 0.3); m.box(xa-0.03, xb+0.03, -0.01, y1, 2.02, 2.07, wood, 0.65)
        for z in (1.27, 1.63): m.box(xa+0.03, xb-0.03, 0.02, y1-0.014, z, z+0.024, wood, 0.55)
        book_row(m, xa+0.05, xb-0.05, 0.06, y1-0.02, h+0.24, 0.24, r); m.box(xa+0.03, xb-0.03, 0.05, y1-0.014, h+0.215, h+0.24, wood, 0.5)
        book_row(m, xa+0.42, xb-0.08, 0.06, y1-0.02, 1.654, 0.27, r); book_row(m, xa+0.60, xb-0.06, 0.06, y1-0.02, 1.294, 0.26, r)
        x = xa+0.22; m.extrude([[(-0.12, 0), (0.12, 0), (0.09, -0.035), (-0.09, -0.035)][::-1]], '木_明', Fr((x, 0.12, 1.70), (1, 0, 0), (0, 0, 1), (0, -1, 0)), -0.02, 0.02)                     # 帆船
        m.poly([(x-0.01, 0.118, 1.71), (x+0.10, 0.118, 1.715), (x-0.01, 0.118, 1.92)], '布_白'); m.poly([(x-0.02, 0.118, 1.71), (x-0.02, 0.118, 1.90), (x-0.10, 0.118, 1.715)], '布_白'); m.cyl((x-0.015, 0.12, 1.69), (x-0.015, 0.12, 1.94), 0.003, 0.003, 5, '木_明')
        x = xa+0.26; m.lathe([(0.09, 0), (0.075, 0.05), (0.035, 0.11), (0.03, 0.15)], 12, TR(x, 0.13, 1.294), '布_桃', 0.4); m.ball((x, 0.13, 1.294+0.19), 0.036, '布_枕', 10, 6); m.ball((x, 0.14, 1.294+0.205), 0.041, '花_白黄', 10, 6)      # 人形
        vase(m, xa+0.46, 0.13, 1.294, 0.9, '陶器_青')
        # 机上: 鏡・便箋・インク
        m.box(-0.62, -0.34, -0.02, 0.24, h, h+0.16, wood, 0.6); m.box(-0.16, 0.02+0.3, -0.24, -0.02, h, h+0.006, '紙'); m.box(0.40, 0.62, -0.22, -0.08, h, h+0.004, '布_桃')
        m.lathe([(0.055, 0), (0.05, 0.008), (0.008, 0.012), (0.008, 0.05)], 12, TR(-0.24, 0.02, h), '金物_真鍮')
        E = 20; ctr = Vector((-0.24, 0.02, h+0.17)); p = [ctr+Vector((0.085*math.cos(2*math.pi*i/E), 0.02*math.sin(2*math.pi*i/E), 0.12*math.sin(2*math.pi*i/E))) for i in range(E)]; m.poly(p, '鏡'); m.tube(p+[p[0]], 0.009, 5, '木_中茶', cap=False)
    return b
def dresser_lace():
    def top(m, h):
        n = 14; x0, x1 = -0.5, 0.5
        m.box(x0, x1, -0.27, 0.22, h, h+0.004, '布_白'); 
        for i in range(n): a, b_ = x0+(x1-x0)*i/n, x0+(x1-x0)*(i+1)/n; m.poly([(a, -0.274, h), (a, -0.276, h-0.08), ((a+b_)/2, -0.277, h-0.13), (b_, -0.276, h-0.08), (b_, -0.274, h)], '布_白')
        vase(m, 0.22, 0.02, h, 1.0, '陶器_白', '花_青紫', 4); m.box(-0.36, -0.12, -0.06, 0.06, h, h+0.10, '木_中茶')
    return cabinet(0.94, 0.48, 0.92, '木_濃茶', 2, 1, top)
def wall_clock_cabinet():
    """図6: 飾り棚つき壁時計 (原点=壁・下端)"""
    def b(m):
        w = 0.17; wd = '木_中茶'
        for x in (-w, w-0.018): m.box(x, x+0.018, -0.13, 0, 0, 0.80, wd, 0.5)
        for z in (0, 0.36, 0.78): m.box(-w, w, -0.13, 0, z, z+0.018, wd, 0.6)
        m.box(-w, w, -0.012, 0, 0, 0.80, wd, 0.3); m.box(-w+0.018, w-0.018, -0.10, -0.012, 0.378, 0.78, wd, 0.7); m.extrude([[(-w-0.02, 0.80), (w+0.02, 0.80), (w*0.5, 0.86), (0, 0.89), (-w*0.5, 0.86)]], wd, Fr((0, 0, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0)), 0.0, 0.14, 0.5)
        M = TR(0, -0.10, 0.58) @ Matrix.Rotation(math.pi/2, 4, 'X'); m.lathe([(0.12, 0), (0.125, 0.008), (0.0001, 0.009)], 24, M, '紙', 0.5, False); m.lathe([(0.118, 0.006), (0.135, 0.006), (0.135, 0.016), (0.118, 0.016)], 24, M, '金物_真鍮')
        m.box(-0.004, 0.004, -0.118, -0.114, 0.57, 0.665, '金物_黒'); m.beam((0, -0.119, 0.58), (0.055, -0.119, 0.615), 0.004, 0.008, '金物_黒', (0, 0, 1))
        for x, mt in ((-0.09, '陶器_青'), (0.0, '陶器_白'), (0.09, '花_白黄')): m.lathe([(0.02, 0), (0.035, 0.03), (0.03, 0.09), (0.012, 0.13)], 10, TR(x, -0.07, 0.018), mt)
    return b
# ------------------------------------------------ ベッド
def bed(w, l=2.0, wood='木_濃茶', cover='布_キルト', sheet='布_桃', lace=True, foot=0.80, head=1.18, pillows=1):
    """頭側=+Y"""
    def b(m):
        W, L = w/2, l/2
        for x in (-W-0.03, W+0.03):
            for y, h in ((L, head), (-L, foot)):
                m.box(x-0.035, x+0.035, y-0.035, y+0.035, 0, h, wood, 0.5); m.lathe([(0.03, 0), (0.045, 0.015), (0.02, 0.03), (0.042, 0.06), (0.03, 0.09), (0.008, 0.115)], 10, TR(x, y, h), wood, 0.7)
        for y, h in ((L, head), (-L, foot)):
            m.box(-W, W, y-0.02, y+0.02, h-0.13, h-0.03, wood, 0.6); m.box(-W, W, y-0.02, y+0.02, 0.26, 0.42, wood, 0.6); n = max(3, int(w/0.24))
            for i in range(n): x = -W+w*(i+0.5)/n; m.box(x-0.07, x+0.07, y-0.009, y+0.009, 0.42, h-0.13, wood, 0.4+0.3*(i % 2))
        for x in (-W-0.03, W+0.0): m.box(x, x+0.03, -L, L, 0.24, 0.40, wood, 0.5)
        soft(m, -W+0.01, W-0.01, -L+0.03, L-0.03, 0.30, 0.56, 0.06, '布_白')
        # 掛布: 幅方向に垂れる. 図6のように頭側を折り返し
        def drape(y0, y1, top, side, mat, ny=14, amp=0.012, sc=1.0, out=0.0):
            prof = []; r = 0.07; B = 0.055+out
            for z in (side, (side+top)/2): prof.append((-W-B, z))
            for i in range(5): a = math.pi/2*i/4; prof.append((-W-B+r-r*math.cos(a), top-r+r*math.sin(a)))
            nt = 10
            for i in range(1, nt): prof.append((-W-B+r+(2*W+2*B-2*r)*i/nt, top))
            prof += [(-x, z) for x, z in prof[6::-1]]
            V, F, U = [], [], []; g = random.Random(7); ph = [g.uniform(0, 6) for _ in range(6)]; s = 0; ss = [0]
            for i in range(1, len(prof)): s += math.hypot(prof[i][0]-prof[i-1][0], prof[i][1]-prof[i-1][1]); ss.append(s)
            for j in range(ny+1):
                y = y0+(y1-y0)*j/ny
                for i, (x, z) in enumerate(prof):
                    e = amp*(math.sin(y*7+ph[0]+x*4)+0.6*math.sin(x*9+ph[1]+y*3)); sd = 1 if abs(x) > W else 0
                    V.append((x+(0.02*math.sin(y*13+ph[2])*sd*(top-z)*3 if sd else 0), y, z+(e if not sd else 0)+0.02*math.exp(-(x/W)**2*1.5)))
            n = len(prof)
            for j in range(ny):
                for i in range(n-1): F.append([j*n+i, j*n+i+1, (j+1)*n+i+1, (j+1)*n+i]); U.append([(ss[i], y0+(y1-y0)*j/ny), (ss[i+1], y0+(y1-y0)*j/ny), (ss[i+1], y0+(y1-y0)*(j+1)/ny), (ss[i], y0+(y1-y0)*(j+1)/ny)])
            m.add(V, F, mat, 0.5, U, True)
        drape(-L+0.05, L-0.62, 0.62, 0.26, cover); drape(L-0.98, L-0.60, 0.640, 0.32, sheet, 6, out=0.014)
        if lace:
            k = 18
            for i in range(k):
                a, c = -W-0.03+(2*W+0.06)*i/k, -W-0.03+(2*W+0.06)*(i+1)/k; z = 0.655; m.poly([(a, L-0.975, z), ((a+c)/2, L-1.055, z-0.004), (c, L-0.975, z)], '布_白')
        n = pillows; pw = min(0.72, (w-0.1)/n)
        for i in range(n):
            x = -W+w*(i+0.5)/n; M = TR(x, L-0.30, 0.68) @ Matrix.Rotation(math.radians(20), 4, 'X'); soft(m, -pw/2, pw/2, -0.21, 0.21, -0.09, 0.09, 0.085, '布_枕', 3, 0.55, M=M)
            q = []; N = 40
            for j in range(N): a = 2*math.pi*j/N; ex = 0.55; u = math.copysign(abs(math.cos(a))**ex, math.cos(a)); v = math.copysign(abs(math.sin(a))**ex, math.sin(a)); q.append((u, v))
            V, F = [], []
            for j, (u, v) in enumerate(q): V.append(M @ Vector((u*pw/2*0.93, v*0.21*0.92, 0))); V.append(M @ Vector((u*(pw/2+0.045), v*(0.21+0.045), 0.012*(-1)**j)))
            for j in range(N): a, c = 2*j, 2*((j+1) % N); F.append([a, a+1, c+1, c])
            m.add(V, F, '布_白', 0.5, smooth=True)
    return b
# ------------------------------------------------ 灯り
def pendant_marnie(up=0.56):
    """図6の吊りランプ (原点=天井 → 揺らすときは回転するだけ. 笠の中心 = -1.05-up)"""
    def b(m):
        k = -up; Z = TR(0, 0, k); m.lathe([(0.05, -0.03), (0.06, 0)], 12, Matrix(), '金物_真鍮')
        for i in range(3): a = 2*math.pi*i/3; m.beam((0, 0, k-0.06), (0.11*math.cos(a), 0.11*math.sin(a), k-0.72), 0.006, 0.006, '金物_黒')
        m.cyl((0, 0, 0), (0, 0, k-0.08), 0.006, 0.006, 6, '金物_黒')
        m.lathe([(0.21, -0.86), (0.18, -0.80), (0.11, -0.74), (0.085, -0.70)], 32, Z, '布_緑', 0.6, True, False); m.lathe([(0.212, -0.90), (0.215, -0.86), (0.205, -0.85)], 32, Z, '金物_真鍮', None, True, False)
        n = 44; V, F = [], []
        for z in (-1.13, -0.90):
            for i in range(2*n): a = math.pi*i/n; r = 0.205+(0.010 if i % 2 else 0); V.append((r*math.cos(a), r*math.sin(a), k+z))
        for i in range(2*n): j = (i+1) % (2*n); F.append([i, j, 2*n+j, 2*n+i])
        m.add(V, F, 'ランプシェード_縞', 0.5)
        for i in range(0, 2*n): m.r[-(i+1)] = 0.25 if (i//2) % 2 else 0.75
        m.lathe([(0.208, -1.15), (0.217, -1.14), (0.208, -1.125)], 32, Z, '布_緑', 0.6, True, False); m.ball((0, 0, k-0.98), 0.045, '電球', 10, 8); m.cyl((0, 0, k-0.93), (0, 0, k-0.74), 0.012, 0.012, 6, '金物_真鍮')
    return b
def pendant(style=0, drop=0.7):
    """0=乳白硝子の笠 1=シャンデリア(6灯) 2=小さな笠"""
    def b(m):
        m.lathe([(0.05, -0.025), (0.065, 0)], 12, Matrix(), '金物_真鍮')
        if style == 1:
            m.cyl((0, 0, 0), (0, 0, -drop), 0.009, 0.009, 6, '金物_真鍮'); m.lathe([(0.0001, -drop-0.18), (0.03, -drop-0.14), (0.055, -drop-0.05), (0.03, -drop+0.02), (0.045, -drop+0.08), (0.012, -drop+0.12)], 12, Matrix(), '金物_真鍮')
            for i in range(6):
                a = 2*math.pi*i/6; c, s = math.cos(a), math.sin(a); m.tube([(0.04*c, 0.04*s, -drop-0.05), (0.18*c, 0.18*s, -drop-0.14), (0.33*c, 0.33*s, -drop-0.11), (0.38*c, 0.38*s, -drop-0.02)], 0.010, 6, '金物_真鍮')
                m.lathe([(0.018, 0), (0.045, 0.012), (0.012, 0.02), (0.012, 0.05)], 10, TR(0.38*c, 0.38*s, -drop-0.02), '金物_真鍮'); m.lathe([(0.03, 0), (0.055, 0.04), (0.05, 0.09), (0.062, 0.115)], 12, TR(0.38*c, 0.38*s, -drop+0.02), '乳白硝子', None, True, False)
        elif style == 0:
            m.cyl((0, 0, 0), (0, 0, -drop), 0.006, 0.006, 6, '金物_真鍮'); m.lathe([(0.05, -drop), (0.06, -drop-0.03), (0.13, -drop-0.05), (0.185, -drop-0.10), (0.175, -drop-0.17), (0.10, -drop-0.22), (0.0001, -drop-0.235)], 20, Matrix(), '乳白硝子', None, True, False)
        else: m.cyl((0, 0, 0), (0, 0, -drop), 0.005, 0.005, 6, '金物_黒'); m.lathe([(0.17, -drop-0.12), (0.06, -drop-0.02), (0.03, -drop)], 18, Matrix(), '布_緑', None, True, False); m.ball((0, 0, -drop-0.09), 0.04, '電球', 10, 8)
    return b
def table_lamp(h=0.46, shade='ランプシェード', base='金物_真鍮'):
    def b(m):
        m.lathe([(0.07, 0), (0.07, 0.012), (0.02, 0.03), (0.03, h*0.25), (0.012, h*0.45), (0.010, h*0.62)], 12, Matrix(), base); m.lathe([(0.12, h*0.55), (0.075, h)], 24, Matrix(), shade, 0.5, True, False); m.ball((0, 0, h*0.72), 0.03, '電球', 8, 6)
    return b
def floor_lamp():
    def b(m): m.lathe([(0.16, 0), (0.16, 0.02), (0.03, 0.05), (0.016, 0.12), (0.022, 0.75), (0.013, 1.38)], 14, Matrix(), '金物_真鍮'); m.lathe([(0.23, 1.32), (0.13, 1.62)], 24, Matrix(), 'ランプシェード', 0.5, True, False); m.ball((0, 0, 1.44), 0.035, '電球', 8, 6)
    return b
def lantern():
    """玄関ポーチの吊りランタン (原点=上端)"""
    def b(m):
        k = '金物_黒'; m.cyl((0, 0, 0), (0, 0, -0.28), 0.007, 0.007, 6, k); m.lathe([(0.115, -0.38), (0.10, -0.36), (0.02, -0.28)], 6, Matrix(), k, None, False); m.lathe([(0.02, -0.66), (0.085, -0.62), (0.085, -0.60)], 6, Matrix(), k, None, False)
        for i in range(6): a = 2*math.pi*i/6; c, s = math.cos(a), math.sin(a); m.beam((0.08*c, 0.08*s, -0.61), (0.10*c, 0.10*s, -0.37), 0.01, 0.01, k)
        m.lathe([(0.078, -0.60), (0.096, -0.38)], 6, Matrix(), '乳白硝子', None, False, False)
    return b
# ------------------------------------------------ 小物
def frame(w, h, pic=0, wood='金物_金'):
    """額縁 (原点=中心・壁面)"""
    def b(m):
        f = Fr((0, 0, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0)); k = 0.05
        m.fbox(f, -w/2, w/2, h/2-k, h/2, 0, 0.035, wood, 0.5); m.fbox(f, -w/2, w/2, -h/2, -h/2+k, 0, 0.035, wood, 0.5); m.fbox(f, -w/2, -w/2+k, -h/2+k, h/2-k, 0, 0.034, wood, 0.5); m.fbox(f, w/2-k, w/2, -h/2+k, h/2-k, 0, 0.034, wood, 0.5)
        u, v = (pic % 2)*0.5, (pic//2)*0.5; m.poly([f.P(-w/2+k, -h/2+k, 0.015), f.P(w/2-k, -h/2+k, 0.015), f.P(w/2-k, h/2-k, 0.015), f.P(-w/2+k, h/2-k, 0.015)], '絵画', 0.5, [(u+0.01, v+0.01), (u+0.49, v+0.01), (u+0.49, v+0.49), (u+0.01, v+0.49)])
    return b
def oval(w, h, ring_mat='陶器_白', inner='鏡'):
    """図6: 楕円の飾り皿/鏡 (原点=中心・壁面)"""
    def b(m):
        N = 28; el = lambda k, y: [(w/2*k*math.cos(2*math.pi*i/N), -y, h/2*k*math.sin(2*math.pi*i/N)) for i in range(N)]; R = [el(1.0, 0), el(1.02, 0.02), el(0.95, 0.035), el(0.70, 0.028), el(0.62, 0.015)]; V = [p for r in R for p in r]; F = []
        for k in range(4): F += [[k*N+i, k*N+(i+1) % N, (k+1)*N+(i+1) % N, (k+1)*N+i] for i in range(N)]
        m.add(V, F, ring_mat, 0.5, smooth=True); m.poly(el(0.62, 0.016), inner, 0.5)
    return b
def tea_set():
    def b(m):
        m.lathe([(0.15, 0), (0.17, 0.012), (0.165, 0.016)], 24, Matrix(), '金物_真鍮'); m.lathe([(0.035, 0), (0.07, 0.03), (0.075, 0.07), (0.05, 0.11), (0.03, 0.12), (0.012, 0.135), (0.014, 0.15)], 14, TR(0, 0.03, 0.014), '陶器_青', 0.8)
        m.tube([(0.065, 0.03, 0.05), (0.11, 0.03, 0.08), (0.125, 0.03, 0.12)], [0.016, 0.011, 0.008], 6, '陶器_青', 0.8); m.tube([(-0.055, 0.03, 0.11), (-0.11, 0.03, 0.10), (-0.105, 0.03, 0.05), (-0.065, 0.03, 0.04)], 0.007, 6, '陶器_青', 0.8)
        for x, y in ((-0.06, -0.08), (0.08, -0.07)): m.lathe([(0.055, 0.014), (0.06, 0.02)], 14, TR(x, y), '陶器_白', 0.5); m.lathe([(0.018, 0.02), (0.035, 0.04), (0.038, 0.065)], 14, TR(x, y), '陶器_青', 0.9)
    return b
def plant(h=1.1, pot='陶器_青', seed=3):
    def b(m):
        m.lathe([(0.12, 0), (0.17, 0.05), (0.19, 0.26), (0.21, 0.28), (0.19, 0.29)], 16, Matrix(), pot, 0.7); r = random.Random(seed)
        for i in range(26):
            a = r.uniform(0, 6.28); L = h*r.uniform(0.5, 0.95); lean = r.uniform(0.15, 0.75); p0 = Vector((0.05*math.cos(a), 0.05*math.sin(a), 0.27)); d = Vector((math.cos(a), math.sin(a), 0)); w = Vector((-d.y, d.x, 0)); P = []
            for k in range(6): t = k/5; P.append((p0+d*(lean*L*t**1.5)+Vector((0, 0, L*(t-0.38*lean*t*t)))-Vector((0, 0, 0.27*lean*t**3)), 0.045*math.sin(math.pi*min(1, 0.12+0.88*t))**0.8*(1 if k < 5 else 0)))
            for k in range(5): (q0, w0), (q1, w1) = P[k], P[k+1]; m.add([q0-w*w0, q0+w*w0, q1+w*w1, q1-w*w1], [[0, 1, 2, 3]], '葉_室内', r.random(), smooth=True)
    return b
def rug(w, l, mat):
    def b(m): m.box(-w/2, w/2, -l/2, l/2, 0, 0.010, mat, 0.5, 'c+ c-'); m.poly([(-w/2, -l/2, 0.010), (w/2, -l/2, 0.010), (w/2, l/2, 0.010), (-w/2, l/2, 0.010)], mat, 0.5, [(0, 0), (1, 0), (1, 1), (0, 1)])
    return b
def basin():
    """洗面台"""
    def b(m):
        m.box(-0.9, 0.9, -0.28, 0.28, 0.08, 0.80, '木_白', 0.5); m.box(-0.93, 0.93, -0.31, 0.28, 0.80, 0.84, '大理石')
        for i in range(4): x = -0.9+0.45*i; m.box(x+0.02, x+0.43, -0.296, -0.28, 0.12, 0.76, '木_白', 0.8); m.ball((x+(0.39 if i % 2 == 0 else 0.06), -0.305, 0.45), 0.014, '金物_真鍮', 8, 5)
        for x in (-0.45, 0.45):
            m.lathe([(0.20, 0.845), (0.215, 0.85), (0.20, 0.855), (0.15, 0.848), (0.0001, 0.846)], 24, TR(x, -0.04), '陶器_白'); m.tube([(x, 0.2, 0.84), (x, 0.2, 0.98), (x, 0.14, 1.01), (x, 0.07, 0.98)], 0.012, 8, '金物_真鍮')
            for d in (-0.1, 0.1): m.cyl((x+d, 0.2, 0.84), (x+d, 0.2, 0.89), 0.012, 0.012, 8, '金物_真鍮'); m.ball((x+d, 0.2, 0.90), 0.022, '陶器_白', 8, 6)
    return b
def toilet():
    def b(m): m.lathe([(0.11, 0), (0.12, 0.05), (0.10, 0.18), (0.18, 0.36), (0.20, 0.40), (0.19, 0.42)], 18, TR(0, -0.12) @ Matrix.Diagonal((1, 1.25, 1, 1)), '陶器_白'); m.lathe([(0.205, 0.42), (0.21, 0.435), (0.13, 0.44)], 18, TR(0, -0.12) @ Matrix.Diagonal((1, 1.25, 1, 1)), '木_中茶'); soft(m, -0.22, 0.22, 0.18, 0.36, 0.42, 0.82, 0.03, '陶器_白'); m.cyl((0, 0.28, 0.82), (0, 0.28, 0.835), 0.02, 0.02, 8, '金物_真鍮')
    return b
def bathtub():
    def b(m):
        n = 32; R = [(0.62, 0.30, 0.16), (0.80, 0.38, 0.45), (0.86, 0.42, 0.60), (0.84, 0.40, 0.61), (0.78, 0.35, 0.45), (0.60, 0.26, 0.22)]; V, F = [], []
        for a, b_, z in R:
            for i in range(n): t = 2*math.pi*i/n; c, s = math.cos(t), math.sin(t); V.append((a*math.copysign(abs(c)**0.75, c), b_*math.copysign(abs(s)**0.75, s), z))
        for k in range(len(R)-1): F += [[k*n+i, k*n+(i+1) % n, (k+1)*n+(i+1) % n, (k+1)*n+i] for i in range(n)]
        F.append([(len(R)-1)*n+i for i in range(n)]); F.append([i for i in range(n)][::-1]); m.add(V, F, '陶器_白', 0.5, smooth=True)
        for x in (-0.5, 0.5):
            for y in (-0.22, 0.22): m.lathe([(0.03, 0), (0.045, 0.06), (0.02, 0.18)], 8, TR(x, y), '金物_真鍮')
    return b
def grandfather_clock():
    def b(m):
        w = '木_中茶'; m.box(-0.26, 0.26, -0.17, 0.17, 0, 0.42, w, 0.5); m.box(-0.29, 0.29, -0.20, 0.17, 0.42, 0.46, w, 0.7); m.box(-0.19, -0.13, -0.13, 0.13, 0.46, 1.52, w, 0.5); m.box(0.13, 0.19, -0.13, 0.13, 0.46, 1.52, w, 0.5); m.box(-0.19, 0.19, 0.11, 0.13, 0.46, 1.52, w, 0.3); m.box(-0.13, 0.13, -0.13, -0.11, 0.46, 0.56, w, 0.6); m.box(-0.13, 0.13, -0.13, -0.11, 1.44, 1.52, w, 0.6)
        m.poly([(-0.13, -0.12, 0.56), (0.13, -0.12, 0.56), (0.13, -0.12, 1.44), (-0.13, -0.12, 1.44)], '硝子'); m.box(-0.28, 0.28, -0.19, 0.17, 1.52, 1.56, w, 0.7); m.box(-0.25, 0.25, -0.16, 0.16, 1.56, 2.04, w, 0.5); m.box(-0.30, 0.30, -0.20, 0.17, 2.04, 2.09, w, 0.7)
        m.extrude([[(-0.27, 2.09), (0.27, 2.09), (0.12, 2.21), (0, 2.26), (-0.12, 2.21)]], w, Fr((0, 0, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0)), -0.05, 0.16, 0.6); M = TR(0, -0.16, 1.80) @ Matrix.Rotation(math.pi/2, 4, 'X'); m.lathe([(0.17, 0), (0.175, 0.01), (0.0001, 0.011)], 28, M, '紙', 0.5, False); m.lathe([(0.165, 0.008), (0.19, 0.008), (0.19, 0.02), (0.165, 0.02)], 28, M, '金物_真鍮')
    return b
def crate(w, d, h, mat='木_明'):
    def b(m):
        for z in [0.01+i*(h-0.02)/max(1, round(h/0.13)) for i in range(max(1, round(h/0.13)))]:
            e = (h-0.02)/max(1, round(h/0.13))-0.01
            m.box(-w/2, w/2, -d/2, -d/2+0.015, z, z+e, mat); m.box(-w/2, w/2, d/2-0.015, d/2, z, z+e, mat); m.box(-w/2, -w/2+0.015, -d/2+0.015, d/2-0.015, z, z+e, mat); m.box(w/2-0.015, w/2, -d/2+0.015, d/2-0.015, z, z+e, mat)
        m.box(-w/2, w/2, -d/2, d/2, h-0.012, h, mat)
        for x in (-w/2-0.012, w/2-0.03):
            for y in (-d/2-0.012, d/2-0.03): m.box(x, x+0.042, y, y+0.042, 0, h, mat, 0.2)
    return b
def stove():
    """かまど型レンジ"""
    def b(m):
        k = '金物_黒'; m.box(-0.7, 0.7, -0.33, 0.33, 0.10, 0.82, k, 0.5); m.box(-0.74, 0.74, -0.37, 0.35, 0.82, 0.86, k, 0.8)
        for x in (-0.45, 0.0, 0.45): m.box(x-0.19, x+0.19, -0.35, -0.33, 0.20, 0.74, k, 0.9); m.box(x-0.12, x+0.12, -0.375, -0.36, 0.66, 0.68, '金物_真鍮')
        for x in (-0.6, 0.6):
            for y in (-0.25, 0.25): m.lathe([(0.03, 0), (0.045, 0.10)], 8, TR(x, y), k)
        for x in (-0.42, 0.0, 0.42): m.lathe([(0.12, 0.86), (0.12, 0.868)], 16, TR(x, -0.05), k, 0.2)
        m.lathe([(0.10, 0.87), (0.13, 0.90), (0.13, 1.0), (0.11, 1.01), (0.03, 1.03), (0.02, 1.05)], 16, TR(-0.42, -0.05), '金物_真鍮'); m.cyl((0.45, 0.22, 0.86), (0.45, 0.22, 3.3), 0.08, 0.08, 12, k)
    return b
