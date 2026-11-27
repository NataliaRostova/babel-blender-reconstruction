import bpy
t=bpy.data.node_groups.new('test','CompositorNodeTree')
for kind in ['CompositorNodeAlphaOver','CompositorNodeGlare']:
 n=t.nodes.new(kind)
 print(kind,[(i.name,i.type,str(getattr(i,'default_value',None))) for i in n.inputs])
