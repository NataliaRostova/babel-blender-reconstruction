import bpy, json, time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
qa=ROOT/'qa';qa.mkdir(exist_ok=True)
s=bpy.context.scene
s.render.engine='BLENDER_EEVEE'
s.render.resolution_x=640;s.render.resolution_y=360;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.render.filepath=str(qa/'runtime-test.png')
s.render.film_transparent=False
s.render.use_file_extension=True
s.world.color=(0.08,0.08,0.08)
s.view_settings.view_transform='Standard'
s.render.use_motion_blur=True
report={'blender':bpy.app.version_string,'engines':[x.identifier for x in s.render.bl_rna.properties['engine'].enum_items],'gpu_devices':[]}
try:
    p=bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type='OPTIX';p.get_devices()
    report['gpu_devices']=[{'name':d.name,'type':d.type} for d in p.devices]
except Exception as e:report['gpu_probe_error']=str(e)
report['compositor_properties']=[x.identifier for x in s.bl_rna.properties if 'composit' in x.identifier or 'node' in x.identifier]
report['eevee_properties']=[x.identifier for x in s.eevee.bl_rna.properties] if hasattr(s,'eevee') else []
bpy.ops.wm.save_as_mainfile(filepath=str(qa/'runtime-test.blend'))
t=time.perf_counter();bpy.ops.render.render(write_still=True)
report['render_seconds']=time.perf_counter()-t
bpy.ops.wm.open_mainfile(filepath=str(qa/'runtime-test.blend'))
report['save_reopen']='passed'
report['render_exists']=(qa/'runtime-test.png').exists()
(qa/'runtime.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
