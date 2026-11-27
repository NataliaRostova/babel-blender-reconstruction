"""Bring the existing broad rear light environment into the assembly earlier."""
import bpy, json, hashlib
from pathlib import Path
p=Path(__file__).resolve().parents[1]
path=p/'BABEL_Reconstruction_v2.blend'
before=hashlib.sha256(path.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(path))
o=bpy.data.objects['FINALE v2 • 缺口后方环境平面']
o.animation_data_clear()
for t,hidden in [(0,True),(15.16,True),(15.20,False),(19.84,False),(19.88,True)]:
    o.hide_render=o.hide_viewport=hidden
    for field in ['hide_render','hide_viewport']:
        o.keyframe_insert(field,frame=1+t*25)
for layer in o.animation_data.action.layers:
    for strip in layer.strips:
        for slot in o.animation_data.action.slots:
            bag=strip.channelbag(slot)
            if bag:
                for fc in bag.fcurves:
                    for kp in fc.keyframe_points:kp.interpolation='CONSTANT'
scene=next(s for s in bpy.data.scenes if s.name.startswith('BABEL'))
scene.frame_set(260)
bpy.ops.wm.save_as_mainfile(filepath=str(path))
(p/'qa/finale-light-refinement-v2.json').write_text(json.dumps({'before_sha256':before,'after_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'object':o.name,'changed_fields':['hide_render keyframes','hide_viewport keyframes'],'previous_start_seconds':15.63,'new_start_seconds':15.20,'reason':'Visual comparison frame468 showed black assembly gaps; reveal broad rear environment earlier, keeping the same actual missing glass hole.'},indent=2),encoding='utf8')
