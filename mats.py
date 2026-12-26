"""マテリアル定義 (EEVEE / Cycles 両対応)"""
from common import *

def paint(g, col, vec=None, amt=0.16, s1=0.9, s2=7.0, hue=0.012):
    """水彩/ガッシュ風の色むら"""
    if vec is None: vec = g.coord()
    a = g.noise(vec, s1, 3, 0.55); b = g.noise(vec, s2, 4, 0.6, 0.4)
    v = g.math('ADD', g.rng(a, 0.3, 0.7, 1-amt, 1+amt), g.rng(b, 0.3, 0.7, -amt*0.6, amt*0.6))
    h = g.rng(g.noise(vec, s1*1.7, 2), 0.3, 0.7, 0.5-hue, 0.5+hue)
    return g.hsv(col, h, 1.0, v)
def grime(g, col, dark, vec=None, scale=0.7, lo=0.5, hi=0.75, amt=0.7):
    if vec is None: vec = g.coord()
    return g.mix(g.math('MULTIPLY', g.rng(g.noise(vec, scale, 6, 0.65), lo, hi), amt), col, dark)

def simple(name, col, rough=0.7, amt=0.1, var=None, spec=0.3, metal=0.0, bump=0.0, bs=30):
    @mat_def(name)
    def f(g):
        c = col
        if var: c = g.mix(g.rnd(), col, var)
        c = paint(g, c, amt=amt)
        n = g.bump(g.noise(g.coord(), bs, 4), bump, 0.01) if bump else None
        g.out(g.bsdf(c, rough, n, metal, spec))
    return f

@mat_def('羽目板_黄')
def _(g):
    v = g.coord(); r = g.rnd()
    c = g.ramp(r, [(0, C(216,196,146)), (0.45, C(227,208,160)), (0.8, C(210,187,132)), (1, C(196,172,122))])
    st = g.noise(g.mapping(v, (0.8, 0.8, 26)), 2.2, 4, 0.6)
    c = g.mix(g.rng(st, 0.52, 0.72, 0, 0.45), c, C(186,152,98))
    c = grime(g, c, C(178,150,104), v, 0.55, 0.52, 0.8, 0.55)
    c = paint(g, c, v, 0.08, 1.1, 9)
    g.out(g.bsdf(c, 0.72, g.bump(st, 0.15, 0.01), spec=0.25))

@mat_def('漆喰_黄土')
def _(g):
    v = g.coord()
    c = paint(g, C(174,153,110), v, 0.13, 0.7, 4)
    c = grime(g, c, C(140,116,78), v, 0.45, 0.48, 0.78, 0.6)
    st = g.noise(g.mapping(v, (3, 3, 0.35)), 1.6, 4, 0.6)
    c = g.mix(g.rng(st, 0.58, 0.78, 0, 0.35), c, C(150,124,88))
    z = g.sep(v)[2]
    c = g.mix(g.math('MULTIPLY', g.rng(z, 1.4, 0.5), 0.35), c, C(120,112,74))
    g.out(g.bsdf(c, 0.85, g.bump(g.noise(v, 45, 5, 0.6), 0.18, 0.01), spec=0.2))

@mat_def('切石')
def _(g):
    v = g.coord(); r = g.rnd()
    c = g.ramp(r, [(0, C(98,90,68)), (0.3, C(120,110,82)), (0.55, C(108,99,76)), (0.78, C(134,124,94)), (1, C(104,102,86))])
    c = paint(g, c, v, 0.15, 1.6, 11, 0.02)
    m = g.math('MULTIPLY', g.rng(g.sep(v)[2], 3.2, 0.4), g.rng(g.noise(v, 0.9, 5, 0.65), 0.42, 0.62))
    c = g.mix(g.math('MULTIPLY', m, 0.55), c, C(86,96,58))
    n = g.bump(g.noise(v, 9, 6, 0.62), 0.45, 0.025)
    g.out(g.bsdf(c, 0.88, n, spec=0.2))
@mat_def('目地')
def _(g): g.out(g.bsdf(paint(g, C(88,78,64), amt=0.15), 0.95, spec=0.1))
@mat_def('腰石')
def _(g):
    v = g.coord()
    c = g.mix(g.rnd(), C(158,150,130), C(134,128,112)); c = paint(g, c, v, 0.14, 1.5, 9)
    m = g.math('MULTIPLY', g.rng(g.sep(v)[2], 0.7, 0.0), g.rng(g.noise(v, 1.2, 5), 0.4, 0.6))
    c = g.mix(g.math('MULTIPLY', m, 0.6), c, C(92,102,62))
    g.out(g.bsdf(c, 0.9, g.bump(g.noise(v, 14, 5), 0.35, 0.02), spec=0.2))
@mat_def('石段')
def _(g):
    v = g.coord(); c = paint(g, g.mix(g.rnd(), C(168,162,148), C(146,140,128)), v, 0.12, 1.3, 10)
    c = g.mix(g.rng(g.noise(v, 1.4, 5), 0.55, 0.75, 0, 0.45), c, C(112,116,84))
    g.out(g.bsdf(c, 0.88, g.bump(g.noise(v, 18, 5), 0.3, 0.015), spec=0.2))

def shingle(name, stops, moss, moss_amt, zlo, zhi):
    @mat_def(name)
    def f(g):
        v = g.coord(); r = g.rnd()
        c = g.ramp(r, stops)
        c = paint(g, c, v, 0.14, 0.8, 8, 0.012)
        z = g.rng(g.sep(v)[2], zlo, zhi, 1.0, 0.25)
        mm = g.math('MULTIPLY', g.rng(g.noise(g.mapping(v, (0.6, 1, 1)), 0.75, 6, 0.65), 0.46, 0.68), z)
        mm = g.math('MULTIPLY', mm, g.rng(g.white(g.math('MULTIPLY', r, 91.7)), 0, 1, 0.35, 1.0))
        c = g.mix(g.math('MULTIPLY', mm, moss_amt), c, moss)
        g.out(g.bsdf(c, 0.82, g.bump(g.noise(g.mapping(v, (14, 14, 3)), 3, 4), 0.25, 0.01), spec=0.25))
    return f
