"""Advance the late glass closure and retain its reflected light after settling.

Runs once after build_finale, or patches an existing V3 into a separate file.
Only existing finale actions change. Earlier evaluated values are checked.
"""
import math


def curves(owner):
    ad = owner.animation_data
    if not ad or not ad.action:
        return []
    return [fc for layer in ad.action.layers for strip in layer.strips
            for slot in ad.action.slots if strip.channelbag(slot)
            for fc in strip.channelbag(slot).fcurves]


def refine():
    import bpy
    root = bpy.data.objects['CTRL • 片尾玻璃在隧道中的连续轨迹']
    if root.get('v3_finale_timing_refined'):
        return {'already_applied': True}
    samples = [f+d for f in range(1, 367) for d in (-.05, 0, .05)]
    changed = []
    for o in bpy.data.objects:
        if not o.name.startswith('FINALE_V3_SHARD_'):
            continue
        for fc in curves(o):
            if fc.data_path not in {'location', 'rotation_euler'}:
                continue
            before = [fc.evaluate(f) for f in samples]
            points = list(fc.keyframe_points)
            assert len(points) == 6
            # Preserve exact early Bezier handles. No earlier motion is retimed.
            handles = [(p.handle_left.copy(), p.handle_right.copy()) for p in points[:2]]
            for p, (left, right) in zip(points[:2], handles):
                p.handle_left_type = p.handle_right_type = 'FREE'
                p.handle_left, p.handle_right = left, right
            for i, delta in [(2, -2), (3, -3), (4, -2), (5, -1)]:
                points[i].co.x += delta
            fc.update()
            error = max(abs(a-fc.evaluate(f)) for a, f in zip(before, samples))
            assert error < 1e-5, (o.name, fc.data_path, error)
            changed.append({'object': o.name, 'path': fc.data_path, 'index': fc.array_index,
                            'early_max_error': error})
    for o in bpy.data.objects:
        if not o.name.startswith('FINALE V3 • 随入射角变化的条形反射 '):
            continue
        base = [1550, 1850, 1350][int(o.name.rsplit(' ', 1)[1])]*.49
        for fc in curves(o.data):
            before = [fc.evaluate(f) for f in samples]
            pts = list(fc.keyframe_points)
            for p in pts[:5]:
                left, right = p.handle_left.copy(), p.handle_right.copy()
                p.handle_left_type = p.handle_right_type = 'FREE'
                p.handle_left, p.handle_right = left, right
            for p in pts:
                if abs(p.co.x-397)<.6:  # F(15.82)
                    p.co.y = base*.30
                if abs(p.co.x-404)<.6:  # F(16.10)
                    p.co.y = base*.065
            p=fc.keyframe_points.insert(415, base*.012)
            p.interpolation='BEZIER';p.handle_left_type=p.handle_right_type='AUTO_CLAMPED'
            fc.update()
            error=max(abs(a-fc.evaluate(f)) for a,f in zip(before,samples))
            assert error<1e-5
            changed.append({'light':o.name,'early_max_error':error})
    root['v3_finale_timing_refined']=True
    return {'changed_curves':len(changed),'unchanged_samples':'author frames 1..366, offsets -0.05, 0, +0.05',
            'max_early_evaluation_error':max(r['early_max_error'] for r in changed),
            'rerender_from_author_frame':367,'details':changed}


if __name__=='__main__':
    import bpy,json,sys,hashlib
    from pathlib import Path
    P=Path(__file__).resolve().parents[1]
    source=Path(bpy.data.filepath)
    result=refine()
    result['source_sha256']=hashlib.sha256(source.read_bytes()).hexdigest()
    output=P/'qa/BABEL_v3_finale_candidate.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(output))
    result['candidate_sha256']=hashlib.sha256(output.read_bytes()).hexdigest()
    (P/'qa/finale-refinement-v3.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
