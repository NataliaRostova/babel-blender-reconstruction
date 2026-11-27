"""V2 opening, petal transition and shared-topology hero fracture.

Integration: replace the old HERO block with ``globals().update(build_hero(globals()))``
and the old OPENING/WIPE blocks with ``globals().update(build_opening(globals()))``.
All source text, polygons, materials and keyframes remain native editable data.
This is a reference-guided reconstruction, not recovered original authoring data.
"""
import math
import random


def _animate_socket(socket, samples, frame):
    for t, value in samples:
        socket.default_value = value
        socket.keyframe_insert("default_value", frame=frame(t))


def _petal_shape(mesh, name, material, parent=None, bend=0.20):
    """A continuous curled petal: rounded outline, cupped edges and a thin shell."""
    vertices, faces = [], []
    rows, columns = 16, 6
    for j in range(rows + 1):
        t = j / rows
        half_width = 0.34 * max(0.025, math.sin(math.pi * t)) ** 0.72
        half_width *= 0.72 + 0.44 * t
        for i in range(columns + 1):
            across = 2 * i / columns - 1
            x = across * half_width + 0.05 * math.sin(t * math.pi)
            z = t - 0.47
            y = bend * (t - 0.22) ** 2 + 0.08 * across ** 2 * math.sin(math.pi * t)
            vertices.append((x, y, z))
    for j in range(rows):
        for i in range(columns):
            a = j * (columns + 1) + i
            faces.append((a, a + 1, a + columns + 2, a + columns + 1))
    ob = mesh(name, vertices, faces, material, parent)
    for polygon in ob.data.polygons:
        polygon.use_smooth = True
    shell = ob.modifiers.new("Petal thickness / 花瓣薄壳", "SOLIDIFY")
    shell.thickness = 0.0025
    shell.offset = 0
    return ob


