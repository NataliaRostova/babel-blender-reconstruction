"""Increase visible fracture separation while preserving shared image topology."""
import math

def refine(scene):
    from refine_v2_petals import curves
    if scene.get('hero_separation_refinement'):
        return
    for ob in scene.objects:
        if not ob.name.startswith('HERO_V2_SHARD_'):
            continue
        cx,cz=ob['source_uv_centroid']
        old=max(.12,1-math.hypot(cx-.580,(cz-.435)*9/16)/.35)
        new=max(.22,1-math.hypot(cx-.580,(cz-.435)*9/16)/.45)
        for fc in curves(ob.animation_data.action):
            if fc.data_path not in ('location','rotation_euler'):
                continue
            pts=sorted(fc.keyframe_points,key=lambda kp:kp.co.x)
            origin=pts[0].co.y
            for i,kp in enumerate(pts):
                # onset-.04 -> onset+.09 -> 8.36 -> 8.48 -> 9.25
                if i not in (1,2):
                    continue
                factor=(3.0 if fc.data_path=='location' else 1.3)*new/old
                value=origin+(kp.co.y-origin)*factor
                delta=value-kp.co.y
                kp.co.y=value
                kp.handle_left.y+=delta
                kp.handle_right.y+=delta
    # Keep a thin local edge, so real overlap and gaps carry the fracture.
    for ob in scene.objects:
        if ob.name.startswith('HERO_V2_SEAM_'):
            ob.data.bevel_depth=.0035
    scene['hero_separation_refinement']='Irregular shard shifts and angular discontinuities at crack onset; same UV and native animation.'

if __name__=='__main__':
    import bpy,sys
    from pathlib import Path
    p=Path(__file__).resolve().parents[1]
    sys.path.insert(0,str(p/'scripts'))
    scene=next(s for s in bpy.data.scenes if s.name.startswith('BABEL V2'))
    refine(scene)
    scene.frame_set(260)
    if '--promote' in sys.argv:
        import hashlib,json
        target=p/'BABEL_Reconstruction_v2_delivery.blend'
        before=hashlib.sha256(target.read_bytes()).hexdigest()
        bpy.data.objects['CTRL • 主CG整体构图']['topology']='94 unequal branched fracture polygons; image, text and moving seams share the same UV partition.'
        scene['revision']='V2 revised reconstruction; technical verification and visual differences in qa/acceptance-v2.md'
        bpy.ops.wm.save_as_mainfile(filepath=str(target))
        (p/'qa/hero-separation-refinement-v2.json').write_text(json.dumps({'before_sha256':before,'after_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'affected_authoring_frames':[180,244],'reason':'Reviewed at reference frames 232/240/246; increase uneven offsets and reduce overlay-like uniform seams.'},indent=2),encoding='utf-8')
        sys.exit(0)
    # Candidate only; promotion follows visual review.
    bpy.ops.wm.save_as_mainfile(filepath=str(p/'qa/hero-separation-candidate-v2.blend'))
    scene.render.resolution_percentage=50
    scene.eevee.taa_render_samples=32
    for n in [232,240,246]:
        scene.frame_set((5*n+3)//6+1)
        scene.render.filepath=str(p/'qa'/('hero-separation-%d.png'%n))
        bpy.ops.render.render(write_still=True)
