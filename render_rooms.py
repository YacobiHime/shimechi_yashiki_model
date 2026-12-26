"""室内を部屋ごとに描く: python render_rooms.py blend 出力の接頭辞 W H spp 部屋名 ...(省略で全部)"""
import bpy,sys,math
from mathutils import Matrix
F,pre,W,H,spp=sys.argv[1],sys.argv[2],*map(int,sys.argv[3:6])
V={'食堂':(9.1,.6,2.35,-27,-8,17),'応接室':(9.1,-.5,2.35,-146,-8,17),'サンルーム':(-5.1,-3.5,2.35,122,-10,17),'配膳室':(6.4,5.15,2.35,66,-12,16),
'洗面室':(5.5,-3.3,2.35,120,-12,17),'主人室':(-6.1,.7,6.35,25,-7,18),'寝室':(-2.4,-3.3,6.35,112,-12,17),'2階ホール':(-1.5,.7,6.35,-48,-10,17),
'客間':(9.0,3.4,6.35,-50,-10,17),'子傭室':(13.9,1.8,6.35,115,-12,17),'マーニーの部屋_窓側':(9.1,-2.0,6.3,-152,-8,18),'階段ホール':None}
bpy.ops.wm.open_mainfile(filepath=F); import addon_utils; addon_utils.enable('cycles'); sc=bpy.context.scene
p=bpy.data.objects['操作パネル']; p['時間帯']=1.3; p.update_tag(); sc.frame_set(1)
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=spp; sc.cycles.max_bounces=6; sc.cycles.use_denoising=True; sc.render.threads_mode='FIXED'; sc.render.threads=1; sc.view_settings.exposure=.7; sc.render.use_persistent_data=True
sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage=W,H,100
c=bpy.data.cameras.new('t'); c.clip_start=.05; c.clip_end=3000; o=bpy.data.objects.new('t',c); sc.collection.objects.link(o)
for k in sys.argv[6:] or V:
    if V[k]: x,y,z,yaw,pit,mm=V[k]; c.lens=mm; o.matrix_world=Matrix.Translation((x,y,z))@Matrix.Rotation(math.radians(yaw),4,'Z')@Matrix.Rotation(math.radians(90+pit),4,'X'); sc.camera=o
    else: sc.camera=next(q for q in bpy.data.objects if q.name.startswith('カメラ10'))
    sc.render.filepath=f'{pre}{k}.png'; bpy.ops.render.render(write_still=True); print('OK',k,flush=True)