def build_opening(ctx):
    import bpy
    from mathutils import Vector
    collection, empty, key = (ctx[n] for n in ("collection", "empty", "key"))
    mesh, shard, image_mat = (ctx[n] for n in ("mesh", "shard", "image_mat"))
    native_anim, visible, camera = (ctx[n] for n in ("native_anim", "visible", "camera"))
    material, light, frame = (ctx[n] for n in ("material", "light", "F"))
    rng = random.Random(2026102204)
    collection("04 • OPENING V2 / 推进、晶体与白花")
    opening_cam = camera("CAM • Opening", 42)
    # Positive Y is the viewing direction: distance to the background decreases.
    for t, y in [(0, -0.35), (1.4, 0.04), (3.2, 0.70), (4.8, 1.15)]:
        key(opening_cam, "location", t, (0, y, 0.55))
    native_anim(opening_cam)
    opening_cam["motion"] = "Push-in: camera Y -0.35 to +1.15; background Y=12. No reverse dolly."
    opening_cam.data.dof.use_dof = True
    for t, focus, aperture in [(0, 5.8, 0.70), (1.4, 9.3, 1.25), (3.2, 11.1, 3.0), (4.8, 10.65, 2.8)]:
        opening_cam.data.dof.focus_distance = focus
        opening_cam.data.dof.aperture_fstop = aperture
        opening_cam.data.dof.keyframe_insert("focus_distance", frame=frame(t))
        opening_cam.data.dof.keyframe_insert("aperture_fstop", frame=frame(t))

    bgroot = empty("CTRL • 开头背景纵深")
    bgroot.location = (0, 12, 0.55)
    bgmat = image_mat("crystal-background-v1.png")
    ob, _, _ = shard("OPENING • 晶体背景摄影层", [(0, 0), (1, 0), (1, 1), (0, 1)], 12.35 * 36 / 42 * 1.035, bgmat, bgroot)
    visible(ob, 0, 4.8)
    for node in bgmat.node_tree.nodes:
        if node.type == "EMISSION":
            _animate_socket(node.inputs[1], [(0, 0.38), (1.4, 0.76), (3.2, 0.97), (4.8, 1.0)], frame)

    plantmat = image_mat("white-flower-cutout-v1.png")
    nt = plantmat.node_tree
    tx = next(n for n in nt.nodes if n.type == "TEX_IMAGE")
    em = next(n for n in nt.nodes if n.type == "EMISSION")
    output = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    transparent = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(transparent.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], output.inputs["Surface"])
    alpha = nt.nodes.new("ShaderNodeMath")
    alpha.operation = "MULTIPLY"
    nt.links.new(tx.outputs["Alpha"], alpha.inputs[0])
    nt.links.new(alpha.outputs[0], mix.inputs[0])
    _animate_socket(alpha.inputs[1], [(0, 0), (1.65, 0.015), (2.1, 0.14), (2.6, 0.57), (3.15, 1), (4.8, 1)], frame)
    plantmat.surface_render_method = "DITHERED"
    plantroot = empty("CTRL • 白花独立图层")
    plantroot.location = (0.19, 11.8, 0.93)
    ob, _, _ = shard("OPENING • 透明白花", [(0, 0), (1, 0), (1, 1), (0, 1)], 11.8 * 36 / 42 * 0.76, plantmat, plantroot)
    visible(ob, 0, 4.8)
    for t, tilt, scale in [(0, -0.006, 0.78), (2.0, 0.003, 0.88), (3.4, -0.001, 0.97), (4.8, -0.004, 1.0)]:
        key(plantroot, "rotation_euler", t, (0, tilt, 0))
        key(plantroot, "scale", t, (scale, scale, scale))
    native_anim(plantroot)
    plantroot["source"] = "Reference-derived transparent illustration; native camera, focus, reveal and sway."

    def screen_text(name, body, px, py):
        obj = ctx["text_obj"](name, body, 0.005, (0, 0, 0), ctx["white"], opening_cam)
        width = 0.5 * 36 / opening_cam.data.lens
        obj.location = ((px - 0.5) * width, (0.5 - py) * width * 9 / 16, -0.5)
        obj.rotation_euler = (0, 0, 0)
        return obj

    # The existing compositor footer replaces these with sharp editable TITLE scenes.
    opening_text = screen_text("TEXT • 去看生命", "去看生命自绝望中苏醒", 0.257, 0.505)
    opening_text2 = screen_text("TEXT • 我想让你坚信", "……我想让你坚信", 0.336, 0.537)
    visible(opening_text, 1.4, 4.78)
    visible(opening_text2, 2.4, 4.78)

    collection("05 • WIPE V2 / 弯曲薄瓣与多簇流动")
    materials = []
    for i, color in enumerate([(0.92, 0.90, 0.81), (0.86, 0.85, 0.77), (0.97, 0.94, 0.85)]):
        mat = material("WIPE V2 • 花瓣薄壳 %02d" % i, color, 0, 0.46, 0.45)
        node = mat.node_tree.nodes.get("Principled BSDF")
        node.inputs["Subsurface Weight"].default_value = 0.12
        node.inputs["Sheen Weight"].default_value = 0.18
        materials.append(mat)
    # Staggered clusters replace the former 17 simultaneously moving pentagons.
    # Timing in reference frames: entry ~139, dense cover ~145-150, tail ~168.
    clusters = [(4.73, -0.28, 27), (4.82, 0.48, 30), (4.91, -0.62, 28),
                (5.01, 0.28, 31), (5.13, 0.68, 23), (5.28, -0.63, 19), (5.43, 0.0, 12)]
    index = 0
    for ci, (arrival, centre_z, count) in enumerate(clusters):
        root = empty("WIPE_CLUSTER_%02d • 簇与时间偏移" % ci)
        root["centre_pass_seconds"] = arrival
        for j in range(count):
            ob = _petal_shape(mesh, "WIPE_V2_PETAL_%03d" % index, materials[index % len(materials)], root, rng.uniform(0.12, 0.38))
            index += 1
            depth = rng.uniform(2.5, 5.0)
            z = centre_z + rng.gauss(0, 0.33)
            scale = rng.uniform(0.22, 0.52) * (1.12 if ci < 4 else 0.83)
            ob.scale = (scale * rng.uniform(0.72, 1.24), scale, scale)
            middle = arrival + rng.uniform(-0.055, 0.055)
            speed = rng.uniform(7.3, 10.4)
            drift = rng.uniform(-0.40, 0.34)
            for dt in [-0.42, 0, 0.47]:
                key(ob, "location", middle + dt, (dt * speed + rng.uniform(-0.14, 0.14), depth - dt * 0.75, z + dt * drift))
            base = (rng.uniform(-0.48, 0.48), rng.uniform(0, math.tau), rng.uniform(-0.30, 0.30))
            key(ob, "rotation_euler", middle - 0.42, base)
            key(ob, "rotation_euler", middle + 0.47, (base[0] + rng.uniform(-0.9, 0.9), base[1] + rng.uniform(-1.2, 1.2), base[2] + rng.uniform(-1, 1)))
            visible(ob, max(4.57, middle - 0.42), min(5.70, middle + 0.47))
            native_anim(ob, True)
    for name, loc, power, size in [("柔白正光", (-1, 0.5, 2.0), 25, 4.5), ("花瓣边缘光", (2.0, 4.5, 1.0), 35, 3.0)]:
        lamp = light("WIPE V2 • " + name, loc, (1, 0.94, 0.84), power, size, (0, 3.5, 0))
        visible(lamp, 4.57, 5.70)
    return {"opening_cam": opening_cam, "opening_text": opening_text, "opening_text2": opening_text2, "opening_petal_count": index}


