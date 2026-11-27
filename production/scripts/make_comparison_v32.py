"""Original, V3.2 recreation, then synchronized side-by-side: 59.5 seconds."""
import hashlib
import json
from pathlib import Path
import subprocess

P=Path(__file__).resolve().parents[1]
FF=Path(r'D:\app\ffmpeg\ffmpeg-2026-05-21-git-0857141823-essentials_build\bin\ffmpeg.exe')
original=P/'assets/reference/EXAMPLE.mp4'
replica=P/'deliverables/BABEL_v3_2_1440p.mp4'
out=P/'deliverables/BABEL_v3_2_comparison_1440p.mp4'
work=P/'qa/comparison-v32';work.mkdir(exist_ok=True)
font=Path('C:/Windows/Fonts/msyh.ttc')
assert font.is_file()
if out.exists():raise FileExistsError(out)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(replica)==json.loads((P/'qa/delivery-version-v32.json').read_text(encoding='utf-8'))['video_sha256']
before={str(p.relative_to(P)):sha(p) for p in [original,replica]}
def filterpath(p):return str(p.resolve()).replace('\\','/').replace(':',r'\:').replace("'",r"\'")
def label(text,x,y,size=34):
    return f"drawtext=fontfile='{filterpath(font)}':text='{text}':fontcolor=white:fontsize={size}:x={x}:y={y}"
def full(i,text):
    return (f'[{i}:v]fps=30,trim=end_frame=595,setpts=PTS-STARTPTS,'
            'scale=2560:1440:flags=lanczos,setsar=1,'
            'drawbox=x=40:y=40:w=350:h=72:color=black@0.58:t=fill,'
            +label(text,62,58)+f'[full{i}]')
graph=[full(0,'01  原版'),full(1,'02  复刻 V3.2'),
    '[2:v]fps=30,trim=end_frame=595,setpts=PTS-STARTPTS,scale=1280:720:flags=lanczos,setsar=1[left]',
    '[3:v]fps=30,trim=end_frame=595,setpts=PTS-STARTPTS,scale=1280:720:flags=lanczos,setsar=1[right]',
    '[left][right]hstack=inputs=2,pad=2560:1440:0:360:color=0x101619,'
        +label('03  同步对照','(w-text_w)/2',168,48)+','
        +label('原版',40,294,34)+','+label('复刻 V3.2',1320,294,34)+','
        'drawbox=x=1279:y=360:w=2:h=720:color=0x465155:t=fill[pair]',
    '[full0][full1][pair]concat=n=3:v=1:a=0[video]',
    '[0:a]aresample=48000,apad,atrim=end_sample=952000,asetpts=N/SR/TB,asplit=3[a0][a1][a2]',
    '[a0][a1][a2]concat=n=3:v=0:a=1[audio]']
filters=work/'filters.ffscript';filters.write_text(';\n'.join(graph),encoding='utf-8')
metadata=work/'chapters.ffmeta'
metadata.write_text(';FFMETADATA1\ntitle=BABEL - Original, Recreation, Comparison\n'+''.join(
    f'[CHAPTER]\nTIMEBASE=1/30\nSTART={start}\nEND={end}\ntitle={title}\n'
    for start,end,title in [(0,595,'原版'),(595,1190,'复刻 V3.2'),(1190,1785,'左右同步对照')]),encoding='utf-8')
tmp=work/'comparison.partial.mp4'
cmd=[str(FF),'-y','-hide_banner','-loglevel','warning',
    '-i',str(original),'-i',str(replica),'-i',str(original),'-i',str(replica),
    '-f','ffmetadata','-i',str(metadata),'-filter_complex_threads','4',
    '-filter_complex_script',str(filters),'-map','[video]','-map','[audio]',
    '-map_metadata','4','-map_chapters','4','-c:v','libx264','-preset','medium','-crf','18',
    '-threads','8','-pix_fmt','yuv420p','-r','30','-frames:v','1785',
    '-c:a','aac','-b:a','256k','-ar','48000','-t','59.5','-movflags','+faststart',str(tmp)]
subprocess.run(cmd,check=True)
assert all(sha(P/p)==h for p,h in before.items())
tmp.replace(out)
report={'output':str(out.relative_to(P)),'sha256':sha(out),'bytes':out.stat().st_size,
    'resolution':[2560,1440],'fps':30,'expected_frames':1785,'expected_duration_seconds':59.5,
    'sections':[{'title':'原版','start_seconds':0,'end_seconds':595/30},
                {'title':'复刻 V3.2','start_seconds':595/30,'end_seconds':1190/30},
                {'title':'左右同步对照','start_seconds':1190/30,'end_seconds':1785/30}],
    'audio':'One reference mix per section, padded to exact frame duration; never double-mixed in side-by-side.',
    'original_assets_unchanged':True,'source_hashes':before,'validation':'Encoding completed; decode and visual QA recorded separately.'}
(work/'build.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))
