"""敷地・地形・水のマテリアル"""
from common import *
from mats import paint, grime, simple
import ctrl
val = ctrl.val

# ---- 遠くほど空の色に溶ける (空気遠近). 値は HAZE で一括調整
HAZE = {'D': 5200.0, 'max': 0.86, '昼': (C(200, 214, 210), 0.95), '夕': (C(160, 170, 164), 0.62), '夜': (C(44, 98, 138), 0.55)}
_h = {}
def haze(g, sh):
    if 'g' not in _h:
        ng = bpy.data.node_groups.new('空気遠近', 'ShaderNodeTree'); _h['g'] = ng
        ng.interface.new_socket('シェーダー', in_out='INPUT', socket_type='NodeSocketShader'); ng.interface.new_socket('シェーダー', in_out='OUTPUT', socket_type='NodeSocketShader')
        t = NT(ng); i = ng.nodes.new('NodeGroupInput'); o = ng.nodes.new('NodeGroupOutput')
        d = t.node('ShaderNodeCameraData').outputs['View Distance']; D = t.value(HAZE['D'], '霞む距離'); mx = t.value(HAZE['max'], '最大の濃さ')
        f = t.math('MULTIPLY', t.math('SUBTRACT', 1.0, t.math('EXPONENT', t.math('DIVIDE', t.math('MAXIMUM', t.math('SUBTRACT', d, 90.0), 0.0), t.math('MULTIPLY', D, -1.0)))), mx)
        v = t.group(ctrl.group()); c = None
        for k in ('昼', '夕', '夜'):
            col, s = HAZE[k]; e = t.vmath('SCALE', tuple(x*s for x in col[:3]), scale=v.outputs[k]); c = e if c is None else t.vmath('ADD', c, e)
        ng.links.new(t.shmix(f, i.outputs[0], t.emit(c, 1.0)), o.inputs[0])
    n = g.group(_h['g']); g.put(sh, n.inputs[0]); return n.outputs[0]

def attrc(g, name):
    n = g.node('ShaderNodeAttribute'); n.attribute_type = 'GEOMETRY'; n.attribute_name = name
    s = g.node('ShaderNodeSeparateColor'); g.put(n.outputs['Color'], s.inputs[0]); return [s.outputs[0], s.outputs[1], s.outputs[2], n.outputs['Alpha']]