def hero_partition(seed=9022):
    """Kinked, unequal glass fractures covering the complete image UV square.

    The reference-guided paths used by the finale supply long, branching edges;
    a monotone warp relocates their impact to (0.580, 0.435) in hero UV space.
    This is an adopted reconstruction, not a claim to recover the source mesh.
    The hero has no permanent hole: small irregular shards fill that region.
    Only standard-library code runs here, including in Blender's Python.
    """
    from rework_finale import FRACTURE_PATHS, fracture_cells

    raw = [cell["polygon"][:] for cell in fracture_cells(seed, hero=True)]
    hole = [path[0] for path in FRACTURE_PATHS]

    def cross(a, b, c):
        return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])

    def area(poly):
        return sum(a[0]*b[1]-b[0]*a[1]
                   for a, b in zip(poly, poly[1:]+poly[:1])) / 2

    # Ear clipping closes the irregular impact opening without concentric rings
    # or an equal-angle fan. Prefer well-proportioned ears over needle triangles.
    if area(hole) < 0:
        hole.reverse()
    while len(hole) > 3:
        ears = []
        for i, b in enumerate(hole):
            a, c = hole[i-1], hole[(i+1) % len(hole)]
            twice_area = cross(a, b, c)
            if twice_area <= 1e-7:
                continue
            others = [p for j, p in enumerate(hole)
                      if j not in ((i-1) % len(hole), i, (i+1) % len(hole))]
            if any(min(cross(a, b, p), cross(b, c, p), cross(c, a, p)) >= -1e-7
                   for p in others):
                continue
            score = twice_area / (math.dist(a, b)**2 + math.dist(b, c)**2
                                  + math.dist(c, a)**2)
            ears.append((score, i, [a, b, c]))
        if not ears:
            raise ValueError("Hero impact outline cannot be triangulated")
        _, index, triangle = max(ears)
        raw.append(triangle)
        hole.pop(index)
    raw.append(hole)

    # Each long crack has staggered transverse branches on its two sides.
    # Insert every shared T junction before warping, otherwise independently
    # transformed straight edges can disagree and leave accidental sliver gaps.
    vertices = sorted(set((round(x, 8), round(y, 8)) for poly in raw for x, y in poly))
    source_centre = (0.361, 0.652)  # Normalized source coordinates, top-left origin.
    target_centre = (0.580, 0.565)
    factors = [t*(1-s)/(s*(1-t)) for s, t in zip(source_centre, target_centre)]

    def warp(p):
        x, y = p[0]/1920, p[1]/1080
        x = factors[0]*x/(1+(factors[0]-1)*x)
        y = factors[1]*y/(1+(factors[1]-1)*y)
        return (round(x, 12), round(1-y, 12))

    # A canonical edge cache makes the curved-edge approximation identical on
    # both sides. The extra vertices follow the crack, not new fracture lines.
    edge_cache = {}

    def mapped_edge(a, b):
        reverse = a > b
        first, last = (b, a) if reverse else (a, b)
        cache_key = (first, last)
        if cache_key not in edge_cache:
            steps = max(1, math.ceil(math.dist(first, last)/65))
            points = [warp((first[0]+(last[0]-first[0])*i/steps,
                            first[1]+(last[1]-first[1])*i/steps))
                      for i in range(steps+1)]
            edge_cache[cache_key] = points
        points = edge_cache[cache_key]
        return list(reversed(points)) if reverse else points

    result = []
    for polygon in raw:
        contour = []
        polygon = [(round(x, 8), round(y, 8)) for x, y in polygon]
        for a, b in zip(polygon, polygon[1:]+polygon[:1]):
            dx, dy = b[0]-a[0], b[1]-a[1]
            squared_length = dx*dx+dy*dy
            if squared_length < 1e-12:
                continue
            nodes = [(0.0, a), (1.0, b)]
            for p in vertices:
                if p == a or p == b:
                    continue
                t = ((p[0]-a[0])*dx+(p[1]-a[1])*dy)/squared_length
                if 1e-9 < t < 1-1e-9 and abs(cross(a, b, p)) <= 1e-6*math.sqrt(squared_length):
                    nodes.append((t, p))
            nodes.sort()
            for (_, first), (_, last) in zip(nodes, nodes[1:]):
                contour.extend(mapped_edge(first, last)[:-1])
        clean = []
        for p in contour:
            if not clean or p != clean[-1]:
                clean.append(p)
        if len(clean) > 1 and clean[0] == clean[-1]:
            clean.pop()
        if area(clean) < 0:
            clean.reverse()
        result.append(clean)
    return result


