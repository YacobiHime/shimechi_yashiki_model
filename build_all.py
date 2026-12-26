"""屋敷と周辺を一から組み立てて .blend に保存する: python build_all.py  (出力先は環境変数 OUTB で変更)"""
import sys, time, os; t = time.time(); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.name = '湿っ地屋敷'
import common, mats, mats_in, ctrl; a = set(sys.argv[1:]); full = not (a & {'ext', 'int', 'site', 'far', 'veg'}); on = lambda k: full or k in a
ctrl.panel(); from common import coll_get
for c in ('00_操作パネル', '10_屋敷_外観', '20_屋敷_内装', '30_敷地', '40_地形と水', '50_植生', '60_遠景', '90_素材'): coll_get(c)
T = lambda k: print(f'  {k:6s} {time.time()-t:6.1f}s')
if on('ext'): import house_ext; house_ext.build_exterior(); T('外観')
if on('int'): import house_rooms; house_rooms.interior(); T('内装')
if on('site') or on('veg'): import site_build; site_build.build_site(); T('敷地')
if on('far'): import village; village.build_village(); T('村')
if on('veg'): import veg; veg.build_veg(); T('植生')
import scene_setup; scene_setup.build_setup(); T('設定')
if full or 'fin' in a: import finish; finish.finish(); T('仕上げ')
print('objects', len(bpy.data.objects), 'mesh faces', sum(len(m.polygons) for m in bpy.data.meshes)); out = os.environ.get('OUTB', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'marsh_house.blend')); os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print('saved', out, round(os.path.getsize(out)/1e6, 1), 'MB', round(time.time()-t, 1), 's')