@mat_def('地形')
def _(g):
    p = g.pos(); rock, mud, sand, road = attrc(g, '塗分1'); wood, lawn, marsh, forest = attrc(g, '塗分2')
    big = g.noise(p, 0.035, 4, 0.6); mid = g.noise(p, 0.33, 4, 0.6); fine = g.noise(p, 2.6, 4, 0.65)
    c = g.ramp(big, [(0.30, C(70, 124, 54)), (0.48, C(96, 152, 64)), (0.62, C(128, 172, 80)), (0.75, C(84, 138, 60))])
    huge = g.noise(p, 0.0075, 4, 0.62); c = g.hsv(c, g.rng(huge, .32, .68, .515, .485), 1.0, g.rng(huge, .36, .66, .74, 1.12))
    lw = g.ramp(mid, [(0.30, C(100, 136, 58)), (0.50, C(126, 158, 70)), (0.68, C(158, 176, 92)), (0.8, C(172, 170, 102))]); c = g.mix(lawn, c, lw)
    ms = g.ramp(g.noise(p, 0.16, 4, 0.6), [(0.32, C(66, 88, 38)), (0.5, C(90, 122, 46)), (0.7, C(112, 142, 58))]); c = g.mix(marsh, c, ms)
    wd = g.ramp(mid, [(0.3, C(42, 66, 34)), (0.55, C(62, 90, 42)), (0.75, C(92, 104, 54))]); c = g.mix(wood, c, wd)
    cel = g.voro(p, 0.11, 'F1', 'Distance'); fc = g.ramp(cel, [(0.0, C(98, 130, 72)), (0.4, C(66, 100, 58)), (0.75, C(36, 62, 44))]); fc = g.mix(g.rng(g.noise(p, 0.012, 3), 0.4, 0.62), fc, g.hsv(fc, 0.47, 0.9, 1.25)); c = g.mix(forest, c, fc)
    edge = g.math('ADD', g.math('MULTIPLY', g.math('SUBTRACT', mid, 0.5), 0.9), g.math('MULTIPLY', g.math('SUBTRACT', fine, 0.5), 0.5))      # 境目を不規則に
    def soft(m, a=0.35, b=0.65): return g.rng(g.math('ADD', m, edge), a, b)
    sm = soft(sand); lv = g.math('SUBTRACT', g.sep(p)[2], g.math('ADD', -5.0, g.math('MULTIPLY', ctrl.val(g, '潮位'), 1.5))); wet = g.rng(g.math('ADD', lv, g.math('MULTIPLY', g.math('SUBTRACT', mid, .5), .5)), .10, .62, 1, 0)
    c = g.mix(sm, c, g.mix(g.math('MULTIPLY', wet, .85), g.ramp(mid, [(0.3, C(158, 144, 114)), (0.7, C(188, 174, 142))]), C(112, 101, 80)))
    mm = soft(mud, 0.42, 0.62); mc = g.ramp(g.noise(p, 0.7, 5, 0.6), [(0.3, C(74, 66, 54)), (0.55, C(102, 90, 72)), (0.75, C(126, 114, 88))]); c = g.mix(mm, c, mc)
    st = g.noise(g.mapping(p, (1.0, 1.0, 0.30)), 0.55, 6, 0.70); wp = g.vmath('ADD', p, g.vmath('SCALE', g.noise(p, .5, 2, out=1), scale=1.6)); cr = g.math('MINIMUM', g.voro(g.mapping(wp, (1.0, 1.0, 0.42)), 0.34, 'DISTANCE_TO_EDGE', 'Distance'), g.math('MULTIPLY', g.voro(g.mapping(wp, (1.2, 1.2, 0.8)), 1.05, 'DISTANCE_TO_EDGE', 'Distance'), 1.5))
    rk = g.ramp(st, [(0.26, C(52, 44, 36)), (0.42, C(92, 78, 58)), (0.54, C(138, 118, 84)), (0.66, C(108, 90, 66)), (0.80, C(66, 56, 44))]); rk = g.hsv(rk, .5, 1.0, g.math('MULTIPLY', g.rng(cr, 0.0, .11, .34, 1.0), g.rng(g.noise(p, 0.11, 3), .35, .65, .72, 1.18)))
    rk = g.mix(g.rng(g.noise(p, 0.30, 5, 0.65), 0.50, 0.60, 0, 0.80), rk, g.mix(mid, C(58, 88, 40), C(104, 130, 58))); rm = soft(rock); c = g.mix(rm, c, rk)
    rd = g.mix(g.rng(mid, 0.45, 0.7), C(158, 150, 134), C(128, 130, 104)); c = g.mix(soft(road, 0.4, 0.6), c, rd)
    c = g.hsv(c, 0.5, 1.0, g.rng(fine, 0.25, 0.75, 0.86, 1.14))
    h = g.math('ADD', g.math('MULTIPLY', g.math('ADD', st, g.rng(cr, 0, .16, -.9, 0)), rm), g.math('MULTIPLY', fine, 0.25)); n = g.bump(h, 0.6, 0.6); n2 = g.node('ShaderNodeBump'); g.put(g.math('MULTIPLY', forest, 0.8), n2.inputs['Strength']); g.put(6.0, n2.inputs['Distance']); g.put(g.math('SUBTRACT', 1.0, cel), n2.inputs['Height']); g.put(n, n2.inputs['Normal'])
    rough = g.fmix(mm, 0.92, g.rng(g.noise(p, 0.9, 3), 0.4, 0.65, 0.35, 0.8))
    g.out(haze(g, g.bsdf(c, rough, n2.outputs[0], spec=0.18)))

def stone(name, stops, moss=0.5, bs=8, bump=0.45, wet=True, hz=False):
    @mat_def(name)
    def f(g):
        v = g.coord(); c = paint(g, g.ramp(g.rnd(), stops), v, 0.16, 1.2, 9, 0.02); z = g.sep(g.pos())[2]
        m = g.math('MULTIPLY', g.rng(g.noise(v, 0.8, 6, 0.66), 0.47, 0.66), moss); c = g.mix(m, c, g.mix(g.noise(v, 3, 3), C(74, 90, 46), C(108, 118, 62)))
        if wet:
            w = g.rng(g.math('ADD', z, g.math('MULTIPLY', g.noise(v, 1.1, 4), 0.7)), -3.3, -2.7, 1.0, 0.0); c = g.mix(g.math('MULTIPLY', w, 0.72), c, C(52, 54, 40))
            rough = g.fmix(w, 0.9, 0.45)
        else: rough = 0.88
        s = g.bsdf(c, rough, g.bump(g.noise(v, bs, 6, 0.62), bump, 0.03), spec=0.2); g.out(haze(g, s) if hz else s)
    return f
