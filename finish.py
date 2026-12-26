"""仕上げ: 名前の整理, ビューポートの初期状態, 説明テキスト, 掃除"""
import os, bpy, math
TXT = '''湿っ地屋敷 ― 使い方メモ  (Blender 5.2 LTS)
==================================================
単位は 1 = 1m。  X = 東 / Y = 北 / Z = 上。  原点は屋敷中央の1階地面です。

■ 1. 操作パネル（まずここ）
  アウトライナーで「操作パネル」（屋根の上に浮くオレンジの立方体）を選び、
  オブジェクトプロパティ →「カスタムプロパティ」の数値を動かします。
    時間帯        0 = 昼 / 1 = 夕方 / 2 = 夜 （途中の値もなめらかにつながる）
    潮位          0 = 干潮 / 1 = 満潮 （水面・ボートが上下）
    風の強さ      草木・水面・カーテン・ボートの揺れ。0 で止まる
    室内灯        家じゅうの灯りの明るさ（昼は自動で消える）
    灯_○○       部屋ごとの灯り 1 / 0
    ビューの草木  ビューポートに出す草木の量（レンダーには影響しない）
  数値の上で I キーを押すとキーフレームが打てます。

■ 2. 動かせるもの（位置・回転がすべて 0 = 閉じた状態、原点 = 蝶番）
    扉・開き窓    選択して R → Z → Z → 角度
                  開く向きは、オブジェクトのカスタムプロパティ「開く向き」に書いてあります
    上げ下げ窓    G → Z で上へ
    水門・北門・蔵の扉   扉と同じ
    カーテン      メッシュのシェイプキー「閉じる」0 → 1（マーニーの部屋の出窓）
    ボート        「ボート_移動」（エンプティ）を動かす。揺れは子のボートに自動で付く
    オール        「オール_左」「オール_右」を回す（原点 = 支点）
    庭の木・低木・家具   1本 / 1つずつ選んで動かせます
    カモメ        自動で旋回して羽ばたきます。夕方（時間帯 0.85 より後）は隠れます

■ 3. カメラ（ビューで切り替え: カメラを選んで Ctrl + テンキー0）
@@CAMS@@

■ 4. 重いとき
    ・操作パネルの「ビューの草木」を 0〜0.3 にする
    ・アウトライナーで「50_植生」「60_遠景」「20_屋敷_内装」のチェックを外す
    ・動きの確認はソリッド表示で行い、絵の確認だけレンダー表示（Z キー）にする
    ・木の揺れは、軽くするためビューポートでは止めてあります（レンダーでは揺れます）。
      操作パネルの「ビューで木が揺れる」を 1 にするとビューポートでも揺れます

■ 5. レンダー
    既定は EEVEE です。Cycles に切り替えてもそのまま描けます（GPU / 192サンプル / デノイズ設定済み）。
    連番画像は、このファイルと同じ場所にできる「render」フォルダに保存されます。
    灯りのにじみはコンポジターの「仕上げ(灯りのにじみ)」で調整できます。
    「水面の映り込み」（反射平面プローブ）は EEVEE 用です。重いときは非表示にしてください。

■ 6. コレクション
    00_操作パネル / 01_カメラ / 02_照明 / 10_屋敷_外観 / 20_屋敷_内装 / 30_敷地 / 40_地形と水 / 50_植生 / 60_遠景
    90_素材 は木や草の元の形です。編集すると、その木がすべて変わります（普段はチェックを外したまま）。
'''
REN = {'20_屋敷_内装/建具_可動': '室内建具_可動', '20_屋敷_内装/カーテン': 'カーテン'}
def view_colors():
    """ソリッド表示用の色をノードの色から決める"""
    for m in bpy.data.materials:
        if not m.node_tree: continue
        acc = [0, 0, 0]; w = 0
        def add(c, k):
            nonlocal w
            for i in range(3): acc[i] += c[i]*k
            w += k
        for n in m.node_tree.nodes:
            if n.type == 'VALTORGB': [add(e.color, 1) for e in n.color_ramp.elements]
            elif n.type == 'MIX':
                for s in n.inputs:
                    if s.type == 'RGBA' and not s.is_linked: add(s.default_value, .5)
            elif n.type in ('BSDF_PRINCIPLED', 'BSDF_DIFFUSE') and not n.inputs[0].is_linked: add(n.inputs[0].default_value, 3)
            elif n.type == 'HUE_SAT' and not n.inputs['Color'].is_linked: add(n.inputs['Color'].default_value, 2)
        c = [min(1, max(0, q/w)) for q in acc] if w else [.5, .5, .5]; g_ = sum(c)/3; c = [min(1, (q*.88+g_*.12)*1.75+.02) for q in c]; a = {'硝子': .22, '窓明かり': 0.0, '水面': .82}.get(m.name, 1.0); m.diffuse_color = (*c, a); m.roughness = .7
    for n, c in {'硝子': (.40, .58, .68, .3), '水面': (.30, .46, .50, .88), '地形': (.36, .50, .22, 1)}.items(): bpy.data.materials[n].diffuse_color = c
