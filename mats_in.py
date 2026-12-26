"""室内のマテリアル"""
from mats import *
import tex, ctrl
uv = lambda g: g.coord('UV')

def wp_img(name, fn, size, rough=0.9, val=1.0, spec=0.15, bmp=0.06):
    @mat_def(name)
    def f(g):
        im = tex.img(fn.__name__, fn, fmt='jpg', q=88); n = g.image(im, g.mapping(uv(g), (1/size, 1/size, 1)))
        c = g.hsv(n.outputs[0], 0.5, 1.0, val); c = paint(g, c, amt=0.06)
        g.out(g.bsdf(c, rough, g.bump(g.noise(g.coord(), 60, 3), bmp, 0.005), spec=spec))
wp_img('壁紙_マーニー', tex.wall_marnie, 1.25); wp_img('布_キルト', tex.quilt, 1.05, 0.95, 1.0, 0.1)
def wp_mask(name, fn, size, base, pat, pat2=None, amt=0.75, stripe=None):
    @mat_def(name)
    def f(g):
        im = tex.img(fn.__name__, fn, cs='Non-Color'); v = uv(g); n = g.image(im, g.mapping(v, (1/size, 1/size, 1)))
        n2 = g.node('ShaderNodeSeparateColor'); g.put(n.outputs[0], n2.inputs[0]); c = base
        if stripe:
            u = g.math('FRACT', g.math('MULTIPLY', g.sep(v)[0], 1/stripe[0])); c = g.mix(g.math('LESS_THAN', u, 0.5), c, stripe[1])
        c = g.mix(g.math('MULTIPLY', n2.outputs[0], amt), c, pat)
        if pat2: c = g.mix(g.math('MULTIPLY', n2.outputs[1], amt), c, pat2)
        g.out(g.bsdf(paint(g, c, amt=0.07), 0.9, spec=0.15))
wp_mask('壁紙_大広間', tex.damask, 0.62, C(176, 144, 96), C(150, 112, 70)); wp_mask('壁紙_広間', tex.leafy, 0.9, C(196, 188, 140), C(140, 146, 88), C(176, 120, 70))
wp_mask('壁紙_応接室', tex.damask, 0.55, C(122, 134, 116), C(98, 110, 92), stripe=(0.55, C(130, 142, 124))); wp_mask('壁紙_食堂', tex.damask, 0.62, C(140, 74, 58), C(112, 52, 44))
wp_mask('壁紙_主人室', tex.damask, 0.6, C(104, 118, 128), C(82, 94, 108)); wp_mask('壁紙_寝室', tex.leafy, 1.0, C(214, 196, 176), C(150, 160, 120), C(198, 122, 118))
wp_mask('壁紙_客間', tex.leafy, 0.8, C(206, 200, 168), C(120, 140, 150), C(150, 110, 150)); wp_mask('壁紙_廊下', tex.leafy, 0.75, C(190, 194, 122), C(136, 156, 84), C(212, 194, 118))
simple('壁_漆喰', C(222, 212, 188), 0.9, 0.06, None, 0.15); simple('壁_白', C(228, 226, 214), 0.85, 0.05, None, 0.2); simple('天井', C(226, 216, 194), 0.9, 0.05, None, 0.1); simple('天井_濃', C(92, 84, 78), 0.8, 0.1, None, 0.2)

def wood(name, c1, c2, rough=0.45, sc=(2.2, 2.2, 0.25), spec=0.4, coat=0.0, useuv=False):
    @mat_def(name)
    def f(g):
        v = g.coord(); r = g.rnd(); off = g.comb(g.math('MULTIPLY', r, 37.0), g.math('MULTIPLY', r, 11.0), g.math('MULTIPLY', r, 23.0))
        if useuv: v = g.mapping(uv(g), (0.35, 5.0, 1.0))
        else: v = g.mapping(v, sc)
        v = g.vmath('ADD', v, off); a = g.noise(v, 5, 5, 0.6, 0.8); c = g.mix(g.rng(a, 0.3, 0.7), c1, c2)
        c = g.hsv(c, 0.5, 1.0, g.rng(r, 0, 1, 0.82, 1.15)); c = paint(g, c, amt=0.07)
        g.out(g.bsdf(c, rough, g.bump(a, 0.12, 0.004), spec=spec, coat=coat or None))