stone('石垣', [(0, C(90, 84, 62)), (0.25, C(108, 99, 74)), (0.5, C(80, 77, 60)), (0.75, C(122, 112, 84)), (1, C(98, 94, 74))], 0.5)
stone('水門石', [(0, C(118, 118, 90)), (0.35, C(136, 134, 104)), (0.7, C(108, 110, 88)), (1, C(148, 144, 110))], 0.42, 9, 0.35)
stone('水門枠石', [(0, C(158, 142, 108)), (0.5, C(174, 158, 122)), (1, C(142, 130, 104))], 0.25, 12, 0.25)
stone('笠石', [(0, C(138, 128, 104)), (0.5, C(156, 146, 120)), (1, C(120, 112, 92))], 0.6, 10, 0.35, False)
stone('コンクリート', [(0, C(126, 134, 122)), (0.5, C(142, 148, 134)), (1, C(116, 124, 112))], 0.35, 22, 0.15)
stone('石畳', [(0, C(150, 142, 126)), (0.3, C(168, 160, 144)), (0.6, C(136, 130, 118)), (0.85, C(178, 168, 148)), (1, C(144, 140, 132))], 0.22, 12, 0.25, False)
stone('飛石', [(0, C(146, 144, 134)), (0.5, C(164, 160, 146)), (1, C(130, 130, 122))], 0.3, 10, 0.3, False)
stone('門柱石', [(0, C(150, 128, 100)), (0.5, C(166, 142, 110)), (1, C(136, 116, 92))], 0.3, 10, 0.3, False)
simple('石垣_目地', C(58, 50, 40), 0.95, 0.14)

@mat_def('杭_木')
def _(g):
    v = g.coord(); z = g.sep(g.pos())[2]; st = g.noise(g.mapping(v, (12, 12, 0.8)), 1.5, 4, 0.6); c = g.mix(g.rng(st, 0.35, 0.7), C(176, 156, 120), C(122, 102, 78)); w = g.rng(z, -3.6, -2.9, 1.0, 0.0)
    g.out(g.bsdf(g.mix(g.math('MULTIPLY', w, 0.75), c, C(58, 54, 42)), 0.85, g.bump(st, 0.3, 0.01), spec=0.2))
def plank(name, a, b, dk, rough=0.7, sc=(1.2, 14, 14)):
    @mat_def(name)
    def f(g):
        v = g.coord(); st = g.noise(g.mapping(v, sc), 1.4, 4, 0.6); c = g.mix(g.rnd(), a, b); c = g.mix(g.rng(st, 0.48, 0.72, 0, 0.55), c, dk); g.out(g.bsdf(paint(g, c, v, 0.08, 1.4, 8), rough, g.bump(st, 0.25, 0.008), spec=0.25))
    return f
plank('舟_外', C(178, 152, 112), C(160, 134, 98), C(108, 86, 62)); plank('舟_内', C(166, 138, 98), C(146, 118, 84), C(96, 76, 54)); plank('舟_縁', C(92, 128, 130), C(80, 114, 118), C(140, 150, 134)); plank('舟_櫂', C(196, 168, 120), C(184, 154, 108), C(140, 112, 78))
plank('桟橋_木', C(150, 136, 112), C(130, 116, 94), C(92, 80, 64)); plank('柵_木', C(196, 190, 170), C(180, 172, 150), C(136, 128, 104), 0.8, (10, 10, 1.4)); plank('蔵_板', C(76, 58, 50), C(64, 48, 44), C(44, 34, 32), 0.8, (8, 8, 0.9))
@mat_def('蔵_漆喰')
def _(g):
    v = g.coord(); c = paint(g, C(172, 172, 160), v, 0.10, 0.6, 4); c = grime(g, c, C(118, 120, 108), v, 0.5, 0.45, 0.75, 0.7); st = g.noise(g.mapping(v, (3, 3, 0.35)), 1.4, 4, 0.6); c = g.mix(g.rng(st, 0.55, 0.78, 0, 0.4), c, C(108, 108, 98)); g.out(g.bsdf(c, 0.88, g.bump(g.noise(v, 30, 4), 0.12, 0.01), spec=0.2))
simple('蔵_枠', C(142, 144, 134), 0.8, 0.1, C(126, 128, 118)); simple('蔵_窓', C(70, 54, 42), 0.8, 0.12, C(58, 46, 38))
@mat_def('瓦')
def _(g):
    v = g.coord(); c = g.ramp(g.rnd(), [(0, C(62, 62, 70)), (0.5, C(78, 78, 88)), (1, C(94, 92, 100))]); c = g.mix(g.rng(g.noise(v, 0.9, 5), 0.56, 0.74, 0, 0.5), c, C(98, 104, 72)); g.out(g.bsdf(paint(g, c, v, 0.12, 1.2, 9), 0.55, spec=0.4))
simple('縄', C(186, 166, 122), 0.9, 0.12, C(160, 140, 100)); simple('鉄_濃緑', C(38, 56, 48), 0.5, 0.1, C(48, 66, 54), 0.4, 0.3)

