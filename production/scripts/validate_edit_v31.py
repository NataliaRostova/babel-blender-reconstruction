"""Background-only editable-project save/reopen check; never a GUI claim.

The delivered .blend is opened read-only, then a separate QA copy is saved.
Only CG_01_SHARD_054 Scale X is changed in that copy. No rendering occurs.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

import bpy

P = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(P/'scripts'))
from patch_v2_metadata import file_hash, fingerprint

TARGET = 'CG_01_SHARD_054'


def curves(owner):
    ad = owner.animation_data
    if not ad or not ad.action:
        return []
    action = ad.action
    if getattr(action, 'is_action_legacy', False):
        return list(action.fcurves)
    result = []
    for layer in action.layers:
        for strip in layer.strips:
            bag = strip.channelbag(ad.action_slot)
            if bag:
                result.extend(bag.fcurves)
    return result


def inspect():
    obj = bpy.data.objects.get(TARGET)
    if obj is None or obj.type != 'MESH':
        raise LookupError('Editable glass mesh not found: '+TARGET)
    for scene in bpy.data.scenes:
        scene.frame_set(260)
    channels = curves(obj)
    return {
        'object': obj.name,
        'scale': list(obj.scale),
        'vertices': len(obj.data.vertices),
        'polygons': len(obj.data.polygons),
        'uv_layers': [layer.name for layer in obj.data.uv_layers],
        'materials': [mat.name for mat in obj.data.materials if mat],
        'material_node_counts': {mat.name: len(mat.node_tree.nodes)
                                 for mat in obj.data.materials if mat and mat.node_tree},
        'action': obj.animation_data.action.name if obj.animation_data and obj.animation_data.action else None,
        'animated_channels': [{'path': fc.data_path, 'index': fc.array_index,
                              'keyframes': len(fc.keyframe_points)} for fc in channels],
        'counts': {name: len(getattr(bpy.data, name)) for name in
                   ['objects', 'meshes', 'curves', 'materials', 'actions', 'cameras', 'lights', 'scenes']},
        'render_data_fingerprint_excluding_target_scale': fingerprint(ignore_scale_for=TARGET),
    }


def near(actual, expected):
    return len(actual) == len(expected) and all(abs(a-b) < 1e-6 for a,b in zip(actual, expected))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--blend', type=Path, default=P/'BABEL_Reconstruction_v3_1.blend')
    ap.add_argument('--test-copy', type=Path, default=P/'qa/v31-edit-test.blend')
    ap.add_argument('--output', type=Path, default=P/'qa/edit-persistence-v31.json')
    args = ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    source, test = args.blend.resolve(), args.test_copy.resolve()
    if source == test:
        raise ValueError('The QA copy must not be the delivered source')
    test.relative_to((P/'qa').resolve())
    if test.exists():
        raise FileExistsError('Existing QA copy is preserved; specify a new --test-copy')
    source_hash = file_hash(source)
    bpy.ops.wm.open_mainfile(filepath=str(source))
    baseline = inspect()
    if not near(baseline['scale'], [.98, .98, .98]):
        raise ValueError('Unexpected starting scale; refusing an unreviewed edit')
    bpy.data.objects[TARGET].scale.x = 1.10
    test.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(test))
    test_hash = file_hash(test)
    bpy.ops.wm.open_mainfile(filepath=str(test))
    edited = inspect()
    checks = {
        'baseline_scale_0_98': near(baseline['scale'], [.98, .98, .98]),
        'saved_copy_reopens_with_x_1_10': near(edited['scale'], [1.10, .98, .98]),
        'editable_mesh_and_uv_preserved': baseline['vertices'] == edited['vertices'] > 0 and
            baseline['polygons'] == edited['polygons'] > 0 and
            baseline['uv_layers'] == edited['uv_layers'] and bool(edited['uv_layers']),
        'editable_material_nodes_preserved': baseline['materials'] == edited['materials'] and
            baseline['material_node_counts'] == edited['material_node_counts'] and bool(edited['material_node_counts']),
        'editable_animation_preserved': baseline['action'] == edited['action'] and
            baseline['animated_channels'] == edited['animated_channels'] and bool(edited['animated_channels']),
        'same_render_datablock_counts': baseline['counts'] == edited['counts'],
        'same_render_data_except_target_scale': baseline['render_data_fingerprint_excluding_target_scale'] ==
            edited['render_data_fingerprint_excluding_target_scale'],
        'delivered_source_bytes_unchanged': source_hash == file_hash(source),
        'QA_copy_bytes_unchanged_by_reopen': test_hash == file_hash(test),
    }
    report = {
        'recorded_at_utc': datetime.now(timezone.utc).isoformat(),
        'status': 'background_edit_persistence_pass' if all(checks.values()) else 'background_edit_persistence_fail',
        'method': 'Blender background Python: open source, modify a native object transform, save a separate QA copy, reopen and inspect.',
        'checks': checks,
        'source': str(source), 'source_sha256': source_hash,
        'test_copy': str(test), 'test_copy_sha256': test_hash,
        'baseline': baseline, 'reopened_copy': edited,
        'audit_script_sha256': file_hash(Path(__file__)),
        'limits': ['This is not a native GUI interaction test.',
                   'The transform edit is native scene data, not a regenerated build parameter.',
                   'No rendering, playback or visual acceptance is inferred.',
                   'The QA test .blend is excluded from the delivery package.'],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'report': str(args.output), 'status': report['status'], 'checks': checks}, ensure_ascii=False, indent=2))
    if not all(checks.values()):
        raise RuntimeError('Background edit persistence check failed; inspect the report')


if __name__ == '__main__':
    main()
