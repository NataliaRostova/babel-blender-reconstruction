"""Create a separate V3.2 project from V3.1; never overwrite existing files."""
import argparse,hashlib,json,sys
from pathlib import Path
import bpy
P=Path(__file__).resolve().parents[1];sys.path.insert(0,str(P/'scripts'))
from refine_finale_glass_v32 import apply as glass_apply
from fix_finale_ellipse_v32 import apply as ellipse_apply

def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--input',type=Path,default=P/'BABEL_Reconstruction_v3_1.blend');ap.add_argument('--output',type=Path,default=P/'BABEL_Reconstruction_v3_2.blend')
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    src,dst=args.input.resolve(),args.output.resolve()
    if src==dst or dst.exists():raise FileExistsError('Output must be a new project path.')
    before=digest(src);bpy.ops.wm.open_mainfile(filepath=str(src))
    scene=next(s for s in bpy.data.scenes if s.name.startswith('BABEL V3'));bpy.context.window.scene=scene
    report={'source':str(src),'source_sha256':before,'ellipse':ellipse_apply(scene),'glass':glass_apply(scene)}
    scene['production_version']='V3.2';scene['acceptance_status']='See qa/acceptance-v32.md; construction is not visual acceptance.'
    scene.render.resolution_percentage=100;scene.render.filepath='//renders/v32-user/';scene.eevee.taa_render_samples=64;scene.render.use_sequencer=False;scene.frame_set(409)
    for txt in bpy.data.texts:
        if txt.name.startswith('START HERE'):
            body=txt.as_string().replace('README-V3.1.md','README-V3.2.md')
            txt.clear();txt.write(body+'\nV3.2: actual post-assembly gaps, slight non-coplanar seating, physical rim lighting, and tunnel DISK specular fade.\nLatest actual acceptance: qa/acceptance-v32.md. Older reports are historical evidence only.\n')
    bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(dst))
    report.update(output=str(dst),output_sha256=digest(dst),source_unchanged=digest(src)==before)
    assert report['source_unchanged']
    (P/'qa/build-manifest-v32.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print('V3.2 saved',report['output_sha256'])

if __name__=='__main__':main()
