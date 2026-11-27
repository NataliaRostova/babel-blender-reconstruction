"""Create isolated V3 builder/config without mutating the accepted V2 snapshot."""
from pathlib import Path
import json
P=Path(__file__).resolve().parents[1]
c=json.loads((P/'config/scene-v2.json').read_text('utf-8'))
c['revision']='v3-continuous-space-user-eight-point-rework-20261024'
c['tunnel']['speed']=16.0
c['tunnel']['rib_spacing']=2.0
c['tunnel']['roll_degrees']=[[8.4,-20],[9.4,-63],[10.,-88],[10.6,-121],[11.,-144],[11.6,-196],[12.,-217],[12.33,-250],[12.67,-280],[13.33,-312],[14.,-350],[14.33,-368],[14.67,-385],[15.07,-400],[19.84,-400]]
c['tunnel']['yaw_degrees']=[[8.4,0],[10.4,0],[11.0,4],[11.6,21],[12.2,59],[12.8,96],[13.4,127],[14.0,157],[14.6,176],[15.1,180],[19.84,180]]
(P/'config/scene-v3.json').write_text(json.dumps(c,ensure_ascii=False,indent=2),'utf-8')
s=(P/'scripts/build_scene_v2.py').read_text('utf-8')
s=s.replace('scene-v2.json','scene-v3.json').replace('from rework_tunnel import','from rework_tunnel_v3 import').replace('from rework_opening import','from rework_opening_v3 import').replace('from rework_finale import','from rework_finale_v3 import')
s=s.replace('BABEL V2','BABEL V3').replace('BABEL_Reconstruction_v2_delivery.blend','BABEL_Reconstruction_v3.blend').replace('manifest-v2.json','manifest-v3.json').replace('finale-v2-topology.json','finale-v3-topology.json').replace('renders/v2-keyframes','renders/v3-keyframes')
s=s.replace("S.render.motion_blur_shutter=0.30","S.render.motion_blur_shutter=0.10")
s=s.replace('range(-55,100)','range(-105,131)').replace('155组','236组').replace('(.12,250,2*hh)','(.12,480,2*hh)').replace('(2*hw,250,.12)','(2*hw,480,.12)')
s=s.replace('visible(o,8.4,15.16)','visible(o,8.15,19.84)')
s=s.replace('col,170,3.5','col,80,3.5')
s=s.replace("from refine_v2_hero_separation import refine as refine_hero\nrefine_hero(S)\n",'')
s=s.replace("marker('08 片尾组装',15.2,final_cam)","marker('08 隧道内片尾组装',15.07)")
s=s.replace("marker('09 片尾稳定',16.2)","marker('09 片尾稳定',15.9)")
s=s.replace("README-V2.md","README-V3.md").replace('qa/acceptance-v2.md','qa/acceptance-v3.md').replace('scripts/build_scene_v2.py','scripts/build_scene_v3.py')
s=s.replace("'V2 revised reconstruction; technical verification and visual differences in qa/acceptance-v3.md'","'V3 candidate: continuous-space rework; visual acceptance pending'")
s=s.replace("'Editable reconstruction; see qa/acceptance-v3.md for verified checks and limits'","'V3 work in progress; rendered comparison required'")
# Avoid touching V2 title derivatives while rebuilding new native title scenes.
s=s.replace('assets/titles-v2','assets/titles-v3')
(P/'assets/titles-v3').mkdir(exist_ok=True)
s=s.replace('year text, crack curves, reflected character, shards and particles','year text, persistent closed glass shards with shared UVs, reflected character and particles')
(P/'scripts/build_scene_v3.py').write_text(s,'utf-8')
print('V3 builder and configuration prepared')
