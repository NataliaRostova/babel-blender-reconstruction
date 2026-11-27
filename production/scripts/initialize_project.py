from pathlib import Path
import json, hashlib, shutil, urllib.request
from concurrent.futures import ThreadPoolExecutor
P=Path(__file__).resolve().parents[1]
ROOT=P.parent
for d in ['knowledge','config','assets/cg','assets/finale','assets/fonts','renders/keyframes','deliverables']:
    (P/d).mkdir(parents=True,exist_ok=True)
for f in ROOT.glob('*.jpg'):
    shutil.copy2(f,P/'assets/cg'/f.name)
shutil.copy2('C:/Windows/Fonts/simsun.ttc',P/'assets/fonts/simsun.ttc')
nodes=[
 {'id':'reference','type':'source','path':'../EXAMPLE.mp4','width':1920,'height':1080,'fps':30,'frames':595},
 {'id':'authorization','type':'user_decision','status':'accepted','text':'Production authorized. Overall fidelity prioritized; individual tunnel fragments may differ.'},
 {'id':'motion_model','type':'adopted_model','status':'accepted','camera_position':[0,0,0],'depth_axis':'+Y','tunnel_translation':'-Y','tunnel_roll':'negative Y, initially screen CCW','camera_yaw':'positive Z, overhead CCW, forward to side to backward','not_original_authoring_data':True},
 {'id':'cadence','type':'measurement','evidence':'../analysis/cadence_analysis.json','mapping':'unique_frame=(5*reference_frame+3)//6','unique_frames':496,'source_fps_status':'25fps inferred'},
 {'id':'opening','type':'shot','reference_frames':[0,144],'method':'procedural crystals, white flowers, layered lights, editable text'},
 {'id':'hero','type':'shot','reference_frames':[145,252],'method':'source CG shared UV, editable text, radial fracture'},
 {'id':'tunnel','type':'shot','reference_frames':[253,464],'method':'rectangular ribs, three independent global motion controls, seeded local shards'},
 {'id':'finale','type':'shot','reference_frames':[465,594],'method':'source illustration where available, editable assembly, timeline, floor and atmosphere','source_layers':'not yet obtained'},
 {'id':'runtime','type':'validation','status':'passed','evidence':'qa/runtime.json','scope':'EEVEE render, save and reopen; not artistic acceptance'},
 {'id':'visual_qa','type':'validation','status':'pending','method':'keyframe comparison, normal-speed playback, native Blender computer use'}
]
edges=[{'source':'reference','target':x,'relation':'observed_in'} for x in ['opening','hero','tunnel','finale','cadence']]
edges += [{'source':'authorization','target':'motion_model','relation':'adopts'},{'source':'motion_model','target':'tunnel','relation':'controls'}]
for f in sorted((P/'assets/cg').glob('*.jpg')):
    nodes.append({'id':f.stem,'type':'asset','path':str(f.relative_to(P)).replace('\\','/'),'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'origin':'user supplied','editable_content':'flattened illustration; geometry and animation editable'})
    edges.append({'source':f.stem,'target':'tunnel','relation':'textured_into'})
(P/'knowledge/graph.json').write_text(json.dumps({'directed':True,'multigraph':False,'graph':{'version':1,'date':'2026-10-21'},'nodes':nodes,'edges':edges},ensure_ascii=False,indent=2),encoding='utf-8')
(P/'knowledge/README.md').write_text('# 项目记忆图谱\n\ngraph.json 采用 node-link 形式。观测、用户采纳的模型、实际渲染与验收结果分开记录；未验收项目保持 pending。坐标 X 向右、Y 纵深、Z 向上。来源视频帧编号从 0 开始，工程帧编号从 1 开始。\n\n当前已正式开工，analysis/production-plan.md 中旧的“尚未开工”是历史阶段状态。\n',encoding='utf-8')
urls={'babel-rerun.png':'https://i0.hdslb.com/bfs/new_dyn/bd8a7e0a9b59f925460656fa6ac7edf2161775300.png','babel-official-banner.jpg':'https://web.hycdn.cn/announce/images/20240403/20c8057d19ee9f925aaee288e26d04df.jpg'}
def fetch(item):
    name,url=item; dest=P/'assets/finale'/name
    try:
        if not dest.exists():
            req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
            dest.write_bytes(urllib.request.urlopen(req,timeout=40).read())
        return {'file':name,'url':url,'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'status':'downloaded'}
    except Exception as e:return {'file':name,'url':url,'status':'unavailable','error':str(e)}
with ThreadPoolExecutor(max_workers=2) as pool:
    sources=list(pool.map(fetch,urls.items()))
(P/'assets/finale/sources.json').write_text(json.dumps(sources,indent=2),encoding='utf-8')
print(json.dumps(sources,indent=2))
