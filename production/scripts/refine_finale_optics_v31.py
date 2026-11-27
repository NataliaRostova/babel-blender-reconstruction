"""V3.1 local finale reflections, without changing trajectory or image content.

Import and call apply(scene) after opening the V3 baseline. Never overwrites V3.
The added lights are physical area sources parented to the approaching glass.
"""
from pathlib import Path
import json
import math
import sys


def curves(owner):
    ad = owner.animation_data
    if not ad or not ad.action:
        return []
    return [fc for layer in ad.action.layers for strip in layer.strips
            for slot in ad.action.slots if strip.channelbag(slot)
            for fc in strip.channelbag(slot).fcurves]


def apply(scene):
    import bpy
    from mathutils import Vector
    if scene.get('v31_finale_optics'):
        return {'already_applied': True}
    root=bpy.data.objects['CTRL • 片尾玻璃在隧道中的连续轨迹']
    col=bpy.data.collections.new('07b • FINALE V3.1 / 局部实体反射光')
    scene.collection.children.link(col)
    # Zero energy before the finale. The light continues to reflect in the
    # existing bevels as the physical image-bearing fragments settle.
    envelope=[(0,0),(15.15,0),(15.40,.50),(15.58,1.0),(15.85,.85),
              (16.15,.65),(16.50,.30),(17.10,.20),(17.60,.15),(19.84,.15)]
    specs=[
        ('左侧宽幅回光',(-3.8,-3.3,1.9),(-1.9,0,.8),230,6.5,6.5,1.0,.12),
        ('裂口棱面扫光',(-1.8,-2.6,-1.0),(-1.2,0,-.73),80,1.9,.36,.20,1.0),
    ]
    added=[]
    for name,loc,target,energy,sx,sy,diffuse,specular in specs:
        data=bpy.data.lights.new('FINALE V3.1 • '+name,'AREA')
        data.shape='RECTANGLE';data.size=sx;data.size_y=sy
        if name=='左侧宽幅回光':data.shape='DISK'
        data.color=(1.0,.965,.94)
        data.use_shadow=False
        if hasattr(data,'diffuse_factor'):data.diffuse_factor=diffuse
        if hasattr(data,'specular_factor'):data.specular_factor=specular
        ob=bpy.data.objects.new(data.name,data);col.objects.link(ob)
        ob.parent=root;ob.location=loc
        ob.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
        for t,factor in envelope:
            if name=='裂口棱面扫光' and t>=17.10:factor=0
            data.energy=energy*factor;data.keyframe_insert('energy',frame=1+t*scene.render.fps)
        for fc in curves(data):
            for kp in fc.keyframe_points:
                kp.interpolation='BEZIER';kp.handle_left_type=kp.handle_right_type='AUTO_CLAMPED'
        ob['purpose']='Moving-angle optical reflection on existing physical glass; no overlay image or separate crack curves.'
        added.append(ob.name)
    # Late right-hand strip had become an isolated vertical white line absent
    # from the reference. Keep its early moving-facet function, then attenuate.
    right=bpy.data.objects['FINALE V3 • 随入射角变化的条形反射 1']
    for fc in curves(right.data):
        if fc.data_path!='energy':continue
        for kp in fc.keyframe_points:
            if kp.co.x>=1+15.58*scene.render.fps-.01:
                kp.co.y*=.035;kp.handle_left.y*=.035;kp.handle_right.y*=.035
        fc.update()
    # Isolation renders showed the long right-hand streak comes from the
    # tunnel's narrow area lights, not the three original finale lights.
    # Fade their energy only after the approach has reached the assembly;
    # keep all tunnel geometry and the same continuous camera trajectory.
    tunnel_strips=[]
    for ob in scene.objects:
        if ob.type!='LIGHT' or not ob.name.startswith('LIGHT • 玻璃窄条反射'):
            continue
        data=ob.data
        assert not any(fc.data_path=='energy' for fc in curves(data))
        base=data.energy
        for t,factor in [(0,1),(15.55,1),(16.10,0),(19.84,0)]:
            data.energy=base*factor
            data.keyframe_insert('energy',frame=1+t*scene.render.fps)
        for fc in curves(data):
            if fc.data_path=='energy':
                for kp in fc.keyframe_points:
                    kp.interpolation='BEZIER'
                    kp.handle_left_type=kp.handle_right_type='AUTO_CLAMPED'
        tunnel_strips.append(ob.name)
    # Broaden real front bevel bands only. Outer shared silhouette, hole,
    # parent/child motion and image coordinates remain source-linked.
    widened=0
    for ob in scene.objects:
        if not ob.name.startswith('FINALE_V3_SHARD_'):
            continue
        me=ob.data;n=len(me.vertices)//4
        assert len(me.vertices)==4*n
        # Front ring initially uses 0.9992 of the polygon radius. A physically
        # wider chamfer catches the local grazing light after assembly.
        ratio=.9965/.9992
        for v in me.vertices[:n]:
            v.co.x*=ratio;v.co.z*=ratio
        cx,cz=ob['source_uv_centroid']
        uv=me.uv_layers.active
        for loop in me.loops:
            if loop.vertex_index<n:
                co=uv.data[loop.index].uv
                co.x=cx+(co.x-cx)*ratio;co.y=cz+(co.y-cz)*ratio
        me.update();widened+=1
    scene['v31_finale_optics']='Local warm-neutral area reflection with decay and broader physical front chamfers; no added crack overlay.'
    return {'added_lights':added,'front_bevel_shards':widened,
            'added_light_energy_interval_seconds':[15.15,19.84],
            'stable_broad_fill_fraction':.15,
            'late_right_strip_energy_multiplier':.035,
            'tunnel_strip_lights_faded':len(tunnel_strips),
            'tunnel_strip_energy_fade_seconds':[15.55,16.10],
            'streak_source_evidence':'At reference 490, disabling the 52 tunnel narrow area lights removes the long streak; disabling the 36 wall fill lights or three original finale lights does not.',
            'geometry_scope':'Front bevel ring and its corresponding UV only; outer topology, actual hole, overlays and transforms unchanged.',
            'motion_scope':'No camera, shard position or shard rotation keyframes changed.',
            'remaining_limit':'Reference 468 retains more displaced center fragments; lighting alone cannot correct that timing difference.'}


if __name__=='__main__':
    import argparse,bpy,hashlib
    P=Path(__file__).resolve().parents[1]
    parser=argparse.ArgumentParser();parser.add_argument('--render',nargs='*',type=int,default=[])
    parser.add_argument('--folder',default='v31-finale-optics-r1');args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    baseline=Path(bpy.data.filepath);before=hashlib.sha256(baseline.read_bytes()).hexdigest()
    scene=next(s for s in bpy.data.scenes if s.name.startswith('BABEL V3'));bpy.context.window.scene=scene
    report=apply(scene);report['baseline_sha256']=before
    out=P/'qa'/args.folder;out.mkdir(parents=True,exist_ok=True)
    # Save candidate next to its report; never replace the baseline.
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'candidate.blend'))
    scene.render.resolution_percentage=50;scene.eevee.taa_render_samples=32;scene.render.use_sequencer=False
    for n in args.render:
        scene.frame_set((5*n+3)//6+1);scene.render.filepath=str(out/f'{n:04d}.png')
        bpy.ops.render.render(write_still=True,scene=scene.name)
    report['rendered_reference_frames']=args.render
    report['baseline_unchanged']=before==hashlib.sha256(baseline.read_bytes()).hexdigest()
    (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False))
