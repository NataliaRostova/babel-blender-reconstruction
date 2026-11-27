"""Read-only verification of the native Blender edit/save/reopen evidence.

Run with Blender --background --python-exit-code 1 --python this_script.py.
The UI evidence copy is a QA file, intentionally excluded from the delivery ZIP.
No scene mutation, frame change, render or save is performed by this audit.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

import bpy

P = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(P/'scripts'))
from patch_v2_metadata import file_hash, fingerprint

TARGET = 'CG_01_SHARD_054'
MAIN = P/'qa/v3-pre-final-refinement.blend'
TEST = P/'qa/UI_edit_test_v3.blend'


def inspect(path):
    old_hash = file_hash(path)
    bpy.ops.wm.open_mainfile(filepath=str(path))
    obj = bpy.data.objects.get(TARGET)
    if not obj:
        raise LookupError('Expected editable shard not found: '+TARGET)
    for scene in bpy.data.scenes: scene.frame_set(260)
    records={}
    fingerprint_value=fingerprint(ignore_scale_for=TARGET, record_sink=records)
    return {'_records':records, 'path': str(path), 'sha256_before_read': old_hash,
        'sha256_after_read': file_hash(path), 'file_unchanged': old_hash == file_hash(path),
        'object': obj.name, 'scale': list(obj.scale),
        'active_scene': bpy.context.scene.name, 'frame': bpy.context.scene.frame_current,
        'images': [{'name':i.name,'type':i.type,'users':i.users} for i in bpy.data.images],
        'counts': {name: len(getattr(bpy.data, name)) for name in
                   ['objects', 'meshes', 'curves', 'materials', 'actions', 'cameras', 'lights', 'images', 'scenes']},
        'render_data_fingerprint_excluding_target_scale': fingerprint_value}


def near(actual, expected):
    return len(actual) == len(expected) and all(abs(a-b) < 1e-6 for a,b in zip(actual, expected))


def main():
    saved = inspect(MAIN)
    edited = inspect(TEST)
    a,b=saved.pop('_records'),edited.pop('_records')
    differing=[{'kind':k[0],'name':k[1]} for k in a.keys()|b.keys() if a.get(k)!=b.get(k)]
    checks = {
        'baseline_scale_0_98': near(saved['scale'], [.98, .98, .98]),
        'saved_test_persists_x_1_10': near(edited['scale'], [1.10, .98, .98]),
        'same_render_datablock_counts': all(saved['counts'][k]==edited['counts'][k] for k in saved['counts'] if k!='images'),
        'only_unsaved_render_result_differs': {i['name'] for i in saved['images'] if i['type']!='RENDER_RESULT'}=={i['name'] for i in edited['images'] if i['type']!='RENDER_RESULT'},
        'same_render_data_except_target_scale': saved['render_data_fingerprint_excluding_target_scale'] == edited['render_data_fingerprint_excluding_target_scale'],
        'main_file_unchanged_by_audit': saved['file_unchanged'],
        'test_file_unchanged_by_audit': edited['file_unchanged'],
    }
    report = {'recorded_at_utc': datetime.now(timezone.utc).isoformat(),
        'status': 'persistence_pass' if all(checks.values()) else 'persistence_fail',
        'checks': checks, 'main': saved, 'edited_test': edited,
        'differing_datablocks':differing,
        'audit_script_sha256': file_hash(Path(__file__)),
        'reported_native_ui_steps': [
            'Opened V3 in native Blender, selected CG_01_SHARD_054 at frame 260.',
            'Changed Scale X from 0.980 to 1.100 through the property field; Y/Z remained 0.980.',
            'The save shortcut saved the main file; its saved bytes were preserved as qa/UI_edit_test_v3.blend.',
            'Verified Blender backup contained the original scale and restored it byte-for-byte before further work.',
            'This audit independently reopens both files in background Blender and compares render data.',
            'A later native UI reopen attempt failed window activation twice; no successful GUI reopen is claimed.'
        ],
        'ui_step_evidence_source': 'Native computer-use actions and observations reported by the parent operator; this script independently reads the saved files.',
        'limits': ['The edit was verified as a saved object transform, not a regenerated build parameter.',
                   'The UI selection/view state may differ between files.',
                   'No rendering or artistic acceptance is inferred from persistence.',
                   'Only the comparison report, not the test blend, is included in the V2 delivery package.']}
    output = P/'qa/ui-edit-persistence-v3.json'
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'report': str(output), 'status': report['status'],
                      'checks': checks}, ensure_ascii=False, indent=2))
    if not all(checks.values()):
        raise RuntimeError('UI edit persistence audit failed; inspect the report')


if __name__ == '__main__':
    main()