def screens():
    for s in bpy.data.screens:
        vs = [a for a in s.areas if a.type == 'VIEW_3D']
        for i, a in enumerate(sorted(vs, key=lambda q: -q.width*q.height)):
            sp = a.spaces.active; sp.clip_start, sp.clip_end = .05, 12000; sp.lens = 35; sh = sp.shading; sh.color_type = 'MATERIAL'; sh.light = 'STUDIO'; sh.show_cavity = True; sh.cavity_type = 'WORLD'; sh.show_shadows = False; sh.use_scene_lights = sh.use_scene_world = True; sh.use_scene_lights_render = sh.use_scene_world_render = True; sp.overlay.show_floor = False; sp.overlay.show_axis_x = sp.overlay.show_axis_y = False; sp.overlay.show_relationship_lines = False; sh.type = 'SOLID'
            r = sp.region_3d; r.view_location = (0, -2, 5); r.view_distance = 62; r.view_rotation = __import__('mathutils').Euler((math.radians(66), 0, math.radians(28))).to_quaternion()
            r.view_camera_zoom = 24; r.view_perspective = 'CAMERA' if i == 0 and s.name in ('Layout', 'Animation', 'Shading') else 'PERSP'
        for a in s.areas:
            if a.type == 'TEXT_EDITOR': a.spaces.active.text = bpy.data.texts.get('はじめに読んでください')
def finish():
    bpy.context.scene.render.filepath = '//render/'
    for im in bpy.data.images:
        q = im.filepath_raw; im.filepath_raw = '_'*1000; im.filepath_raw = q                    # 前の長いパスの切れ端を残さない
        for pf in im.packed_files: b_ = os.path.basename(pf.filepath); pf.filepath = '_'*1000; pf.filepath = '//textures/'+b_
    import scene_setup; t = bpy.data.texts.new('はじめに読んでください'); L = []
    for o in bpy.data.objects:
        if o.type == 'CAMERA': L.append((int(''.join(q for q in o.name[3:6] if q.isdigit())), f'    {o.name}    {o.get("メモ", "")}'))
    t.write(TXT.replace('@@CAMS@@', '\n'.join(x for _, x in sorted(L)))); t.cursor_set(0)
    # 素材と配置でかち合う名前を整理
    for c in bpy.data.collections['90_素材'].children: c.name = '素材_'+c.name
    for c in bpy.data.collections:
        if c.name.endswith('.001') and c.name[:-4] not in bpy.data.collections: c.name = c.name[:-4]
        elif c.name == '建具_可動.001': c.name = '室内建具_可動'
    par = {ch.name: c.name for c in bpy.data.collections for ch in c.children}
    for c in list(bpy.data.collections):
        if len(c.name) > 4 and c.name[-4] == '.' and c.name[-3:].isdigit(): c.name = f'{par.get(c.name, "").split("_")[-1]}_{c.name[:-4]}'
    # アウトライナーの並び: 操作パネルが最初に見えるように, カメラと照明を分ける
    sc = bpy.context.scene; root = sc.collection; cp = bpy.data.collections['00_操作パネル']; cam = bpy.data.collections['カメラ']; li = bpy.data.collections.new('02_照明'); cp.children.unlink(cam); cam.name = '01_カメラ'
    for k in ('照明_室内', '照明_窓明かり'): c = bpy.data.collections[k]; cp.children.unlink(c); li.children.link(c); c.name = k[3:]
    order = [cp, cam, li]+[c for c in root.children if c != cp]
    for c in list(root.children): root.children.unlink(c)
    for c in order: root.children.link(c)
    import veg; veg.hide_protos()
    # 空のコレクションを消す
    ch = True
    while ch:
        ch = False
        for c in list(bpy.data.collections):
            if not c.objects and not c.children and c.users: bpy.data.collections.remove(c); ch = True
    for i, k in enumerate(('00_操作パネル', '01_カメラ', '02_照明', '10_屋敷_外観', '20_屋敷_内装', '30_敷地', '40_地形と水', '50_植生', '60_遠景', '90_素材')): bpy.data.collections[k].color_tag = f'COLOR_0{i%8+1}'
    view_colors(); screens(); vl = bpy.context.view_layer; vl.objects.active = bpy.data.objects['操作パネル']
    for o in bpy.data.objects: o.select_set(False) if o.name in vl.objects else None
    bpy.data.objects['操作パネル'].select_set(True); bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    for t_ in ('地形', '水面'): bpy.data.objects[t_].hide_select = True
