import bpy, sys, argparse, json, time
from pathlib import Path
P=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser();ap.add_argument('--scale',type=int,default=100);ap.add_argument('--start',type=int,default=1);ap.add_argument('--end',type=int,default=496);ap.add_argument('--step',type=int,default=1);ap.add_argument('--folder',default='full');ap.add_argument('--samples',type=int,default=32);ap.add_argument('--overwrite',action='store_true')
args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
s=next(s for s in bpy.data.scenes if s.name.startswith('BABEL'));bpy.context.window.scene=s
s.render.resolution_percentage=args.scale;s.eevee.taa_render_samples=args.samples;s.render.use_sequencer=False
folder=P/'renders'/args.folder;folder.mkdir(exist_ok=True,parents=True)
start=time.time();count=0
def complete_png(path):
    if not path.exists() or path.stat().st_size<32:return False
    with path.open('rb') as stream:
        signature=stream.read(8);stream.seek(-12,2);tail=stream.read()
    return signature==b'\x89PNG\r\n\x1a\n' and tail==b'\x00\x00\x00\x00IEND\xaeB`\x82'
for f in range(args.start,args.end+1,args.step):
    file=folder/f'{f:04d}.png'
    if complete_png(file) and not args.overwrite:continue
    s.frame_set(f);s.render.filepath=str(file);bpy.ops.render.render(write_still=True,scene=s.name);count+=1
    if count%20==0:print('PROGRESS',f,'seconds',round(time.time()-start,2),flush=True)
suffix='' if args.start==1 and args.end==496 else f'-{args.start:04d}-{args.end:04d}'
(P/'qa'/f'render-{args.folder}{suffix}.json').write_text(json.dumps({'frames_rendered':count,'range':[args.start,args.end,args.step],'scale':args.scale,'samples':args.samples,'overwrite':args.overwrite,'seconds':time.time()-start},indent=2),encoding='utf-8')
