from pathlib import Path
import urllib.request, json, zipfile, io, hashlib

ROOT=Path(__file__).resolve().parents[1]
def get(url):
    return urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'ReferenceMotionReconstruction/1.0'}),timeout=45).read()

sha='5a3618fccb2d982d0dd61e7a1879912c3100073b'
out=ROOT/'tools'/'vendor'/('mcp-for-blender-'+sha[:7]);out.mkdir(parents=True,exist_ok=True)
try:
    data=get('https://api.github.com/repos/ahujasid/mcp-for-blender/zipball/'+sha)
    archive=zipfile.ZipFile(io.BytesIO(data))
    for info in archive.infolist():
        rel=Path(*Path(info.filename).parts[1:])
        if not rel.parts:continue
        target=(out/rel).resolve()
        if not target.is_relative_to(out.resolve()):raise ValueError('Invalid archive member')
        if info.is_dir():target.mkdir(parents=True,exist_ok=True)
        else:
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(archive.read(info))
    status={'repository':'https://github.com/ahujasid/mcp-for-blender','commit':sha,'acquisition':'GitHub API archive; Git transport failed','archive_sha256':hashlib.sha256(data).hexdigest(),'path':str(out.relative_to(ROOT)),'executed':False}
    print('Repository archive extracted',flush=True)
except Exception as e:
    status={'repository':'https://github.com/ahujasid/mcp-for-blender','commit':sha,'error':str(e),'executed':False}

(ROOT/'tools'/'dependencies.json').write_text(json.dumps({'mcp_for_blender':status,'renderer':'Installed Blender 5.2.2 LTS / bpy','analysis':'Installed OpenCV / NumPy / Pillow','skill':'reference-motion-reconstruction, installed globally','scope':'No third-party installer executed; primary automation uses bpy.'},indent=2),encoding='utf-8')
docs=ROOT/'tools'/'docs';docs.mkdir(exist_ok=True)
sources={
 'mesh-api':'https://docs.blender.org/api/current/bpy.types.Mesh.html',
 'compositor-change':'https://developer.blender.org/docs/release_notes/5.0/compositor/',
 'ffmpeg-filters':'https://ffmpeg.org/ffmpeg-filters.html',
 'networkx-node-link':'https://networkx.org/documentation/stable/reference/readwrite/generated/networkx.readwrite.json_graph.node_link_data.html'}
records=[]
for name,url in sources.items():
    try:
        data=get(url); (docs/(name+'.html')).write_bytes(data)
        records.append({'name':name,'url':url,'file':name+'.html','sha256':hashlib.sha256(data).hexdigest(),'status':'downloaded'})
    except Exception as e:records.append({'name':name,'url':url,'status':'unavailable','error':str(e)})
    print('Document',name,records[-1]['status'],flush=True)
(docs/'sources.json').write_text(json.dumps(records,indent=2),encoding='utf-8')
