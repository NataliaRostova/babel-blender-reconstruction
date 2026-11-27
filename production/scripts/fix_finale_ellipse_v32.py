"""Remove the tunnel disk-light reflection crossing the assembled finale.

No object is hidden. Only the identified wall lights' late specular contribution
changes; their diffuse fill, energy, geometry and pre-finale appearance remain.
"""
from pathlib import Path
import json
import sys


def curves(owner):
    ad=owner.animation_data
    if not ad or not ad.action:
        return []
    return [fc for layer in ad.action.layers for strip in layer.strips
            for slot in ad.action.slots if strip.channelbag(slot)
            for fc in strip.channelbag(slot).fcurves]


def apply(scene):
    if scene.get('v32_ellipse_fix'):
        return {'already_applied':True}
    changed=[]
    for ob in scene.objects:
        if ob.type!='LIGHT' or not ob.name.startswith('LIGHT • 侧壁柔光'):
            continue
        data=ob.data
        assert data.type=='AREA' and data.shape=='DISK', ob.name
        assert hasattr(data,'specular_factor')
        assert not any(fc.data_path=='specular_factor' for fc in curves(data))
        original=float(data.specular_factor)
        for t,factor in [(0,1),(15.15,1),(15.60,0),(19.84,0)]:
            data.specular_factor=original*factor
            data.keyframe_insert('specular_factor',frame=1+t*scene.render.fps)
        fc=next(fc for fc in curves(data) if fc.data_path=='specular_factor')
        for kp in fc.keyframe_points:
            kp.interpolation='BEZIER'
            kp.handle_left_type=kp.handle_right_type='AUTO_CLAMPED'
        fc.update()
        # A newly animated parameter must exactly preserve the old value before
        # the late reflection handover; this is not a claim of visual QA.
        for f in [1,100,200,300,366,367,1+15.15*scene.render.fps]:
            assert abs(fc.evaluate(f)-original)<1e-7,(ob.name,f)
        changed.append({'object':ob.name,'original_specular_factor':original,
                        'diffuse_factor_unchanged':float(data.diffuse_factor)})
    assert len(changed)==36, len(changed)
    scene['v32_ellipse_fix']='Wall DISK area-light mirror image suppressed by late specular-only fade; no hidden geometry.'
    return {'identified_source':'36 LIGHT • 侧壁柔光 DISK area lights reflected in the assembled glass',
            'source_evidence':'qa/v32-ellipse-isolate/baseline.png versus no-walls.png at reference frame 485; no-newdisk.png retains the ellipse.',
            'changed_lights':changed,'changed_light_count':len(changed),
            'parameter':'specular_factor','fade_seconds':[15.15,15.60],
            'earliest_nonconstant_seconds':15.15,
            'unchanged_through_seconds':15.15,
            'diffuse_energy_geometry_visibility_unchanged':True,
            'limitation':'This correction removes an unrelated lamp reflection; it does not create the desired fracture-edge reflections.'}


if __name__=='__main__':
    import argparse,hashlib,bpy
    P=Path(__file__).resolve().parents[1]
    ap=argparse.ArgumentParser();ap.add_argument('--render',nargs='*',type=int,default=[478,481,483,485,488])
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    baseline=Path(bpy.data.filepath);before=hashlib.sha256(baseline.read_bytes()).hexdigest()
    scene=next(s for s in bpy.data.scenes if s.name.startswith('BABEL V3'));bpy.context.window.scene=scene
    report=apply(scene)
    out=P/'qa/v32-ellipse-fixed';out.mkdir(parents=True,exist_ok=True)
    scene.frame_set(404)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'candidate.blend'))
    scene.render.resolution_percentage=50;scene.eevee.taa_render_samples=24;scene.render.use_sequencer=False
    for n in args.render:
        scene.frame_set((5*n+3)//6+1);scene.render.filepath=str(out/f'{n:04d}.png')
        bpy.ops.render.render(write_still=True,scene=scene.name)
    report.update(baseline_sha256=before,baseline_unchanged=before==hashlib.sha256(baseline.read_bytes()).hexdigest(),rendered_reference_frames=args.render)
    (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False))
