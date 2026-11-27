"""Package only reviewable deliverables and reproducible sources, excluding caches."""
from pathlib import Path
import zipfile, hashlib, json
P=Path(__file__).resolve().parents[1]
roots=['assets','config','docs','knowledge','scripts','skills']
files=[P/'BABEL_Reconstruction.blend',P/'UI_edit_test_native.blend',P/'README.md',P/'Render.ps1',P/'deliverables/BABEL_1080p.mp4',P/'tools/dependencies.json']
for root in roots:
    files.extend(p for p in (P/root).rglob('*') if p.is_file() and '__pycache__' not in p.parts)
for name in ['acceptance.md','project-audit.json','video-audit.json','render-final.json','browser-qa.json','frame-map.json','comparison.png','review.html','corrupt-render-repair.json','independent-visual-review.md','package-audit.json']:
    path=P/'qa'/name
    if path.exists():files.append(path)
files.extend((P/'qa').glob('render-final-*.json'))
vendor=P/'tools/vendor'
files.extend(p for p in vendor.rglob('*') if p.is_file() and p.name.lower() in ['license','license.md','license.txt','readme.md'])
files=sorted(set(files));missing=[str(f) for f in files if not f.exists()]
if missing:raise FileNotFoundError(missing)
manifest=[{'path':str(p.relative_to(P)).replace('\\','/'),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in files]
(P/'deliverables/manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
out=P/'deliverables/BABEL_editable_package.zip'
with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for p in files:z.write(p,'BABEL/'+str(p.relative_to(P)).replace('\\','/'))
    z.write(P/'deliverables/manifest.json','BABEL/manifest.json')
with zipfile.ZipFile(out) as z:
    assert z.testzip() is None
print(json.dumps({'package':str(out),'files':len(files)+1,'bytes':out.stat().st_size},ensure_ascii=False))