def _hero_text_source(ctx):
    """Render native text only, then apply its UVs to every corresponding shard."""
    import bpy
    scene = bpy.data.scenes.new("TITLE_3 • 主CG文字源 / 与玻璃共用UV")
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 16
    scene.render.resolution_x = 2560
    scene.render.resolution_y = 1440
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    scene.world = ctx["W"]
    camera_data = bpy.data.cameras.new("HERO_TITLE_CAMERA")
    camera = bpy.data.objects.new("HERO_TITLE_CAMERA", camera_data)
    scene.collection.objects.link(camera)
    camera.location = (0, 0, 10)
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = 16
    scene.camera = camera
    ink = ctx["emission"]("TEXT V2 • 主CG深灰", (0.07, 0.065, 0.055))
    sources = []
    for index, (body, u, v, size) in enumerate([("我们仍可同行，", 0.548, 0.475, 0.154), ("在无尽花海中聆听", 0.560, 0.448, 0.136)]):
        curve = bpy.data.curves.new("HERO_TITLE_TEXT_%d • 编辑后重烘焙" % index, "FONT")
        curve.body = body
        curve.font = ctx["FONT"]
        curve.size = size
        curve.space_character = 1.1
        obj = bpy.data.objects.new("HERO_TITLE_TEXT_%d" % index, curve)
        scene.collection.objects.link(obj)
        obj.location = ((u - 0.5) * 16, (v - 0.5) * 9, 0)
        curve.materials.append(ink)
        sources.append(obj)
    target = ctx["P"] / "assets/titles/hero-lines-v2.png"
    target.parent.mkdir(exist_ok=True, parents=True)
    scene.render.filepath = str(target)
    bpy.ops.render.render(write_still=True, scene=scene.name)
    image = bpy.data.images.load(str(target), check_existing=True)
    image["source_scene"] = scene.name
    image["rebuild_note"] = "Render TITLE_3 then reload; UV projection splits text and artwork together."
    bpy.context.window.scene = ctx["S"]
    return image, sources


