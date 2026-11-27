"""Read-only Blender project audit, including the UI-edited copy when present."""
import bpy, math, json
from pathlib import Path
P=Path(__file__).resolve().parents[1]
main=P/'BABEL_Reconstruction.blend'
bpy.ops.wm.open_mainfile(filepath=str(main))
s=next(x for x in bpy.data.scenes if x.name.startswith('BABEL'))
checks={}
checks['resolution_1080p']=s.render.resolution_x==1920 and s.render.resolution_y==1080 and s.render.resolution_percentage==100
checks['timeline_25fps_496']=s.render.fps==25 and s.frame_start==1 and s.frame_end==496
imgs=[i for i in bpy.data.images if i.source=='FILE']
checks['all_images_packed']=all(i.packed_file for i in imgs)
checks['fonts_packed']=all(f.packed_file for f in bpy.data.fonts if f.filepath and f.filepath!='<builtin>')
checks['sound_packed']=bool(bpy.data.sounds) and all(x.packed_file for x in bpy.data.sounds)
controls=[next(o for o in bpy.data.objects if o.name.startswith('CTRL_0'+str(i))) for i in [1,2,3]]
checks['three_animated_native_controls']=all(o.animation_data and o.animation_data.action for o in controls)
checks['no_frame_handlers']=not bpy.app.handlers.frame_change_pre and not bpy.app.handlers.frame_change_post
states=[]
for frame in [211,261,291,306,321,336,351,366,388]:
    s.frame_set(frame)
    states.append({'frame':frame,'travel_y':controls[0].location.y,'roll_deg':math.degrees(controls[1].rotation_euler.y),'yaw_deg':math.degrees(controls[2].rotation_euler.z)})
checks['finite_control_transforms']=all(math.isfinite(v) for r in states for v in r.values())
s.frame_set(261);original_yaw=math.degrees(controls[2].rotation_euler.z)
report={'checks':checks,'images':len(imgs),'objects':len(bpy.data.objects),'controls':states,'source_file':str(main)}
copy=P/'UI_edit_test_native.blend'
if copy.exists():
    bpy.ops.wm.open_mainfile(filepath=str(copy));s=next(x for x in bpy.data.scenes if x.name.startswith('BABEL'));s.frame_set(261)
    o=next(o for o in bpy.data.objects if o.name.startswith('CTRL_03'));edited=math.degrees(o.rotation_euler.z)
    report['ui_edit_saved_copy']={'path':str(copy),'frame':261,'original_yaw_degrees':original_yaw,'saved_yaw_degrees':edited,'persisted':abs(edited-10)<1e-4 and abs(original_yaw)<1e-4}
assert all(checks.values()),checks
(P/'qa/project-audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False,indent=2))