# ---- 水面: 水深で色が変わる不透明な水 + 映り込み. 「風の強さ」で波が大きくなる
@mat_def('水面')
def _(g):
    p = g.pos(); x, y, z = g.sep(p); bed = g.attr('底'); t = val(g, '時計'); w = val(g, '風'); dep = g.math('SUBTRACT', z, bed)
    c = g.ramp(g.rng(dep, 0.0, 1.9), [(0.0, C(98, 90, 68)), (0.10, C(84, 84, 60)), (0.35, C(52, 68, 48)), (1.0, C(26, 44, 36))])
    far = g.rng(g.node('ShaderNodeCameraData').outputs['View Distance'], 60, 900); c = g.mix(g.math('MULTIPLY', far, .8), c, C(150, 178, 182)); fl = g.rng(far, 0, 1, 1.0, 0.16)
    u = g.comb(g.math('ADD', x, g.math('MULTIPLY', t, 0.10)), g.math('ADD', y, g.math('MULTIPLY', t, 0.22)), g.math('MULTIPLY', t, 0.16))
    a = g.noise(g.mapping(u, (0.55, 1.9, 1.0)), 1.0, 3, 0.55); b = g.noise(g.mapping(u, (0.10, 0.34, 0.5)), 1.0, 2, 0.5); s2 = g.noise(g.mapping(u, (1.9, 5.5, 2.2)), 1.0, 2, 0.5)
    calm = g.rng(g.noise(g.mapping(u, (0.012, 0.05, 0.1)), 1.0, 3), 0.42, 0.62, 0.35, 1.0)                        # 凪の帯
    h = g.math('ADD', g.math('MULTIPLY', a, 0.42), g.math('ADD', g.math('MULTIPLY', b, 1.3), g.math('MULTIPLY', s2, 0.10)))
    k = g.math('MULTIPLY', g.math('MULTIPLY', g.math('ADD', 0.25, g.math('MULTIPLY', w, 0.75)), calm), fl)
    n = g.node('ShaderNodeBump'); g.put(g.math('MULTIPLY', k, 0.16, clamp=True), n.inputs['Strength']); g.put(0.18, n.inputs['Distance']); g.put(h, n.inputs['Height'])
    foam = g.math('MULTIPLY', g.rng(dep, 0.0, 0.05, 1.0, 0.0), g.rng(g.noise(p, 1.3, 3), 0.45, 0.65)); c = g.mix(g.math('MULTIPLY', foam, 0.45), c, C(170, 172, 150))
    g.out(haze(g, g.bsdf(c, g.rng(far, 0, 1, 0.045, 0.16), n.outputs[0], spec=0.5, ior=1.55)))

# ---- 村 (遠景)
def flat(name, col, var=None, rough=0.8):
    @mat_def(name)
    def f(g): g.out(haze(g, g.bsdf(paint(g, g.mix(g.rnd(), col, var) if var else col, g.coord(), 0.10, 0.3, 2.0), rough, spec=0.2)))
    return f
for n_, c_, v_ in [('村_壁白', C(222, 216, 200), C(206, 198, 178)), ('村_壁茶', C(150, 118, 88), C(128, 100, 78)), ('村_壁灰', C(160, 160, 150), C(138, 138, 130)), ('村_壁黄', C(208, 186, 136), C(192, 170, 122)), ('村_屋根青', C(70, 128, 158), C(60, 114, 146)), ('村_屋根赤', C(166, 84, 62), C(146, 72, 56)), ('村_屋根灰', C(104, 102, 100), C(88, 88, 90)), ('村_屋根茶', C(122, 86, 66), C(104, 74, 60)), ('村_屋根緑', C(84, 138, 122), C(72, 122, 110)),
                   ('村_道', C(142, 144, 142), C(130, 134, 130)), ('村_砂利道', C(178, 164, 130), C(164, 150, 118)), ('村_木', C(128, 108, 84), C(108, 92, 72)), ('村_石', C(172, 170, 160), C(150, 150, 142)), ('村_赤', C(196, 48, 38), None), ('村_畑', C(118, 86, 58), C(98, 76, 52)), ('村_作物', C(96, 142, 58), C(122, 160, 70)), ('村_白', C(234, 232, 224), None)]: flat(n_, c_, v_)
@mat_def('村_窓')
def _(g):
    k = g.math('MULTIPLY', val(g, '灯'), g.rng(g.white(g.math('MULTIPLY', g.rnd(), 57.3)), 0.35, 0.36)); g.out(haze(g, g.bsdf(C(62, 74, 84), 0.25, spec=0.5, emis=C(255, 190, 96), estr=g.math('MULTIPLY', k, 2.2))))
@mat_def('灯台灯')
def _(g): g.out(g.bsdf(C(240, 236, 214), 0.4, emis=C(255, 232, 170), estr=g.math('MULTIPLY', val(g, '夜'), 9.0)))