shingle('屋根_赤茶', [(0, C(98,66,49)), (0.35, C(111,77,56)), (0.7, C(104,71,53)), (0.9, C(124,93,68)), (1, C(90,60,47))], C(144,126,70), 0.72, 9.0, 13.5)
shingle('屋根_赤茶低', [(0, C(104,66,50)), (0.35, C(118,79,58)), (0.7, C(110,72,55)), (0.9, C(130,94,70)), (1, C(94,60,48))], C(160,122,62), 0.6, 2.5, 6.5)
shingle('屋根_濃茶', [(0, C(74,58,58)), (0.4, C(92,72,70)), (0.75, C(82,66,68)), (0.92, C(112,88,82)), (1, C(66,54,60))], C(104,98,66), 0.45, 8.0, 14.5)
simple('屋根下地', C(58,42,36), 0.95, 0.1)
simple('棟包み', C(140,84,64), 0.7, 0.16, C(118,70,56))
simple('棟包み濃', C(98,74,68), 0.7, 0.16, C(80,62,60))
simple('軒裏', C(136,118,84), 0.8, 0.12, C(120,102,72))
simple('幕板', C(164,142,100), 0.8, 0.12)

@mat_def('木部_クリーム')
def _(g):
    v = g.coord(); c = g.mix(g.rnd(), C(236,220,178), C(222,202,158))
    c = grime(g, c, C(176,150,104), v, 1.6, 0.55, 0.78, 0.6)
    g.out(g.bsdf(paint(g, c, v, 0.07, 1.5, 12), 0.65, spec=0.3))
@mat_def('窓枠_水色')
def _(g):
    v = g.coord(); c = g.mix(g.rnd(), C(124,170,172), C(104,150,158))
    c = grime(g, c, C(168,190,176), v, 3.0, 0.55, 0.72, 0.5)
    c = grime(g, c, C(82,112,110), v, 1.2, 0.58, 0.8, 0.5)
    g.out(g.bsdf(paint(g, c, v, 0.08, 2, 14), 0.6, spec=0.3))
simple('建具_青', C(58,112,152), 0.5, 0.08, C(50,98,142), 0.4)
simple('建具_青濃', C(42,84,132), 0.5, 0.08, C(48,92,140), 0.4)
simple('建具_茶', C(98,64,44), 0.5, 0.12, C(84,54,38), 0.4)
simple('窓枠_茶', C(134,88,60), 0.6, 0.12, C(116,74,50))
simple('木部_白茶', C(206,190,156), 0.7, 0.1, C(188,172,138))

@mat_def('煉瓦')
def _(g):
    v = g.coord()
    n = g.node('ShaderNodeTexBrick'); g.put(g.mapping(v, (1, 1, 1), (math.radians(90), 0, 0)), n.inputs['Vector'])
    n.inputs['Scale'].default_value = 1.0; n.inputs['Brick Width'].default_value = 0.22; n.inputs['Row Height'].default_value = 0.075
    n.inputs['Mortar Size'].default_value = 0.008
    n.inputs['Color1'].default_value = C(196,132,72); n.inputs['Color2'].default_value = C(160,96,56); n.inputs['Mortar'].default_value = C(150,130,104)
    c = paint(g, n.outputs['Color'], v, 0.16, 1.5, 9, 0.02)
    g.out(g.bsdf(c, 0.88, g.bump(n.outputs['Fac'], -0.4, 0.01), spec=0.2))
simple('煙突石', C(206,194,160), 0.85, 0.16, C(184,170,136), 0.2, 0, 0.25, 14)
@mat_def('金物_金')
def _(g):
    v = g.coord(); c = g.mix(g.rng(g.noise(v, 7, 4), 0.45, 0.7), C(198,150,66), C(92,66,38))
    g.out(g.bsdf(c, 0.42, metal=0.75))
simple('金物_飾り', C(120,76,56), 0.45, 0.15, C(98,62,50), 0.4, 0.35)
simple('金物_黒', C(46,42,40), 0.45, 0.1, None, 0.4, 0.5)
simple('金物_真鍮', C(196,158,84), 0.32, 0.06, None, 0.5, 0.9)

# ---- 硝子: 透過 + 映り込み
@mat_def('硝子')
def _(g):
    fr = g.node('ShaderNodeFresnel'); fr.inputs['IOR'].default_value = 1.5
    f = g.math('ADD', g.math('MULTIPLY', fr.outputs[0], 1.0), 0.03, clamp=True)
    gl = g.node('ShaderNodeBsdfGlossy'); g.put(C(225, 235, 240), gl.inputs[0]); gl.inputs['Roughness'].default_value = 0.03
    g.put(g.bump(g.noise(g.coord(), 2.2, 2), 0.06, 0.02), gl.inputs['Normal'])
    for tgt, tc in (('CYCLES', C(214, 226, 222)), ('EEVEE', (1, 1, 1, 1))): o = g.out(g.shmix(f, g.transp(tc), gl.outputs[0])); o.target = tgt; o.label = tgt+' 用'          # EEVEE は色つき透明だと粒状になるので白
simple('出窓座', C(120, 84, 58), 0.5, 0.12, C(104, 72, 50), 0.4)
simple('室内扉', C(150, 116, 76), 0.45, 0.10, C(136, 104, 66), 0.4)
