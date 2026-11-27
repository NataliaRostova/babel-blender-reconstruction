"""Read-only proof that V3.2's prefix has the same authored render inputs.

This validates scene data and animation over frames 1..350 +/- 0.05. It does not
render pixels, certify visual similarity, or save either project. Prefix reuse
is limited to the exact project hashes recorded in the resulting report.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

import bpy

P = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(P/'scripts'))
from patch_v2_metadata import fingerprint, scalar_rna

SHARD = 'FINALE_V3_SHARD_'
WALL = 'LIGHT • 侧壁柔光'
NEW_LIGHT = 'FINALE V3.2 • '
FRONT = 'FINALE V3 • 图像夹层 / 介电清漆与动态反射'
RIM = 'FINALE V3 • 切口斜面 / 光学棱边'
MATERIAL_CHANNELS = {
    FRONT: ['Specular IOR Level', 'Coat Weight'],
    RIM: ['Transmission Weight', 'Roughness', 'Specular IOR Level'],
}
LOW, HIGH = .95, 350.05
TOL = 1e-7


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def curves(owner):
    ad = getattr(owner, 'animation_data', None)
    if not ad or not ad.action:
        return []
    if getattr(ad.action, 'is_action_legacy', False):
        return list(ad.action.fcurves)
    slot = ad.action_slot
    return [fc for layer in ad.action.layers for strip in layer.strips
            if strip.channelbag(slot) for fc in strip.channelbag(slot).fcurves]


def signature(fc):
    def clean(block):
        # Selection and visibility in the curve editor are not render inputs.
        return {k:v for k,v in scalar_rna(block).items()
                if k not in {'select', 'hide', 'select_control_point',
                             'select_left_handle', 'select_right_handle'}}
    return [clean(fc), [clean(p) for p in fc.keyframe_points],
            [clean(p) for p in fc.sampled_points], [clean(m) for m in fc.modifiers]]


def animation_map():
    result = {}
    for owner_type, owners in [('object', bpy.data.objects), ('light', bpy.data.lights),
                               ('camera', bpy.data.cameras), ('key', bpy.data.shape_keys)]:
        for owner in owners:
            for fc in curves(owner):
                result[(owner_type, owner.name, fc.data_path, fc.array_index)] = signature(fc)
    for owner_type, owners in [('material', bpy.data.materials), ('world', bpy.data.worlds)]:
        for owner in owners:
            if owner.node_tree:
                for fc in curves(owner.node_tree):
                    result[(owner_type, owner.name, fc.data_path, fc.array_index)] = signature(fc)
    return result


def normalize_frame():
    for s in bpy.data.scenes:
        s.frame_set(1)


def static_records():
    result = {}
    fingerprint(record_sink=result)
    result = {k:v for k,v in result.items() if k[0] != 'action'}
    # Creating a shape key changes the UI's selected key, not rendering. The
    # actual key values, zero influence and basis data are checked below.
    for (kind, name), value in result.items():
        if kind == 'object':
            # These writable convenience matrices cache evaluated parent
            # transforms even while objects are hidden. Authored loc/rot/scale,
            # delta transforms, constraints and parent inverse remain checked.
            for derived in ['matrix_world', 'matrix_local', 'matrix_basis', 'dimensions']:
                value[0].pop(derived, None)
        if kind == 'object' and name.startswith(SHARD):
            value[0].pop('active_shape_key_index', None)
    return result


def expected_constants():
    result = {}
    for ob in bpy.data.objects:
        if ob.name.startswith(SHARD):
            for path in ['scale', 'delta_rotation_euler', 'delta_location']:
                for i, value in enumerate(getattr(ob, path)):
                    result[('object', ob.name, path, i)] = float(value)
        if ob.name.startswith('CG_MICRO_'):
            for i,value in enumerate(ob.delta_location):
                result[('object',ob.name,'delta_location',i)] = float(value)
        if ob.type == 'LIGHT' and ob.name.startswith(WALL):
            result[('light', ob.data.name, 'specular_factor', 0)] = float(ob.data.specular_factor)
    for name, sockets in MATERIAL_CHANNELS.items():
        mat = bpy.data.materials[name]
        bsdf = mat.node_tree.nodes.get('Principled BSDF')
        for name_socket in sockets:
            socket = bsdf.inputs[name_socket]
            result[('material', name, socket.path_from_id('default_value'), 0)] = float(socket.default_value)
    return result


def constant_interval(fc, expected):
    """Bezier convex-hull test on every overlapping segment plus extrapolation."""
    pts = list(fc.keyframe_points)
    if fc.modifiers or fc.sampled_points or not pts:
        return False
    near = lambda y: abs(float(y)-expected) <= TOL
    if LOW < pts[0].co.x and (fc.extrapolation != 'CONSTANT' or not near(pts[0].co.y)):
        return False
    if HIGH > pts[-1].co.x and (fc.extrapolation != 'CONSTANT' or not near(pts[-1].co.y)):
        return False
    for a, b in zip(pts, pts[1:]):
        if b.co.x < LOW or a.co.x > HIGH:
            continue
        if not near(a.co.y):
            return False
        if a.interpolation == 'CONSTANT':
            continue
        if not near(b.co.y):
            return False
        if a.interpolation == 'BEZIER':
            if not near(a.handle_right.y) or not near(b.handle_left.y):
                return False
        elif a.interpolation != 'LINEAR':
            return False
    return True


def audit(baseline, revised):
    hashes = {'baseline': sha(baseline), 'revised': sha(revised)}
    bpy.ops.wm.open_mainfile(filepath=str(baseline))
    normalize_frame()
    old_static = static_records()
    old_anim = animation_map()
    constants = expected_constants()
    old_coords = {o.name: [tuple(v.co) for v in o.data.vertices]
                  for o in bpy.data.objects if o.name.startswith(SHARD)}

    bpy.ops.wm.open_mainfile(filepath=str(revised))
    normalize_frame()
    new_static = static_records()
    new_anim = animation_map()
    static_differences = [list(k) for k,v in old_static.items() if new_static.get(k) != v]
    curve_differences = [list(k) for k,v in old_anim.items() if new_anim.get(k) != v]
    def explain(a,b,path=''):
        found=[]
        if type(a)!=type(b):return [[path,a,b]]
        if isinstance(a,dict):
            for k in a.keys()|b.keys():
                if a.get(k)!=b.get(k):found.extend(explain(a.get(k),b.get(k),path+'/'+str(k)))
        elif isinstance(a,list):
            if len(a)!=len(b):return [[path+'/length',len(a),len(b)]]
            for i,(x,y) in enumerate(zip(a,b)):
                if x!=y:found.extend(explain(x,y,path+'/'+str(i)))
        elif a!=b:return [[path,a,b]]
        return found[:12]
    diff_examples={'static':[{'record':k,'details':explain(old_static[tuple(k)],new_static.get(tuple(k)))} for k in static_differences[:3]],
                   'curves':[{'record':k,'details':explain(old_anim[tuple(k)],new_anim.get(tuple(k)))} for k in curve_differences[:3]]}
    removed = [list(k) for k in old_static if k not in new_static]
    additions = [k for k in new_static if k not in old_static]
    unexpected_static = [list(k) for k in additions if not
                         (k[0] in {'object', 'AreaLight'} and k[1].startswith(NEW_LIGHT))]
    shards = [o for o in bpy.data.objects if o.name.startswith(SHARD)]
    shape_checks = []
    for o in shards:
        keys = o.data.shape_keys
        good = (keys is not None and keys.use_relative and len(keys.key_blocks)==2
                and [tuple(v.co) for v in keys.reference_key.data] == old_coords[o.name]
                and [tuple(v.co) for v in o.data.vertices] == old_coords[o.name])
        shape_checks.append(good)
        if keys:
            for key in keys.key_blocks:
                if key != keys.reference_key:
                    constants[('key', keys.name, key.path_from_id('value'), 0)] = 0.
    new_lights = [o for o in bpy.data.objects if o.name.startswith(NEW_LIGHT)]
    for o in new_lights:
        constants[('light', o.data.name, 'energy', 0)] = 0.
    channels = []
    for owner_type, owners in [('object', bpy.data.objects), ('light', bpy.data.lights), ('key', bpy.data.shape_keys)]:
        for owner in owners:
            channels.extend((owner_type, owner.name, fc) for fc in curves(owner))
    for mat in bpy.data.materials:
        if mat.node_tree:
            channels.extend(('material', mat.name, fc) for fc in curves(mat.node_tree))
    new_channels = [(kind,name,fc) for kind,name,fc in channels
                    if (kind,name,fc.data_path,fc.array_index) not in old_anim]
    unexpected_curves = []
    analytic_failures = []
    sampled_failures = []
    max_error = 0.
    samples = [f+sub for f in range(1,351) for sub in [-.05,0,.05]]
    for kind, name, fc in new_channels:
        identity = (kind,name,fc.data_path,fc.array_index)
        if identity not in constants:
            unexpected_curves.append(list(identity));continue
        expected = constants[identity]
        if not constant_interval(fc, expected):
            analytic_failures.append(list(identity))
        error = max(abs(fc.evaluate(f)-expected) for f in samples)
        max_error = max(max_error,error)
        if error>TOL:
            sampled_failures.append({'channel':list(identity),'max_error':error})
    checks = {
        'baseline_existing_static_render_records_unchanged_at_frame_1': not static_differences,
        'all_original_animation_curves_unchanged': not curve_differences,
        'no_original_datablocks_removed': not removed,
        'only_expected_new_light_objects_and_data': not unexpected_static and len(new_lights)==3,
        'all_162_shard_mesh_bases_and_uv_records_unchanged': len(shards)==162 and all(shape_checks)
            and not any(k[0]=='mesh' for k in static_differences),
        'new_animated_channels_match_expected_scope': not unexpected_curves,
        'all_new_curves_constant_over_continuous_prefix_interval': not analytic_failures,
        'all_new_curves_equal_baseline_at_1050_time_samples': not sampled_failures,
        'both_blend_files_unchanged': sha(baseline)==hashes['baseline'] and sha(revised)==hashes['revised'],
    }
    return {
        'recorded_at_utc':datetime.now(timezone.utc).isoformat(),
        'baseline':str(baseline), 'baseline_sha256':hashes['baseline'],
        'revised':str(revised), 'revised_sha256':hashes['revised'],
        'status':'pass_authored_prefix_equivalence' if all(checks.values()) else 'fail',
        'checks':checks, 'author_frame_reuse_range':[1,350], 'continuous_validated_interval':[LOW,HIGH],
        'sampled_times_per_channel':len(samples), 'new_animated_channels_checked':len(new_channels),
        'maximum_sampled_parameter_error':max_error,
        'counts':{'original_static_records':len(old_static),'original_animation_curves':len(old_anim),
                  'shards':len(shards),'new_lights':len(new_lights)},
        'exceptions':{'static_differences':static_differences,'original_curve_differences':curve_differences,
                      'removed_records':removed,'unexpected_static_additions':unexpected_static,
                      'unexpected_new_curves':unexpected_curves,'analytic_failures':analytic_failures,
                      'sampled_failures':sampled_failures},
        'difference_examples':diff_examples,
        'scope':'Authored render-input equivalence. Original geometry/UV, cameras, tunnel, constraints, nodes and original curves are compared at normalized frame 1; all new influences are analytically constant and numerically sampled across the prefix. Shape-key Basis is identical, influence is zero, added lamps have zero energy. No GPU pixel render or visual acceptance is claimed.',
        'allowed_nonrender_difference':'Selected shape-key index on the 162 modified meshes is a UI editing state and is excluded.'
    }


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--baseline',type=Path,default=P/'BABEL_Reconstruction_v3_1.blend')
    ap.add_argument('--blend',type=Path,default=P/'BABEL_Reconstruction_v3_2.blend')
    ap.add_argument('--output',type=Path,default=P/'qa/prefix-v32.json')
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    report=audit(a.baseline.resolve(),a.blend.resolve())
    a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'status':report['status'],'checks':report['checks'],'counts':report['counts'],
                      'difference_counts':{k:len(v) for k,v in report['exceptions'].items()},
                      'examples':report['difference_examples']},ensure_ascii=False))
    if not all(report['checks'].values()):raise SystemExit(1)


if __name__=='__main__':main()
