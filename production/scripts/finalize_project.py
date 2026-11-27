"""Refresh non-rendering delivery metadata without rebuilding the scene."""
import bpy
from pathlib import Path
P=Path(__file__).resolve().parents[1]
s=next(s for s in bpy.data.scenes if s.name.startswith('BABEL'));bpy.context.window.scene=s
s.render.resolution_percentage=100;s.render.filepath='//renders/manual/frame_';s.frame_set(260)
guide=bpy.data.texts.get('START HERE • 编辑说明')
guide.clear();guide.write((P/'README.md').read_text(encoding='utf-8'))
for image in bpy.data.images:
    if image.source=='FILE':
        if not image.packed_file:image.pack()
        image.filepath=bpy.path.relpath(image.filepath)
for font in bpy.data.fonts:
    if font.filepath and font.filepath!='<builtin>':font.filepath=bpy.path.relpath(font.filepath)
for sound in bpy.data.sounds:sound.filepath=bpy.path.relpath(sound.filepath)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.overlay.show_overlays=False
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.region_3d.view_camera_zoom=25
bpy.ops.wm.save_as_mainfile(filepath=str(P/'BABEL_Reconstruction.blend'))
