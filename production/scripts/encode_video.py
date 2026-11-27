from pathlib import Path
import json, argparse, subprocess, os, struct, zlib
P=Path(__file__).resolve().parents[1]
def concat_file_line(path):
    # FFconcat single-quoted tokens must close the quote before an escaped
    # apostrophe, then reopen it. Normalized slashes avoid Windows escapes.
    escaped=str(path).replace('\\','/').replace("'", "'\\''")
    return "file '"+escaped+"'"

ap=argparse.ArgumentParser();ap.add_argument('--folder',default='full');ap.add_argument('--output',default='BABEL_1080p.mp4')
ap.add_argument('--ffmpeg',default=os.environ.get('FFMPEG_PATH') or 'D:/app/ffmpeg/ffmpeg-2026-05-21-git-0857141823-essentials_build/bin/ffmpeg.exe',help='FFmpeg executable path; defaults to FFMPEG_PATH or the original workstation path')
args=ap.parse_args()
ffmpeg=Path(args.ffmpeg)
files=[];mapping=[]
checked=set()
def verify_png(path):
    # Validate every chunk, so an interrupted render cannot silently shorten output.
    with path.open('rb') as stream:
        if stream.read(8)!=b'\x89PNG\r\n\x1a\n':raise ValueError(f'Invalid PNG signature: {path}')
        while True:
            header=stream.read(8)
            if len(header)!=8:raise ValueError(f'Truncated PNG: {path}')
            size,kind=struct.unpack('>I4s',header);data=stream.read(size);crc=stream.read(4)
            if len(data)!=size or len(crc)!=4 or zlib.crc32(kind+data)!=struct.unpack('>I',crc)[0]:raise ValueError(f'Invalid PNG chunk: {path}')
            if kind==b'IEND':break
for n in range(595):
    f=(5*n+3)//6+1;path=P/'renders'/args.folder/f'{f:04d}.png'
    if not path.exists():raise FileNotFoundError(path)
    if path not in checked:verify_png(path);checked.add(path)
    files.append(concat_file_line(path)+"\nduration 0.03333333333333333")
    mapping.append({'reference_frame':n,'blender_frame':f})
files.append(concat_file_line(path))
lst=P/'renders'/f'{args.folder}-30fps.ffconcat';lst.write_text('ffconcat version 1.0\n'+'\n'.join(files)+'\n',encoding='utf-8')
# All PNGs are already rendered at output size. Reuse the original encoded mix.
out=P/'deliverables'/args.output
subprocess.run([str(ffmpeg),'-y','-xerror','-loglevel','warning','-safe','0','-r','30','-f','concat','-i',str(lst),'-i',str(P/'assets/audio/reference_mix.m4a'),'-map','0:v:0','-map','1:a:0','-c:v','libx264','-preset','slow','-crf','16','-pix_fmt','yuv420p','-r','30','-frames:v','595','-c:a','copy','-t','19.8333333333','-movflags','+faststart',str(out)],check=True)
(P/'qa/frame-map.json').write_text(json.dumps(mapping,indent=2),encoding='utf-8')
print(out)
