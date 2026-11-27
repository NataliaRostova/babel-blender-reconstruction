"""Native small-petal refinement after the first full-resolution visual review."""
import random


def curves(action):
    for layer in action.layers:
        for strip in layer.strips:
            for slot in action.slots:
                bag = strip.channelbag(slot)
                if bag:
                    yield from bag.fcurves


def refine(scene):
    import bpy
    if scene.get('petal_visual_refinement'):
        return
    rng = random.Random(141701)
    originals = sorted([o for o in scene.objects if o.name.startswith('WIPE_V2_PETAL_')], key=lambda o:o.name)
    for ob in originals:
        ob.scale *= .65
        ob.scale.x *= .66
        # Two individually timed neighbours retain thin curved native meshes.
        for j in range(2):
            dup = ob.copy()
            dup.name = ob.name + '_fine_%d' % j
            for col in ob.users_collection:
                col.objects.link(dup)
            dup.scale *= rng.uniform(.72, .96)
            dup.animation_data.action = ob.animation_data.action.copy()
            shift = (-.55 if j == 0 else .55)
            offset = (rng.uniform(-.35,.35), rng.uniform(-.30,.30), rng.uniform(-.23,.23))
            angle = tuple(rng.uniform(-.35,.35) for _ in range(3))
            for fc in curves(dup.animation_data.action):
                delta = offset[fc.array_index] if fc.data_path == 'location' else angle[fc.array_index] if fc.data_path == 'rotation_euler' else 0
                for kp in fc.keyframe_points:
                    kp.co.x += shift
                    kp.handle_left.x += shift
                    kp.handle_right.x += shift
                    kp.co.y += delta
                    kp.handle_left.y += delta
                    kp.handle_right.y += delta
    for mat in bpy.data.materials:
        if mat.name.startswith('WIPE V2 • 花瓣薄壳'):
            node=mat.node_tree.nodes.get('Principled BSDF')
            node.inputs['Base Color'].default_value=(.97,.96,.91,1)
            node.inputs['Emission Color'].default_value=(.97,.96,.91,1)
            node.inputs['Emission Strength'].default_value=.9
    # Focus follows the nearby petals during the wipe, returning to the CG.
    # Fixed lens, camera route, and all other shot timing remain authored data.
    for name, samples in [
        ('CAM • Opening', [(4.48,10.65,2.8),(4.60,4.1,7.0),(4.8,4.1,7.0)]),
        ('CAM • Hero', [(0,11,3.2),(4.56,4.1,7.0),(5.25,4.1,7.0),(5.70,11,3.2),(8.7,11,3.2)])
    ]:
        data=bpy.data.objects[name].data
        for t,focus,aperture in samples:
            data.dof.focus_distance=focus
            data.dof.aperture_fstop=aperture
            data.dof.keyframe_insert('focus_distance',frame=1+t*25)
            data.dof.keyframe_insert('aperture_fstop',frame=1+t*25)
        for fc in curves(data.animation_data.action):
            for kp in fc.keyframe_points:
                kp.handle_left_type=kp.handle_right_type='AUTO_CLAMPED'
    scene['petal_visual_refinement']='510 smaller curled petals; focus follows wipe; reviewed after full 2K comparison'


if __name__ == '__main__':
    import bpy, json, hashlib
    from pathlib import Path
    p=Path(__file__).resolve().parents[1]
    target=p/'BABEL_Reconstruction_v2_delivery.blend'
    before=hashlib.sha256(target.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(target))
    scene=next(s for s in bpy.data.scenes if s.name.startswith('BABEL'))
    refine(scene)
    scene.frame_set(260)
    bpy.ops.wm.save_as_mainfile(filepath=str(target))
    (p/'qa/petal-refinement-v2.json').write_text(json.dumps({'before_sha256':before,'after_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'petal_count':sum(o.name.startswith('WIPE_V2_PETAL_') for o in scene.objects),'affected_authoring_frames':[112,144],'reason':'Full-resolution side-by-side comparison still showed large defocused white masses; reduce petal size, increase interleaving, focus on wipe.'},indent=2),encoding='utf8')
