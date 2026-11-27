"""Read runtime capabilities without creating or saving a Blender project."""
import bpy
import json
from pathlib import Path

scene=bpy.context.scene
report={
    'version':bpy.app.version_string,
    'build_hash':bpy.app.build_hash.decode(),
    'background':bpy.app.background,
    'binary':bpy.app.binary_path,
    'python_import_bpy':'passed',
    'default_render_engine':scene.render.engine,
    'cycles_compiled':bpy.app.build_options.cycles,
    'runtime_capabilities':{
        'camera_dof':bool(scene.camera and hasattr(scene.camera.data,'dof')),
        'scene_render_motion_blur':hasattr(scene.render,'use_motion_blur'),
        'shader_image_texture':hasattr(bpy.types,'ShaderNodeTexImage'),
        'glare_node':hasattr(bpy.types,'CompositorNodeGlare'),
        'file_output_node':hasattr(bpy.types,'CompositorNodeOutputFile'),
        'geometry_nodes':hasattr(bpy.types,'GeometryNodeTree'),
    },
    'scope':'Read-only background Python diagnostic. No scene creation, no file save, no rendering, no add-on installation, no GPU render benchmark.'
}
Path(__file__).with_name('blender_runtime_probe.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
