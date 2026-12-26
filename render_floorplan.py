"""天井を切り取った真上からの断面図: python render_floorplan.py blend out.png 切る高さ(1階3.0/2階7.0) W H spp"""
import bpy,sys
F,out,z,W,H,spp=sys.argv[1],sys.argv[2],float(sys.argv[3]),*map(int,sys.argv[4:7])
bpy.ops.wm.open_mainfile(filepath=F); import addon_utils; addon_utils.enable('cycles'); sc=bpy.context.scene
p=bpy.data.objects['操作パネル']; p['時間帯']=1.3; p.update_tag(); sc.frame_set(1)
c=bpy.data.cameras.new('t'); c.type='ORTHO'; c.ortho_scale=34; c.clip_start=60-z; c.clip_end=200; o=bpy.data.objects.new('t',c); sc.collection.objects.link(o); o.location=(0.2,1.8,60); sc.camera=o
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=spp; sc.cycles.max_bounces=5; sc.cycles.use_denoising=True; sc.render.threads_mode='FIXED'; sc.render.threads=2
sc.view_settings.exposure=0.9
sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage=W,H,100; sc.render.filepath=out; bpy.ops.render.render(write_still=True)
