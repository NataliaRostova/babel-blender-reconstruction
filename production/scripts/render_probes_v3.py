"""Render named reference-frame probes from the saved V3 project."""
import bpy,sys,argparse,json,time
from pathlib import Path
P=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser();ap.add_argument('--frames',nargs='+',type=int,default=[180,243,263,287,312,313,360,420,452,456,460,464,476]);ap.add_argument('--scale',type=int,default=50);ap.add_argument('--samples',type=int,default=32);ap.add_argument('--folder',default='v3-probes')
args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
s=next(s for s in bpy.data.scenes if s.name.startswith('BABEL V3'));bpy.context.window.scene=s
s.render.resolution_percentage=args.scale;s.eevee.taa_render_samples=args.samples;s.render.use_sequencer=False
folder=P/'qa'/args.folder;folder.mkdir(parents=True,exist_ok=True);start=time.time()
for n in args.frames:
    s.frame_set((5*n+3)//6+1);s.render.filepath=str(folder/f'{n:04d}.png');bpy.ops.render.render(write_still=True,scene=s.name)
(folder/'render.json').write_text(json.dumps({'reference_frames':args.frames,'seconds':time.time()-start,'scale':args.scale,'samples':args.samples}),encoding='utf-8')