def build_hero(ctx):
    import bpy
    from mathutils import Vector
    collection, empty, key = (ctx[n] for n in ("collection", "empty", "key"))
    native_anim, visible, frame = (ctx[n] for n in ("native_anim", "visible", "F"))
    line, shard = ctx["line"], ctx["shard"]
    rng = random.Random(2026102203)
    collection("03 • HERO V2 / 共享拓扑与文字玻璃")
    hero = empty("CTRL • 主CG整体构图")
    for t, scale, tilt, z in [(4.8, 1, 0.069, -0.1), (5.4, 1.015, 0.069, -0.12), (7.2, 1.108, 0.029, -0.27), (8.4, 1.12, 0.025, -0.27)]:
        key(hero, "scale", t, (scale, scale, scale))
        key(hero, "rotation_euler", t, (0, tilt, 0))
        key(hero, "location", t, (0, 11, z))
    native_anim(hero)
    hero["topology"] = "94 unequal branched fracture polygons. Image, text, seams and released shards share one partition."
    hero_cam = ctx["camera"]("CAM • Hero", 50)
    hero_cam.data.dof.use_dof = True
    hero_cam.data.dof.focus_distance = 11
    hero_cam.data.dof.aperture_fstop = 3.2
    text_image, text_sources = _hero_text_source(ctx)
    hero_mat = ctx["image_mat"]("2-1000048981.jpg")
    nt = hero_mat.node_tree
    picture = next(n for n in nt.nodes if n.type == "TEX_IMAGE")
    output = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    title = nt.nodes.new("ShaderNodeTexImage")
    title.name = "EDITABLE_TITLE_SOURCE • TITLE_3"
    title.image = text_image
    title.interpolation = "Linear"
    multiply = nt.nodes.new("ShaderNodeMath")
    multiply.operation = "MULTIPLY"
    nt.links.new(title.outputs["Alpha"], multiply.inputs[0])
    _animate_socket(multiply.inputs[1], [(0, 0), (5.35, 0), (5.65, 1), (19.84, 1)], frame)
    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MIX"
    nt.links.new(multiply.outputs[0], mix.inputs[0])
    nt.links.new(picture.outputs["Color"], mix.inputs[1])
    nt.links.new(title.outputs["Color"], mix.inputs[2])
    surface = nt.nodes.new("ShaderNodeBsdfPrincipled")
    surface.name = "IMAGE ON GLASS • 图像层与镜面涂层"
    nt.links.new(mix.outputs[0], surface.inputs["Base Color"])
    nt.links.new(mix.outputs[0], surface.inputs["Emission Color"])
    surface.inputs["Emission Strength"].default_value = 0.93
    surface.inputs["Roughness"].default_value = 0.18
    surface.inputs["IOR"].default_value = 1.46
    surface.inputs["Coat Weight"].default_value = 0.55
    surface.inputs["Coat Roughness"].default_value = 0.09
    nt.links.new(surface.outputs[0], output.inputs["Surface"])
    glass = ctx["material"]("HERO V2 • 真实玻璃断面", (0.34, 0.40, 0.42), 0, 0.08)
    node = glass.node_tree.nodes.get("Principled BSDF")
    node.inputs["Transmission Weight"].default_value = 0.90
    node.inputs["IOR"].default_value = 1.46
    crackmat = ctx["emission"]("CRACK • 不规则断面暗边", (0.020, 0.022, 0.022))
    cracklight = ctx["emission"]("CRACK • 细短断面亮边", (0.74, 0.74, 0.68), 0.70)
    owned_edges = set()
    cells = hero_partition()
    for index, polygon in enumerate(cells):
        obj, cx, cz = shard("HERO_V2_SHARD_%03d" % index, polygon, 8.7, hero_mat, hero)
        obj.data.materials.append(glass)
        shell = obj.modifiers.new("Glass thickness / 玻璃厚度", "SOLIDIFY")
        shell.thickness = 0.018
        shell.offset = -1
        shell.material_offset = 1
        shell.material_offset_rim = 1
        bevel = obj.modifiers.new("Break edge highlight / 断面倒角", "BEVEL")
        bevel.width = 0.0025
        bevel.segments = 2
        origin = obj.location.copy()
        radius = math.hypot(cx - 0.580, (cz - 0.435) * 9 / 16)
        edge_radius = max(math.hypot(u - 0.580, (v - 0.435) * 9 / 16) for u, v in polygon)
        onset = min(8.13, 7.31 + 1.50 * edge_radius) + rng.uniform(-0.025, 0.035)
        for modifier in (shell, bevel):
            for t, enabled in [(0, False), (onset-.04, False), (onset, True)]:
                modifier.show_render = enabled
                modifier.keyframe_insert('show_render', frame=frame(t))
                modifier.show_viewport = enabled
                modifier.keyframe_insert('show_viewport', frame=frame(t))
        strength = max(0.12, 1 - radius / 0.35)
        # Small uneven translation makes the UV-fractured letters separate too.
        offset = Vector((rng.uniform(-0.015, 0.015) * strength,
                         -rng.uniform(0.008, 0.035) * strength,
                         rng.uniform(-0.013, 0.013) * strength))
        tilt = tuple(rng.uniform(-0.025, 0.025) * strength for _ in range(3))
        key(obj, "location", onset - 0.04, origin)
        key(obj, "rotation_euler", onset - 0.04, (0, 0, 0))
        key(obj, "location", onset + 0.09, origin + offset)
        key(obj, "rotation_euler", onset + 0.09, tilt)
        key(obj, "location", 8.36, origin + offset)
        key(obj, "rotation_euler", 8.36, tilt)
        delay = rng.uniform(0, 0.075)
        dx, dz = cx - 0.580, cz - 0.435
        key(obj, "location", 8.48 + delay, (origin.x + dx * 0.45, -0.30, origin.z + dz * 0.40))
        key(obj, "rotation_euler", 8.48 + delay, (tilt[0] * 2, tilt[1], tilt[2] * 2))
        key(obj, "location", 9.25 + delay, (origin.x + dx * 9.0 + rng.uniform(-0.4, 0.4), -rng.uniform(10, 17), origin.z + dz * 8.0))
        key(obj, "rotation_euler", 9.25 + delay, (rng.uniform(-2, 2), rng.uniform(-1.5, 1.5), rng.uniform(-2, 2)))
        visible(obj, 4.8, 9.7)
        native_anim(obj)
        obj["source_uv_centroid"] = [cx, cz]
        obj["crack_start_seconds"] = onset
        for ei, (a, b) in enumerate(zip(polygon, polygon[1:] + polygon[:1])):
            edge_key = tuple(sorted((tuple(round(v, 7) for v in a), tuple(round(v, 7) for v in b))))
            if edge_key in owned_edges:
                continue
            owned_edges.add(edge_key)
            # Outer picture perimeter isn't an internal crack.
            if any(abs(a[axis] - value) < 1e-6 and abs(b[axis] - value) < 1e-6 for axis in [0, 1] for value in [0, 1]):
                continue
            pa = Vector(((a[0] - cx) * 8.7, -0.006, (a[1] - cz) * 8.7 * 9 / 16))
            pb = Vector(((b[0] - cx) * 8.7, -0.006, (b[1] - cz) * 8.7 * 9 / 16))
            edge = line("HERO_V2_SEAM_%03d_%d" % (index, ei), [pa, pb], 0.0055, crackmat, obj)
            visible(edge, onset, 8.68)
            if rng.random() < 0.32 and edge_radius < 0.30:
                highlight = line("HERO_V2_EDGE_GLINT_%03d_%d" % (index, ei),
                                 [pa.lerp(pb, 0.13) + Vector((0, -0.002, 0)), pa.lerp(pb, 0.59) + Vector((0, -0.002, 0))],
                                 0.0016, cracklight, obj)
                visible(highlight, onset + 0.02, 8.68)
    return {"hero_cam": hero_cam, "hero": hero, "hero_mat": hero_mat,
            "crackmat": crackmat, "cracklight": cracklight,
            "hero_text": text_sources[0], "hero_text2": text_sources[1],
            "hero_partition_count": len(cells)}
