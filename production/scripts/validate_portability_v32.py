"""Check a copied V3.2 packed project; never save or change either blend.

Copy only BABEL_Reconstruction_v3_2.blend into qa/relocated-v32, then run:
Blender --background qa/relocated-v32/BABEL_Reconstruction_v3_2.blend
  --python-exit-code 1 --python scripts/validate_portability_v32.py
  -- BABEL_Reconstruction_v3_2.blend
This renders three 640x360 diagnostic frames; it is not visual approval.
"""
import bpy, hashlib, json, sys
from pathlib import Path

root = Path(bpy.data.filepath).parent
source = Path(sys.argv[sys.argv.index('--')+1]).resolve()
scene = next(s for s in bpy.data.scenes if s.name.startswith('BABEL V3'))
bpy.context.window.scene = scene
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
source_before = sha(source)
relocated_before = sha(Path(bpy.data.filepath))
if root.name != 'relocated-v32':
    raise ValueError('V3.2 portability check requires a separate qa/relocated-v32 folder')
if source == Path(bpy.data.filepath).resolve():
    raise ValueError('Run on a separate copied project, not the source file')
files = [im for im in bpy.data.images if im.source == 'FILE']
fonts = [f for f in bpy.data.fonts if f.filepath != '<builtin>']
sounds = list(bpy.data.sounds)
scene.frame_set(260)
target = bpy.data.objects.get('CG_01_SHARD_054')
if target is None:
    target = next(o for o in bpy.data.objects if o.name.startswith('CG_01') and '054' in o.name)
checks = {
    'relocated_bytes_equal_source': sha(Path(bpy.data.filepath)) == sha(source),
    'no_external_assets_copied': not (root/'assets').exists(),
    'all_file_images_packed': all(bool(im.packed_file) for im in files),
    'all_fonts_packed': all(bool(f.packed_file) for f in fonts),
    'all_sounds_packed': all(bool(s.packed_file) for s in sounds),
    'image_paths_relative': all(im.filepath.startswith('//') for im in files),
    'scene_output_paths_relative': all(s.render.filepath.startswith('//') for s in bpy.data.scenes),
    'tested_shard_base_scale_preserved': all(abs(v-.98)<1e-5 for v in target.scale),
}
scene.render.resolution_percentage = 25
scene.eevee.taa_render_samples = 16
renders=[]
for frame in [390,404,426]:
    scene.frame_set(frame)
    out=root/('relocated-%04d.png'%frame)
    scene.render.filepath=str(out)
    bpy.ops.render.render(write_still=True)
    renders.append({'frame':frame,'file':out.name,'bytes':out.stat().st_size,'sha256':sha(out)})
checks['three_frames_rendered']=all(r['bytes']>10000 for r in renders)
checks['source_blend_unchanged'] = sha(source) == source_before
checks['relocated_blend_unchanged'] = sha(Path(bpy.data.filepath)) == relocated_before
report={'source_sha256':sha(source),'relocated_sha256':sha(Path(bpy.data.filepath)),
        'relocated_folder':str(root),'status':'pass' if all(checks.values()) else 'fail',
        'checks':checks,'packed_counts':{'images':len(files),'fonts':len(fonts),'sounds':len(sounds)},
        'target':{'name':target.name,'scale':list(target.scale)},'renders':renders,
        'scope':'Same machine, different folder, packed blend only; 640x360 preview renders. Not a different OS/GPU test. Original project is not saved or modified.'}
(root.parent/'portability-v32.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print('PORTABILITY', report['status'])
if not all(checks.values()): raise RuntimeError('Portability checks failed')