wood('床板_濃', C(112, 74, 46), C(84, 54, 34), 0.32, spec=0.45, useuv=True); wood('床板_中', C(150, 106, 66), C(122, 82, 50), 0.34, spec=0.45, useuv=True)
wood('木_濃茶', C(84, 52, 36), C(58, 36, 27), 0.4); wood('木_中茶', C(128, 82, 50), C(98, 62, 38), 0.42); wood('木_明', C(178, 136, 88), C(152, 110, 68), 0.5)
simple('木_白', C(222, 214, 192), 0.5, 0.06, C(212, 202, 178), 0.35); simple('タイル_白', C(214, 214, 204), 0.25, 0.06, C(200, 202, 194), 0.5); simple('タイル_青', C(96, 124, 134), 0.25, 0.08, C(84, 110, 124), 0.5)
simple('タイル_赤茶', C(150, 96, 70), 0.6, 0.1, C(130, 82, 62)); simple('タイル_灰', C(142, 138, 126), 0.6, 0.1, C(124, 122, 112)); simple('玄関タイル_黒', C(66, 64, 62), 0.45, 0.1, C(56, 54, 54), 0.4)
@mat_def('大理石')
def _(g):
    v = g.coord(); n = g.noise(v, 3.0, 6, 0.65, 2.2); g.out(g.bsdf(g.mix(g.rng(g.math('ABSOLUTE', g.math('SUBTRACT', n, 0.5)), 0.0, 0.06), C(150, 142, 134), C(222, 214, 200)), 0.25, spec=0.5))
simple('煤', C(30, 26, 24), 0.95, 0.2, None, 0.05); simple('炉煉瓦', C(120, 74, 54), 0.9, 0.15, C(92, 58, 44), 0.1); simple('薪', C(112, 84, 58), 0.9, 0.2, C(84, 62, 44), 0.1)
def cloth(name, col, col2=None, pat=None, rough=0.95):
    @mat_def(name)
    def f(g):
        c = g.mix(g.rnd(), col, col2 or col)
        if pat:                                  # 小花の織り柄
            im = tex.img('leafy', tex.leafy, cs='Non-Color'); n = g.image(im, g.mapping(uv(g), (1/pat[0], 1/pat[0], 1))); s = g.node('ShaderNodeSeparateColor'); g.put(n.outputs[0], s.inputs[0])
            c = g.mix(g.math('MULTIPLY', s.outputs[0], 0.7), c, pat[1]); c = g.mix(g.math('MULTIPLY', s.outputs[1], 0.8), c, pat[2])
        n = g.node('ShaderNodeBsdfPrincipled'); g.put(paint(g, c, amt=0.1), n.inputs['Base Color']); n.inputs['Roughness'].default_value = rough; n.inputs['Sheen Weight'].default_value = 0.25; n.inputs['Specular IOR Level'].default_value = 0.1
        g.put(g.bump(g.noise(g.coord(), 160, 2), 0.12, 0.002), n.inputs['Normal']); g.out(n.outputs[0])
cloth('布_緑', C(70, 96, 82), C(62, 88, 76)); cloth('布_深緑', C(44, 74, 60), C(38, 66, 56)); cloth('布_赤', C(134, 56, 50), C(122, 48, 44), (0.5, C(170, 110, 70), C(196, 150, 96))); cloth('布_生成', C(222, 208, 178), C(212, 196, 164), (0.55, C(150, 160, 120), C(196, 116, 100)))
cloth('布_青', C(88, 112, 136), C(78, 100, 126), (0.5, C(130, 150, 160), C(190, 180, 150))); cloth('布_黄緑', C(168, 184, 74)); cloth('布_白', C(236, 230, 216)); cloth('布_桃', C(226, 186, 178), C(220, 178, 172)); cloth('布_枕', C(226, 220, 190)); cloth('布_茶', C(120, 88, 62), C(110, 80, 56)); cloth('布_紺', C(52, 62, 92))
@mat_def('カーテン_生成')
def _(g):
    c = paint(g, C(236, 224, 192), amt=0.06); g.out(g.shmix(0.45, g.bsdf(c, 0.95, spec=0.05), g.translucent(c)))
@mat_def('カーテン_深緑')
def _(g):
    c = paint(g, C(52, 88, 68), amt=0.1); g.out(g.shmix(0.2, g.bsdf(c, 0.95, spec=0.05), g.translucent(C(80, 130, 90))))
@mat_def('レース')
def _(g):
    v = g.mapping(uv(g), (1, 1, 1)); a = g.voro(v, 34, out='Distance'); h = g.math('GREATER_THAN', a, 0.42)
    c = C(238, 240, 236); g.out(g.shmix(g.math('ADD', 0.42, g.math('MULTIPLY', h, 0.33)), g.transp(), g.shmix(0.5, g.bsdf(c, 0.95, spec=0.05), g.translucent(c))))
def rugm(name, pal, seed):
    @mat_def(name)
    def f(g): g.out(g.bsdf(paint(g, g.image(tex.img(name, tex.rug, pal, seed, fmt='jpg', q=86), uv(g)).outputs[0], amt=0.08), 0.98, g.bump(g.noise(g.coord(), 120, 3), 0.25, 0.004), spec=0.05))
rugm('絨毯_赤', ((122, 44, 40), (196, 160, 104), (44, 62, 84), (206, 178, 140), (60, 34, 30)), 1); rugm('絨毯_緑', ((62, 90, 84), (176, 160, 110), (92, 58, 48), (196, 186, 150), (36, 50, 50)), 2)
@mat_def('絵画')
def _(g): g.out(g.bsdf(g.image(tex.img('paintings', tex.paintings, fmt='jpg'), uv(g)).outputs[0], 0.5, spec=0.3))
@mat_def('鏡')
def _(g): g.out(g.bsdf(C(214, 222, 224), 0.03, metal=1.0))
@mat_def('本')
def _(g):
    r = g.rnd(); c = g.ramp(r, [(0, C(116, 50, 42)), (0.16, C(66, 82, 62)), (0.32, C(52, 66, 92)), (0.46, C(150, 116, 70)), (0.6, C(92, 58, 42)), (0.74, C(186, 170, 134)), (0.88, C(104, 94, 62)), (1, C(140, 78, 58))], 'CONSTANT'); g.out(g.bsdf(paint(g, c, amt=0.1), 0.7, spec=0.3))
simple('紙', C(232, 224, 202), 0.9, 0.05); simple('陶器_白', C(232, 232, 224), 0.15, 0.03, None, 0.5); simple('陶器_青', C(96, 134, 164), 0.18, 0.06, C(210, 218, 216), 0.5); simple('革_茶', C(118, 70, 42), 0.45, 0.12, C(104, 60, 36), 0.4)
simple('花_桃', C(226, 150, 160), 0.8, 0.12, C(206, 110, 128)); simple('花_青紫', C(126, 120, 190), 0.8, 0.12, C(150, 130, 200)); simple('花_白黄', C(240, 232, 200), 0.8, 0.08, C(236, 206, 110)); simple('葉_室内', C(86, 122, 70), 0.6, 0.15, C(70, 104, 58))
def glow(name, base, em, strength, trans=True, soft=False):
    """灯りがつくと光る面 (灯=操作パネル)"""
    @mat_def(name)
    def f(g):
        k = g.math('MULTIPLY', ctrl.val(g, '灯'), strength)
        room = g.attr('点灯', typ='OBJECT'); k = g.math('MULTIPLY', k, room)
        s = g.bsdf(paint(g, base, amt=0.05), 0.8, spec=0.1, emis=em, estr=k)
        if trans: s = g.shmix(0.35, s, g.translucent(base))
        if soft: s = g.shmix(g.math('MULTIPLY', ctrl.val(g, '灯'), room, clamp=True), s, g.emit(paint(g, em, amt=0.1), strength))          # 中の電球で白く飛ばないよう, 点灯中は発光だけにする
        g.out(s)
glow('ランプシェード', C(232, 212, 160), C(255, 196, 116), 3.0); glow('ランプシェード_縞', C(226, 214, 158), C(236, 206, 134), .78, soft=True); glow('電球', C(255, 240, 210), C(255, 214, 150), 22.0, False); glow('乳白硝子', C(236, 230, 212), C(255, 210, 146), 5.0)
@mat_def('熾火')
def _(g):
    n = g.noise(g.coord(), 9, 4); k = g.math('MULTIPLY', ctrl.val(g, '灯'), 9.0); g.out(g.bsdf(C(60, 40, 34), 0.9, emis=g.ramp(n, [(0.4, C(60, 10, 0)), (0.55, C(255, 90, 20)), (0.7, C(255, 180, 70))]), estr=k))
wood('木_焦茶', C(44, 30, 26), C(30, 22, 20), 0.25, spec=0.5, coat=0.3); simple('壁_焦茶', C(70, 56, 46), 0.8, 0.1, C(60, 48, 40), 0.2)
