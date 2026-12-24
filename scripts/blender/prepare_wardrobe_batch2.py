"""Rebuild currently wearable clothes to Sakura dress / pigtail density.

Opens only assets/blender/wardrobe/sakura-c.blend. Does not rebuild P1.13,
does not overwrite preview GLBs, and does not refine the Sakura princess dress.
Uses the same construction language as sakura.py: dense folded sheets, layered
hems, cloth thickness, trim strokes, satin bows, hair locks, and SakuraTint.
"""
from math import atan2, cos, pi, sin, tau
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector


root = Path(__file__).resolve().parents[2]
source = root / 'assets/blender/wardrobe/sakura-c.blend'
p113 = root / 'assets/blender/p1.13/sakura-c.blend'

BATCH2_COLLECTIONS = (
    'HeadwearStrawhat',
    'DressRaincoat',
    'TopPajama',
    'BottomPajama',
    'ShoesSneaker',
    'ShoesRainboot',
    'ShoesSlipper',
    'BackJetpack',
    'HandWand',
    'HandPlush',
    'HandLollipop',
)
REMAKE_COLLECTIONS = ('DressAlt', 'HairAlt', 'ShoesAlt')


def fail(message):
    raise RuntimeError(message)


if Path(bpy.data.filepath).resolve() != source.resolve():
    fail(f'请打开工作副本 {source.relative_to(root)}，不要改 P1.13 原工程')
if source.resolve() == p113.resolve():
    fail('工作副本不能指向 P1.13 原工程')


def srgb(code):
    return tuple((value / 255) ** 2.2 for value in bytes.fromhex(code))


def ensure_collection(name):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def replace_collection_objects(col):
    for obj in list(col.objects):
        data = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if data is not None and data.users == 0:
            if isinstance(data, bpy.types.Mesh):
                bpy.data.meshes.remove(data)
            elif isinstance(data, bpy.types.Curve):
                bpy.data.curves.remove(data)


def material(name, code, rough=0.48, metal=0.0, sheen=0.0, coat=0.0, emit=0.0, tint=False):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True
    color = (*srgb(code), 1)
    mat.diffuse_color = color
    tree = mat.node_tree
    shader = next((node for node in tree.nodes if node.type == 'BSDF_PRINCIPLED'), None)
    if shader is None:
        raise RuntimeError(f'材质 {name} 缺少 Principled BSDF')
    shader.inputs['Base Color'].default_value = color
    shader.inputs['Roughness'].default_value = rough
    shader.inputs['Metallic'].default_value = metal
    if 'Sheen Weight' in shader.inputs:
        shader.inputs['Sheen Weight'].default_value = sheen
        if sheen:
            shader.inputs['Sheen Tint'].default_value = (1.0, 0.82, 0.74, 1)
    if 'Coat Weight' in shader.inputs:
        shader.inputs['Coat Weight'].default_value = coat
        if coat:
            shader.inputs['Coat Roughness'].default_value = max(0.08, rough * 0.45)
    if emit:
        shader.inputs['Emission Color'].default_value = color
        shader.inputs['Emission Strength'].default_value = emit
    for link in list(shader.inputs['Base Color'].links):
        tree.links.remove(link)
    pigment = next((node for node in tree.nodes if node.type == 'ATTRIBUTE' and node.attribute_name == 'SakuraTint'), None)
    if tint:
        if pigment is None:
            pigment = tree.nodes.new('ShaderNodeAttribute')
            pigment.attribute_name = 'SakuraTint'
            pigment.location = (-340, 320)
        tree.links.new(pigment.outputs['Color'], shader.inputs['Base Color'])
    elif pigment is not None:
        tree.nodes.remove(pigment)
    mat.use_backface_culling = False
    return mat


def mesh_object(name, mat, verts, faces, col, smooth=True):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.materials.append(mat)
    for poly in mesh.polygons:
        poly.use_smooth = smooth
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def recalc(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def solidify(obj, thickness):
    if thickness <= 0:
        return obj
    modifier = obj.modifiers.new('布厚', 'SOLIDIFY')
    modifier.thickness = thickness
    modifier.offset = 1.0
    modifier.use_rim = True
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    obj.select_set(False)
    return obj


def spline(keys, time):
    keys = np.asarray(keys, float)
    step = time * (len(keys) - 1)
    index = min(int(step), len(keys) - 2)
    blend = step - index
    before, start, end, after = [keys[max(0, min(len(keys) - 1, index + offset))] for offset in (-1, 0, 1, 2)]
    return start + 0.5 * blend * (end - before + blend * (2 * before - 5 * start + 4 * end - after + blend * (3 * (start - end) + after - before)))


def paint(obj, mode='cloth', folds=12, origin=(0.0, 0.0), z0=0.0, z1=1.0, axis=None, rainbow=False):
    mesh = obj.data
    base = np.array(mesh.materials[0].diffuse_color, dtype=np.float32)
    colors = np.tile(base, (len(mesh.vertices), 1))
    ox, oy = origin
    for index, vertex in enumerate(mesh.vertices):
        point = vertex.co
        if axis is None:
            along = 0.0 if z1 == z0 else max(0.0, min(1.0, (point.z - z0) / (z1 - z0)))
            angle = atan2(point.x - ox, -(point.y - oy))
        else:
            head, tail = axis
            span = tail - head
            denom = span.length_squared or 1e-8
            along = max(0.0, min(1.0, (point - head).dot(span) / denom))
            radial = (point - head) - span * along
            angle = atan2(radial.x, -radial.y)
        fold = 0.5 + 0.5 * cos(folds * angle + 0.35 * sin(along * pi))
        edge = abs(sin(angle))
        if mode == 'vinyl':
            shadow = 0.16 * (1.0 - along) ** 2 + 0.10 * (1.0 - fold)
            highlight = 0.34 * fold ** 2 * (0.35 + 0.65 * max(0.0, -sin(angle)))
            colors[index, :3] *= 1.0 - shadow
            colors[index, :3] += highlight * np.array((0.22, 0.20, 0.10))
        elif mode == 'straw':
            weave = 0.5 + 0.5 * sin(36 * angle + 11 * along) * sin(22 * along - 7 * angle)
            shadow = 0.18 * (1.0 - fold) + 0.08 * weave
            colors[index, :3] *= 1.02 - shadow
            colors[index, :3] += weave * 0.06
        elif mode == 'hair':
            fiber = 0.5 + 0.5 * sin(21 * angle + 6 * along)
            gleam = 0.26 * fold ** 3 * (0.4 + 0.6 * fiber)
            shadow = 0.30 * (1.0 - along) ** 1.4 + 0.12 * (1.0 - fiber)
            colors[index, :3] *= 1.05 - shadow
            colors[index, :3] += gleam * np.array((0.18, 0.10, 0.07))
        elif mode == 'fur':
            grain = 0.5 + 0.5 * sin(27 * angle + 13 * along) * sin(11 * along)
            colors[index, :3] *= 0.92 + 0.10 * grain - 0.12 * (1.0 - along)
            colors[index, :3] += 0.04 * fold
        elif mode == 'candy' or rainbow:
            band = (angle / tau + along * 2.4) % 1.0
            palette = (
                (1.00, 0.42, 0.55),
                (1.00, 0.72, 0.28),
                (0.45, 0.82, 0.55),
                (0.42, 0.70, 0.98),
                (0.72, 0.52, 0.96),
            )
            slot = band * (len(palette) - 1)
            left = int(slot)
            right = min(len(palette) - 1, left + 1)
            mix = slot - left
            rgb = np.array(palette[left]) * (1.0 - mix) + np.array(palette[right]) * mix
            shine = 0.18 * fold ** 4
            colors[index, :3] = rgb * (0.82 + 0.18 * fold) + shine
        elif mode == 'metal':
            highlight = 0.42 * fold ** 3
            colors[index, :3] *= 0.78 + 0.22 * fold
            colors[index, :3] += highlight * np.array((0.35, 0.32, 0.22))
        else:
            shadow = 0.22 * (1.0 - along) ** 2 + 0.18 * (1.0 - fold) + 0.08 * edge ** 2
            sheen = fold ** 3 * (0.25 + 0.75 * max(0.0, -sin(angle)))
            colors[index, :3] *= 1.0 - shadow
            colors[index, :3] += sheen * np.array((0.20, 0.12, 0.11))
        colors[index, :3] = np.clip(colors[index, :3], 0.0, 1.4)
        colors[index, 3] = 1.0
    existing = mesh.color_attributes.get('SakuraTint')
    if existing is not None:
        mesh.color_attributes.remove(existing)
    layer = mesh.color_attributes.new(name='SakuraTint', type='FLOAT_COLOR', domain='POINT')
    layer.data.foreach_set('color', colors.astype(np.float32).ravel())
    return obj


def sheet(name, mat, rows, cols, sample, col, loop=True, thickness=0.0, smooth=True):
    stride = cols if loop else cols + 1
    verts = [tuple(sample(row / rows, col_i / cols)) for row in range(rows + 1) for col_i in range(stride)]
    faces = []
    for row in range(rows):
        for col_i in range(cols):
            start = row * stride + col_i
            end = row * stride + (col_i + 1) % stride
            faces.append((start, start + stride, end + stride, end))
    obj = mesh_object(name, mat, verts, faces, col, smooth)
    recalc(obj)
    if thickness:
        solidify(obj, thickness)
    return obj


def folded_lathe(name, mat, rings, col, folds=16, cols=112, scallop=0.0, thickness=0.008, center=(0.0, 0.0), mode='cloth'):
    keys = []
    for ring in rings:
        z, rx, ry = ring[:3]
        ripple = ring[3] if len(ring) > 3 else 0.012
        keys.append((z, rx, ry, ripple))
    rows = max(12, (len(keys) - 1) * 6)

    def sample(time, around):
        z, rx, ry, ripple = spline(keys, time)
        angle = tau * around
        wave = ripple * cos(folds * angle + 0.4 * sin(time * pi))
        hem = scallop * (time ** 3) * cos(folds * angle)
        return (
            center[0] + (rx + wave) * sin(angle),
            center[1] - (ry + wave) * cos(angle),
            z + hem,
        )

    obj = sheet(name, mat, rows, cols, sample, col, True, thickness)
    paint(obj, mode=mode, folds=folds, origin=center, z0=keys[0][0], z1=keys[-1][0])
    return obj


def folded_tube(name, mat, points, radius, col, folds=8, cols=32, thickness=0.006, mode='cloth', taper=0.82):
    pts = [Vector(point) for point in points]
    samples = []
    steps = max(10, (len(pts) - 1) * 8)
    for index in range(steps + 1):
        samples.append(Vector(spline([(p.x, p.y, p.z) for p in pts], index / steps)[:3]))
    verts = []
    faces = []
    for index, point in enumerate(samples):
        if index == 0:
            tangent = (samples[1] - samples[0]).normalized()
        elif index == len(samples) - 1:
            tangent = (samples[-1] - samples[-2]).normalized()
        else:
            tangent = (samples[index + 1] - samples[index - 1]).normalized()
        helper = Vector((1.0, 0.0, 0.0)) if abs(tangent.x) < 0.86 else Vector((0.0, 1.0, 0.0))
        side = tangent.cross(helper).normalized()
        up = side.cross(tangent).normalized()
        along = index / max(1, len(samples) - 1)
        rad = radius * (1.0 - (1.0 - taper) * along)
        for step in range(cols):
            angle = tau * step / cols
            wave = 1.0 + 0.07 * cos(folds * angle + along * 2.2)
            offset = (side * cos(angle) + up * sin(angle)) * rad * wave
            verts.append(tuple(point + offset))
    for row in range(len(samples) - 1):
        for step in range(cols):
            a = row * cols + step
            b = row * cols + (step + 1) % cols
            c = (row + 1) * cols + (step + 1) % cols
            d = (row + 1) * cols + step
            faces.append((a, b, c, d))
    obj = mesh_object(name, mat, verts, faces, col, True)
    recalc(obj)
    if thickness:
        solidify(obj, thickness)
    paint(obj, mode=mode, folds=folds, axis=(samples[0], samples[-1]), z0=samples[0].z, z1=samples[-1].z)
    return obj


def tube(name, mat, points, radius, col, cols=12, mode='cloth'):
    return folded_tube(name, mat, points, radius, col, folds=0, cols=cols, thickness=0.0, taper=1.0, mode=mode)


def stroke(name, mat, points, radius, col, cyclic=False, mode='cloth'):
    path = list(points)
    if cyclic and path:
        path = path + [path[0]]
    return tube(name, mat, path, radius, col, cols=10, mode=mode)


def gem(name, mat, center, size, col, mode='metal'):
    def sample(time, around):
        angle = tau * around
        return (
            center[0] + size[0] * sin(pi * time) * sin(angle),
            center[1] + size[1] * sin(pi * time) * cos(angle),
            center[2] - size[2] * cos(pi * time),
        )

    obj = sheet(name, mat, 14, 24, sample, col, True, 0.0)
    paint(obj, mode=mode, folds=6, origin=(center[0], center[1]), z0=center[2] - size[2], z1=center[2] + size[2])
    return obj


def star_prism(name, mat, center, outer, inner, depth, col):
    cx, cy, cz = center
    verts = []
    faces = []
    layers = 5
    for layer in range(layers):
        y = cy - depth * 0.5 + depth * layer / (layers - 1)
        scale = 1.0 - 0.18 * abs(layer - (layers - 1) / 2) / ((layers - 1) / 2)
        for index in range(10):
            angle = -pi / 2 + index * pi / 5
            radius = (outer if index % 2 == 0 else inner) * scale
            verts.append((cx + radius * cos(angle), y, cz + radius * sin(angle)))
    for layer in range(layers - 1):
        base = layer * 10
        nxt = (layer + 1) * 10
        for index in range(10):
            follow = (index + 1) % 10
            faces.append((base + index, base + follow, nxt + follow, nxt + index))
    faces.append(tuple(range(9, -1, -1)))
    faces.append(tuple(range((layers - 1) * 10, layers * 10)))
    obj = mesh_object(name, mat, verts, faces, col, True)
    recalc(obj)
    paint(obj, mode='metal', folds=5, origin=(cx, cy), z0=cz - outer, z1=cz + outer)
    return obj


def lock(name, mat, control, col, ratio=0.56, grooves=True, axis=(0.0, 1.0, 0.0), strand=None):
    keys = np.array(control, float)
    steps = max(10, (len(keys) - 1) * 7)
    frames = []
    axis_v = Vector(axis)
    for time in np.linspace(0.0, 1.0, steps + 1):
        center = spline(keys, float(time))
        ahead = spline(keys, min(1.0, float(time) + 0.001))
        behind = spline(keys, max(0.0, float(time) - 0.001))
        tangent = Vector((ahead[0] - behind[0], ahead[1] - behind[1], ahead[2] - behind[2]))
        if tangent.length < 1e-8:
            tangent = Vector((0.0, 0.0, -1.0))
        else:
            tangent.normalize()
        across = tangent.cross(axis_v)
        if across.length < 1e-6:
            across = tangent.cross(Vector((1.0, 0.0, 0.0)))
        across.normalize()
        normal = across.cross(tangent).normalized()
        frames.append((Vector(center[:3]), across * center[3], normal * center[3] * ratio))

    def surface(time, around):
        center, across, normal = frames[min(len(frames) - 1, round(time * steps))]
        angle = around * tau
        volume = 1.0
        if grooves:
            volume += 0.017 * cos(9 * angle + time * 4) + 0.009 * sin(14 * angle - time * 5)
        point = center + (across * sin(angle) + normal * cos(angle)) * volume
        return tuple(point)

    obj = sheet(name, mat, steps, 48 if grooves else 20, surface, col, True, 0.0)
    paint(obj, mode='hair', folds=9, axis=(frames[0][0], frames[-1][0]), z0=frames[0][0].z, z1=frames[-1][0].z)
    if grooves and strand is not None:
        for index, offset in enumerate((-0.14, -0.065, 0.07, 0.095, 0.41, 0.54)):
            path = []
            for time in np.linspace(0.0, 1.0, steps + 1):
                point = Vector(surface(float(time), offset + 0.038 * sin(float(time) * 5 + offset)))
                path.append(tuple(point))
            stroke(f'{name}丝{index}', strand, path, 0.0036, col, mode='hair')
    return obj


def ribbon_bow(prefix, mat, lining, col, center, scale=1.0, facing=-1.0):
    cx, cy, cz = center

    def loop(sign):
        def sample(time, around):
            angle = tau * around
            flare = sin(pi * time) ** 0.72
            pinch = (1.0 - time) ** 1.4
            fold = -cos(2 * pi * (sin(angle) - 0.09 * time)) * flare * (1.0 - time)
            x = sign * scale * (0.010 + 0.092 * time + 0.012 * flare + 0.006 * cos(angle) * time)
            y = facing * scale * (0.012 + 0.034 * flare * cos(angle) + 0.010 * time + 0.008 * fold)
            z = scale * ((0.020 + 0.036 * time) * sin(angle) - 0.006 * time + 0.004 * fold)
            return (cx + x * (1.0 - 0.35 * pinch), cy + y, cz + z * (1.0 - 0.45 * pinch))

        return sample

    for sign, suffix in ((-1, ''), (1, '.001')):
        wing = sheet(f'{prefix}翼{suffix}', mat, 36, 48, loop(sign), col, True, 0.004)
        paint(wing, mode='cloth', folds=8, origin=(cx, cy), z0=cz - 0.06 * scale, z1=cz + 0.06 * scale)
        stroke(
            f'{prefix}滚边{suffix}',
            lining,
            [loop(sign)(1.0, index / 48) for index in range(48)],
            0.0028 * scale,
            col,
            cyclic=True,
        )

        def tail(time, across, sign=sign):
            offset = across * 2.0 - 1.0
            drape = sin(pi * time)
            return (
                cx + sign * scale * (0.012 + 0.034 * time + offset * (0.014 + 0.018 * time)),
                cy + facing * scale * (0.008 + 0.014 * time + 0.006 * drape * sin(offset * 4 + time * 2)),
                cz - scale * (0.012 + 0.086 * time) + scale * 0.014 * offset * time,
            )

        ribbon = sheet(f'{prefix}尾{suffix}', mat, 24, 20, tail, col, False, 0.0035)
        paint(ribbon, mode='cloth', folds=6, origin=(cx, cy), z0=cz - 0.11 * scale, z1=cz)
        for edge in (0.0, 1.0):
            stroke(
                f'{prefix}绸边{suffix}{int(edge)}',
                lining,
                [tail(index / 24, edge) for index in range(25)],
                0.0024 * scale,
                col,
            )
        stroke(
            f'{prefix}尾尖{suffix}',
            lining,
            [tail(1.0, index / 16) for index in range(17)],
            0.0024 * scale,
            col,
        )

    def knot(time, around):
        x = 2.0 * time - 1.0
        roll = 1.0 - 0.22 * x ** 6 + 0.06 * cos(2 * pi * x)
        angle = tau * around
        return (
            cx + 0.018 * scale * x,
            cy + facing * 0.016 * scale * roll * cos(angle),
            cz - 0.016 * scale * roll * sin(angle),
        )

    knot_obj = sheet(f'{prefix}心', mat, 20, 36, knot, col, True, 0.003)
    paint(knot_obj, mode='cloth', folds=6, origin=(cx, cy), z0=cz - 0.02 * scale, z1=cz + 0.02 * scale)
    gem(f'{prefix}结心', lining, (cx, cy + facing * 0.014 * scale, cz), (0.012 * scale, 0.008 * scale, 0.012 * scale), col)


def flower(prefix, mat, center, radius, col, angle=0.0, tilt=0.35, core=None):
    outward = Vector((sin(angle), -cos(angle), 0.0))
    right = Vector((cos(angle), sin(angle), 0.0))
    normal = (outward * cos(tilt) + Vector((0.0, 0.0, 1.0)) * sin(tilt)).normalized()
    down = normal.cross(right).normalized()
    origin = Vector(center)
    for index in range(5):
        phase = index * tau / 5
        petal_dir = right * sin(phase) - down * cos(phase)
        across = right * cos(phase) + down * sin(phase)

        def petal(time, around, petal_dir=petal_dir, across=across):
            width = sin(pi * time) ** 0.6 * (0.24 + 0.30 * time)
            length = time - 0.085 * time ** 5 * (2.718281828 ** (-14 * sin(around * tau) ** 2))
            cup = 0.16 * time + 0.18 * time ** 4 + 0.12 * width * cos(around * tau)
            point = origin + radius * (petal_dir * length + across * width * sin(tau * around) + normal * cup)
            return tuple(point)

        petal_obj = sheet(f'{prefix}瓣{index}', mat, 14, 16, petal, col, True, 0.0)
        paint(petal_obj, mode='cloth', folds=5, origin=(center[0], center[1]), z0=center[2] - radius, z1=center[2] + radius)
    if core is not None:
        gem(f'{prefix}蕊', core, tuple(origin + normal * 0.24 * radius), (radius * 0.24, radius * 0.16, radius * 0.24), col, mode='metal')


def leaf(name, mat, origin, direction, length, col):
    start = Vector(origin)
    delta = Vector(direction)
    if delta.length < 1e-8:
        delta = Vector((0.0, -1.0, 0.0))
    delta = delta.normalized() * length
    lock(
        name,
        mat,
        (
            (*start, max(0.004, length * 0.08)),
            (*(start + delta * 0.55), max(0.006, length * 0.20)),
            (*(start + delta), max(0.003, length * 0.04)),
        ),
        col,
        ratio=0.46,
        grooves=False,
        axis=(0.0, 1.0, 0.0),
    )


def sakura_xyz(horizontal, depth, down):
    return (horizontal * 0.005, -depth * 0.005, (996.0 - down) * 0.005)


def petticoat_tier(name, mat, col, folds, waist_z, hem_z, waist_r, hem_r, scallop, thickness=0.008):
    def sample(time, around):
        angle = tau * around
        phase = tau * folds * around
        pleat = cos(phase + 0.5 * sin(time * 6)) + 0.21 * cos(2 * phase)
        radius = waist_r + (hem_r - waist_r) * time ** 0.78 + time ** 3 * (0.035 * pleat + 0.012 * sin(5 * angle))
        hem = scallop * time ** 5 * (cos(phase) + 0.35 * cos(3 * phase))
        return (
            radius * sin(angle),
            -radius * 0.90 * cos(angle),
            waist_z + (hem_z - waist_z) * time + hem,
        )

    obj = sheet(name, mat, 38, folds * 16, sample, col, True, thickness)
    paint(obj, mode='cloth', folds=folds, origin=(0.0, 0.0), z0=hem_z, z1=waist_z)
    return sample


def skirt_panel(name, mat, col, middle, count, waist_z, hem_z, waist_r, hem_r, thickness=0.009):
    def panel(time, fraction):
        offset = 2.0 * fraction - 1.0
        angle = middle + offset * (pi / count * 1.08 + 0.04 * time ** 4) + time * 0.03
        fold = 0.022 * cos(offset * pi) + 0.014 * cos(offset * 2 * pi + 0.6 * sin(middle))
        radius = waist_r + (hem_r - waist_r) * time ** 0.78 + (0.014 + fold) * sin(time * pi)
        z = waist_z + (hem_z - waist_z) * time - time ** 4 * (0.04 * offset ** 2 + 0.02 * offset ** 6)
        return (radius * sin(angle), -radius * 0.90 * cos(angle), z)

    obj = sheet(name, mat, 36, 36, panel, col, False, thickness)
    paint(obj, mode='cloth', folds=8, origin=(0.0, 0.0), z0=hem_z, z1=waist_z)
    return panel


def petal_panel(name, mat, col, middle, waist_z, length, waist_r, hem_r, thickness=0.010):
    def panel_angle(time, offset):
        return middle + offset * (0.328 + 0.038 * time ** 4) + time * 0.035

    def panel(time, fraction):
        offset = 2.0 * fraction - 1.0
        angle = panel_angle(time, offset)
        fold = 0.022 * cos(offset * pi) + 0.013 * cos(offset * 2 * pi + 0.6 * sin(middle))
        radius = (
            waist_r
            + (hem_r - waist_r) * time ** 0.78
            + (0.018 + fold) * sin(time * pi)
            + time ** 4 * (0.018 * cos(offset * pi / 2) + 0.014 * offset - 0.052 * offset ** 4)
        )
        z = waist_z - time * length - time ** 4 * (0.072 * offset ** 2 + 0.068 * offset ** 6 + 0.018 * offset)
        return (radius * sin(angle), -radius * 0.90 * cos(angle), z)

    obj = sheet(name, mat, 42, 42, panel, col, False, thickness)
    paint(obj, mode='cloth', folds=8, origin=(0.0, 0.0), z0=waist_z - length, z1=waist_z)
    return panel, panel_angle


def hem_trim(name, mat, radius_x, radius_y, z, folds, scallop, col, center=(0.0, 0.0), count=96):
    stroke(
        name,
        mat,
        [
            (
                center[0] + radius_x * sin(tau * index / count),
                center[1] - radius_y * cos(tau * index / count),
                z + scallop * cos(folds * tau * index / count),
            )
            for index in range(count)
        ],
        0.007,
        col,
        cyclic=True,
    )


def open_front(obj, y_cut=-0.08, z_max=None):
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    faces = []
    for face in bm.faces:
        center = face.calc_center_median()
        if center.y < y_cut and (z_max is None or center.z < z_max):
            faces.append(face)
    if faces:
        bmesh.ops.delete(bm, geom=faces, context='FACES')
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def open_face_window(obj, y_cut=-0.10, z_min=3.72, z_max=4.62, x_max=0.32):
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    faces = []
    for face in bm.faces:
        center = face.calc_center_median()
        if center.y < y_cut and z_min < center.z < z_max and abs(center.x) < x_max:
            faces.append(face)
    if faces:
        bmesh.ops.delete(bm, geom=faces, context='FACES')
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def open_face_oval(obj, y_cut=-0.04, cx=0.0, cz=4.18, rx=0.34, rz=0.50):
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    faces = []
    for face in bm.faces:
        center = face.calc_center_median()
        oval = ((center.x - cx) / rx) ** 2 + ((center.z - cz) / rz) ** 2
        if center.y < y_cut and oval < 1.0:
            faces.append(face)
    if faces:
        bmesh.ops.delete(bm, geom=faces, context='FACES')
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def shoe_center(sign):
    return (0.205 * sign, -0.055)


def build_strawhat(col, straw, ribbon, bow, lining):
    brim = folded_lathe(
        '草帽檐',
        straw,
        (
            (4.78, 0.28, 0.26, 0.006),
            (4.76, 0.52, 0.48, 0.008),
            (4.74, 0.74, 0.68, 0.010),
            (4.77, 0.82, 0.76, 0.008),
            (4.81, 0.80, 0.74, 0.006),
        ),
        col,
        folds=24,
        cols=128,
        scallop=0.016,
        thickness=0.008,
        center=(0.0, -0.05),
        mode='straw',
    )
    for vertex in brim.data.vertices:
        vertex.co.z += 0.045 * max(0.0, vertex.co.y + 0.05)
    folded_lathe(
        '草帽冠',
        straw,
        (
            (4.78, 0.30, 0.28, 0.006),
            (4.94, 0.33, 0.31, 0.007),
            (5.08, 0.28, 0.26, 0.006),
            (5.18, 0.14, 0.13, 0.004),
            (5.24, 0.02, 0.02, 0.0),
        ),
        col,
        folds=20,
        cols=112,
        thickness=0.007,
        center=(0.0, -0.05),
        mode='straw',
    )
    folded_lathe(
        '草帽丝带',
        ribbon,
        (
            (4.82, 0.328, 0.308, 0.004),
            (4.88, 0.334, 0.314, 0.005),
            (4.92, 0.330, 0.310, 0.004),
        ),
        col,
        folds=14,
        cols=96,
        thickness=0.005,
        center=(0.0, -0.05),
        mode='cloth',
    )
    hem_trim('草帽檐边', lining, 0.81, 0.75, 4.78, 24, 0.012, col, center=(0.0, -0.05), count=96)
    ribbon_bow('草帽结', bow, lining, col, (0.32, -0.36, 4.90), scale=1.45, facing=-1.0)


def raincoat_front_y(z):
    waist_z, hem_z = 3.18, 1.30
    waist_r, hem_r = 0.40, 0.82
    if z >= waist_z:
        radius = waist_r
    elif z <= hem_z:
        radius = hem_r
    else:
        time = (waist_z - z) / (waist_z - hem_z)
        radius = waist_r + (hem_r - waist_r) * time ** 0.78
    return -radius * 0.90 - 0.042


def build_raincoat(col, vinyl, trim, lining, duck, eye):
    folded_lathe(
        '雨衣身',
        vinyl,
        (
            (1.28, 0.80, 0.62, 0.042),
            (1.58, 0.74, 0.58, 0.038),
            (1.92, 0.66, 0.52, 0.032),
            (2.26, 0.56, 0.44, 0.028),
            (2.58, 0.50, 0.38, 0.024),
            (2.90, 0.44, 0.34, 0.020),
            (3.18, 0.40, 0.30, 0.014),
            (3.34, 0.28, 0.22, 0.008),
            (3.46, 0.17, 0.14, 0.004),
        ),
        col,
        folds=22,
        cols=168,
        scallop=0.034,
        thickness=0.013,
        mode='vinyl',
    )
    for index in range(10):
        middle = (index + 0.5) * tau / 10
        panel = skirt_panel(
            f'雨衣片{index}',
            vinyl,
            col,
            middle,
            10,
            3.18,
            1.30,
            0.40,
            0.84,
            thickness=0.009,
        )
        stroke(
            f'雨衣片缘{index}',
            trim,
            [panel(time, 0.04) for time in [step / 32 for step in range(33)]],
            0.007,
            col,
            mode='cloth',
        )
        stroke(
            f'雨衣片缘{index}右',
            trim,
            [panel(time, 0.96) for time in [step / 32 for step in range(33)]],
            0.007,
            col,
            mode='cloth',
        )
        hem_mid = panel(1.0, 0.5)
        stroke(
            f'雨衣片摆{index}',
            lining,
            [panel(0.97, fraction) for fraction in [step / 16 for step in range(17)]],
            0.006,
            col,
        )
        gem(f'雨衣片珠{index}', trim, (hem_mid[0], hem_mid[1] - 0.01, hem_mid[2] + 0.02), (0.016, 0.010, 0.016), col)
    folded_lathe(
        '雨衣领',
        trim,
        (
            (3.28, 0.22, 0.18, 0.010),
            (3.40, 0.28, 0.23, 0.012),
            (3.52, 0.26, 0.21, 0.010),
            (3.62, 0.18, 0.15, 0.005),
        ),
        col,
        folds=20,
        cols=120,
        scallop=0.012,
        thickness=0.007,
        mode='cloth',
    )
    hood = folded_lathe(
        '雨衣帽',
        vinyl,
        (
            (3.48, 0.56, 0.50, 0.016),
            (3.82, 0.76, 0.70, 0.018),
            (4.18, 0.86, 0.80, 0.018),
            (4.52, 0.78, 0.72, 0.016),
            (4.80, 0.46, 0.42, 0.008),
            (5.00, 0.08, 0.08, 0.0),
        ),
        col,
        folds=18,
        cols=220,
        thickness=0.012,
        center=(0.0, 0.12),
        mode='vinyl',
    )
    open_face_oval(hood, y_cut=-0.02, cz=4.16, rx=0.38, rz=0.54)
    lining_hood = folded_lathe(
        '雨衣帽里',
        lining,
        (
            (3.60, 0.52, 0.36, 0.010),
            (4.12, 0.74, 0.50, 0.012),
            (4.56, 0.64, 0.42, 0.010),
        ),
        col,
        folds=14,
        cols=104,
        thickness=0.007,
        center=(0.0, 0.04),
        mode='cloth',
    )
    open_face_oval(lining_hood, y_cut=0.02, cz=4.16, rx=0.32, rz=0.48)
    rim = []
    for index in range(64):
        angle = tau * index / 64
        rim.append((
            0.36 * sin(angle),
            -0.34,
            4.16 + 0.52 * cos(angle),
        ))
    stroke('雨衣帽沿', trim, rim, 0.014, col, cyclic=True)
    stroke('雨衣帽口', lining, [(x * 0.92, y + 0.02, 4.16 + (z - 4.16) * 0.92) for x, y, z in rim], 0.010, col, cyclic=True)
    for sign, suffix in ((-1, ''), (1, '.001')):
        stroke(
            f'雨衣帽绳{suffix}',
            lining,
            [
                (0.10 * sign, -0.18, 3.58),
                (0.12 * sign, -0.28, 3.42),
                (0.11 * sign, -0.34, 3.26),
                (0.10 * sign, -0.36, 3.14),
            ],
            0.008,
            col,
        )
        gem(f'雨衣帽珠{suffix}', trim, (0.10 * sign, -0.37, 3.10), (0.018, 0.014, 0.018), col)
    sheet(
        '雨衣门襟',
        trim,
        28,
        12,
        lambda time, across: (
            (across - 0.5) * 0.11,
            raincoat_front_y(3.32 - 1.86 * time) - 0.022,
            3.32 - 1.86 * time,
        ),
        col,
        False,
        0.005,
    )
    paint(bpy.data.objects['雨衣门襟'], mode='cloth', folds=4, origin=(0.0, -0.42), z0=1.46, z1=3.32)
    for edge in (0.0, 1.0):
        stroke(
            f'雨衣襟边{int(edge)}',
            lining,
            [
                (
                    (edge - 0.5) * 0.11,
                    raincoat_front_y(3.32 - 1.86 * time) - 0.024,
                    3.32 - 1.86 * time,
                )
                for time in [step / 28 for step in range(29)]
            ],
            0.004,
            col,
        )
    for sign, suffix in ((-1, ''), (1, '.001')):
        folded_tube(
            f'雨衣袖{suffix}',
            vinyl,
            (
                (0.30 * sign, -0.02, 3.20),
                (0.46 * sign, -0.03, 2.98),
                (0.58 * sign, -0.04, 2.76),
                (0.68 * sign, -0.06, 2.58),
            ),
            0.178,
            col,
            folds=14,
            cols=44,
            thickness=0.009,
            mode='vinyl',
            taper=0.94,
        )
        folded_tube(
            f'雨衣袖口{suffix}',
            vinyl,
            (
                (0.66 * sign, -0.06, 2.60),
                (0.78 * sign, -0.09, 2.40),
                (0.90 * sign, -0.13, 2.22),
            ),
            0.148,
            col,
            folds=14,
            cols=40,
            thickness=0.008,
            mode='vinyl',
            taper=0.90,
        )
        folded_lathe(
            f'雨衣袖边{suffix}',
            trim,
            (
                (2.16, 0.138, 0.138, 0.014),
                (2.26, 0.158, 0.158, 0.016),
                (2.38, 0.142, 0.142, 0.012),
            ),
            col,
            folds=16,
            cols=84,
            scallop=0.016,
            thickness=0.006,
            center=(0.90 * sign, -0.13),
            mode='cloth',
        )
        sheet(
            f'雨衣袋{suffix}',
            trim,
            16,
            18,
            lambda time, across, sign=sign: (
                sign * (0.16 + 0.15 * across),
                raincoat_front_y(2.10 + 0.22 * time) - 0.034,
                2.10 + 0.22 * time + 0.022 * sin(across * pi),
            ),
            col,
            False,
            0.006,
        )
        paint(bpy.data.objects[f'雨衣袋{suffix}'], mode='cloth', folds=4, origin=(0.24 * sign, -0.52), z0=2.10, z1=2.34)
        sheet(
            f'雨衣袋盖{suffix}',
            vinyl,
            10,
            16,
            lambda time, across, sign=sign: (
                sign * (0.16 + 0.15 * across),
                raincoat_front_y(2.28 + 0.08 * time) - 0.040,
                2.32 - 0.08 * time + 0.012 * sin(across * pi),
            ),
            col,
            False,
            0.005,
        )
        stroke(
            f'雨衣袋口{suffix}',
            lining,
            [
                (
                    sign * (0.16 + 0.15 * across),
                    raincoat_front_y(2.32) - 0.042,
                    2.32,
                )
                for across in [step / 14 for step in range(15)]
            ],
            0.005,
            col,
        )
        gem(f'雨衣袋扣{suffix}', duck, (0.235 * sign, raincoat_front_y(2.24) - 0.046, 2.24), (0.016, 0.010, 0.016), col)
    for index, z in enumerate((3.14, 2.92, 2.70, 2.48, 2.26, 2.04)):
        gem(f'雨衣扣{index}', trim, (0.0, raincoat_front_y(z) - 0.028, z), (0.034, 0.018, 0.034), col, mode='cloth')
        gem(f'雨衣扣心{index}', lining, (0.0, raincoat_front_y(z) - 0.040, z), (0.016, 0.010, 0.016), col)
    duck_y = raincoat_front_y(1.86) - 0.03
    gem('雨衣鸭身', trim, (0.0, duck_y, 1.78), (0.150, 0.055, 0.120), col, mode='vinyl')
    gem('雨衣鸭脸', trim, (0.0, duck_y - 0.02, 1.96), (0.132, 0.058, 0.118), col, mode='vinyl')
    gem('雨衣鸭腮', lining, (-0.078, duck_y - 0.055, 1.93), (0.028, 0.012, 0.022), col)
    gem('雨衣鸭腮.001', lining, (0.078, duck_y - 0.055, 1.93), (0.028, 0.012, 0.022), col)
    gem('雨衣鸭眼', eye, (-0.048, duck_y - 0.062, 2.00), (0.022, 0.014, 0.024), col, mode='metal')
    gem('雨衣鸭眼.001', eye, (0.048, duck_y - 0.062, 2.00), (0.022, 0.014, 0.024), col, mode='metal')
    gem('雨衣鸭嘴', duck, (0.0, duck_y - 0.078, 1.90), (0.078, 0.036, 0.028), col, mode='vinyl')
    gem('雨衣鸭翅', trim, (-0.145, duck_y - 0.01, 1.78), (0.070, 0.028, 0.048), col, mode='vinyl')
    gem('雨衣鸭翅.001', trim, (0.145, duck_y - 0.01, 1.78), (0.070, 0.028, 0.048), col, mode='vinyl')
    gem('雨衣鸭尾', trim, (0.0, duck_y + 0.01, 1.66), (0.070, 0.030, 0.040), col, mode='vinyl')
    hem_trim('雨衣下摆', trim, 0.84, 0.64, 1.28, 22, 0.032, col, count=160)
    hem_trim('雨衣摆滚', lining, 0.82, 0.62, 1.30, 22, 0.028, col, count=160)
    folded_lathe(
        '雨衣腰带',
        trim,
        (
            (2.48, 0.48, 0.36, 0.008),
            (2.60, 0.51, 0.38, 0.008),
            (2.72, 0.48, 0.36, 0.006),
        ),
        col,
        folds=18,
        cols=120,
        thickness=0.007,
        mode='cloth',
    )
    ribbon_bow('雨衣结', trim, lining, col, (0.0, raincoat_front_y(2.58) - 0.04, 2.58), scale=1.55, facing=-1.0)


def build_pajama_top(col, cloth, trim, lining):
    folded_lathe(
        '睡衣上衣',
        cloth,
        (
            (2.40, 0.35, 0.25, 0.014),
            (2.58, 0.36, 0.26, 0.016),
            (2.80, 0.37, 0.26, 0.016),
            (3.02, 0.37, 0.26, 0.014),
            (3.18, 0.34, 0.24, 0.010),
            (3.30, 0.22, 0.16, 0.006),
            (3.36, 0.16, 0.13, 0.003),
        ),
        col,
        folds=14,
        cols=112,
        thickness=0.009,
        mode='cloth',
    )
    for sign, suffix in ((-1, ''), (1, '.001')):
        folded_tube(
            f'睡衣袖{suffix}',
            cloth,
            (
                (0.28 * sign, -0.02, 3.16),
                (0.40 * sign, -0.03, 3.02),
                (0.54 * sign, -0.04, 2.86),
            ),
            0.148,
            col,
            folds=10,
            cols=32,
            thickness=0.007,
            mode='cloth',
            taper=0.96,
        )
        folded_lathe(
            f'睡衣袖口{suffix}',
            trim,
            (
                (2.80, 0.132, 0.132, 0.008),
                (2.86, 0.142, 0.142, 0.010),
                (2.92, 0.134, 0.134, 0.008),
            ),
            col,
            folds=12,
            cols=64,
            scallop=0.008,
            thickness=0.005,
            center=(0.54 * sign, -0.04),
            mode='cloth',
        )

        def lapel(time, across, sign=sign):
            return (
                sign * (0.018 + 0.12 * across + 0.03 * time),
                -0.24 - 0.04 * time - 0.01 * across,
                3.32 - 0.18 * time - 0.05 * across,
            )

        sheet(f'睡衣领片{suffix}', trim, 16, 14, lapel, col, False, 0.004)
        paint(bpy.data.objects[f'睡衣领片{suffix}'], mode='cloth', folds=4, origin=(0.0, -0.24), z0=3.10, z1=3.32)
        stroke(
            f'睡衣领缘{suffix}',
            lining,
            [lapel(index / 16, 1.0) for index in range(17)],
            0.004,
            col,
        )
    pocket = sheet(
        '睡衣口袋',
        trim,
        12,
        16,
        lambda time, across: (
            0.07 + 0.12 * across,
            -0.28 - 0.012 * time,
            2.74 + 0.12 * time + 0.01 * sin(across * pi),
        ),
        col,
        False,
        0.004,
    )
    paint(pocket, mode='cloth', folds=4, origin=(0.13, -0.28), z0=2.74, z1=2.86)
    stroke(
        '睡衣袋口',
        lining,
        [(0.07 + 0.12 * index / 16, -0.292, 2.86) for index in range(17)],
        0.004,
        col,
    )
    for cloud, offset in enumerate(((-0.12, 2.98), (0.00, 3.06), (0.12, 2.96))):
        gem(f'睡衣云{cloud}', lining, (offset[0], -0.29, offset[1]), (0.036, 0.014, 0.022), col, mode='cloth')
        gem(f'睡衣云边{cloud}', lining, (offset[0] + 0.018, -0.29, offset[1] - 0.008), (0.022, 0.012, 0.016), col, mode='cloth')
    ribbon_bow('睡衣结', trim, lining, col, (0.0, -0.26, 3.22), scale=0.86, facing=-1.0)


def build_pajama_bottom(col, cloth, trim):
    folded_lathe(
        '睡裤腰',
        cloth,
        (
            (2.36, 0.33, 0.24, 0.012),
            (2.46, 0.34, 0.25, 0.014),
            (2.56, 0.33, 0.24, 0.012),
            (2.62, 0.31, 0.23, 0.008),
        ),
        col,
        folds=16,
        cols=96,
        thickness=0.008,
        mode='cloth',
    )
    folded_lathe(
        '睡裤臀',
        cloth,
        (
            (1.66, 0.43, 0.29, 0.014),
            (1.88, 0.45, 0.30, 0.016),
            (2.08, 0.45, 0.30, 0.016),
            (2.26, 0.41, 0.28, 0.014),
            (2.42, 0.35, 0.25, 0.010),
        ),
        col,
        folds=16,
        cols=112,
        thickness=0.009,
        mode='cloth',
    )
    for sign, suffix in ((-1, ''), (1, '.001')):
        folded_lathe(
            f'睡裤腿{suffix}',
            cloth,
            (
                (0.42, 0.192, 0.186, 0.010),
                (0.72, 0.200, 0.192, 0.012),
                (1.16, 0.208, 0.198, 0.012),
                (1.60, 0.214, 0.202, 0.012),
                (2.04, 0.218, 0.204, 0.010),
                (2.32, 0.204, 0.192, 0.008),
            ),
            col,
            folds=12,
            cols=72,
            thickness=0.008,
            center=(0.20 * sign, 0.0),
            mode='cloth',
        )
        folded_lathe(
            f'睡裤脚口{suffix}',
            trim,
            (
                (0.38, 0.186, 0.180, 0.008),
                (0.44, 0.194, 0.188, 0.010),
                (0.50, 0.188, 0.182, 0.008),
            ),
            col,
            folds=12,
            cols=64,
            scallop=0.008,
            thickness=0.005,
            center=(0.20 * sign, 0.0),
            mode='cloth',
        )


def build_sneaker(col, canvas, sole, lace, accent):
    def one(sign, suffix):
        center = shoe_center(sign)
        folded_lathe(
            f'运动鞋{suffix}',
            canvas,
            (
                (0.05, 0.112, 0.188, 0.006),
                (0.11, 0.120, 0.202, 0.007),
                (0.18, 0.114, 0.166, 0.006),
                (0.26, 0.102, 0.126, 0.005),
                (0.34, 0.094, 0.104, 0.004),
                (0.42, 0.086, 0.092, 0.003),
            ),
            col,
            folds=10,
            cols=72,
            thickness=0.007,
            center=center,
            mode='cloth',
        )
        folded_lathe(
            f'运动鞋衬{suffix}',
            lace,
            (
                (0.10, 0.090, 0.150, 0.003),
                (0.22, 0.086, 0.120, 0.003),
                (0.34, 0.078, 0.086, 0.002),
            ),
            col,
            folds=8,
            cols=48,
            thickness=0.004,
            center=center,
            mode='cloth',
        )
        folded_lathe(
            f'运动鞋底{suffix}',
            sole,
            (
                (0.00, 0.124, 0.206, 0.003),
                (0.03, 0.130, 0.214, 0.003),
                (0.055, 0.126, 0.208, 0.003),
            ),
            col,
            folds=8,
            cols=64,
            thickness=0.005,
            center=center,
            mode='cloth',
        )
        gem(f'运动鞋头{suffix}', sole, (center[0], center[1] - 0.19, 0.10), (0.066, 0.050, 0.044), col, mode='cloth')
        sheet(
            f'鞋舌{suffix}',
            canvas,
            10,
            12,
            lambda time, across: (
                center[0] + (across - 0.5) * 0.07,
                center[1] - 0.06 - 0.04 * time,
                0.22 + 0.14 * time,
            ),
            col,
            False,
            0.003,
        )
        paint(bpy.data.objects[f'鞋舌{suffix}'], mode='cloth', folds=4, origin=center, z0=0.22, z1=0.36)
        for lace_i, z in enumerate((0.20, 0.25, 0.30, 0.34)):
            tube(
                f'鞋带{suffix}.{lace_i:03d}' if lace_i else f'鞋带{suffix}',
                lace,
                (
                    (center[0] - 0.038, center[1] - 0.08, z),
                    (center[0], center[1] - 0.12, z + 0.012),
                    (center[0] + 0.038, center[1] - 0.08, z),
                ),
                0.0055,
                col,
                cols=10,
            )
            gem(f'鞋眼{suffix}{lace_i}', accent, (center[0] - 0.040, center[1] - 0.078, z), (0.008, 0.006, 0.008), col, mode='metal')
            gem(f'鞋眼{suffix}{lace_i}.001', accent, (center[0] + 0.040, center[1] - 0.078, z), (0.008, 0.006, 0.008), col, mode='metal')
        tube(
            f'鞋侧条{suffix}',
            accent,
            (
                (center[0] + 0.07 * sign, center[1] - 0.02, 0.16),
                (center[0] + 0.085 * sign, center[1] - 0.10, 0.14),
                (center[0] + 0.06 * sign, center[1] - 0.17, 0.12),
            ),
            0.009,
            col,
            cols=12,
        )

    for sign, suffix in ((-1, ''), (1, '.001')):
        one(sign, suffix)


def build_rainboot(col, vinyl, trim, sole, duck, eye):
    def one(sign, suffix):
        center = shoe_center(sign)
        folded_lathe(
            f'雨靴{suffix}',
            vinyl,
            (
                (0.03, 0.110, 0.180, 0.006),
                (0.12, 0.116, 0.192, 0.007),
                (0.24, 0.106, 0.152, 0.006),
                (0.42, 0.100, 0.116, 0.005),
                (0.62, 0.104, 0.118, 0.005),
                (0.82, 0.110, 0.122, 0.005),
            ),
            col,
            folds=10,
            cols=72,
            thickness=0.008,
            center=center,
            mode='vinyl',
        )
        folded_lathe(
            f'雨靴底{suffix}',
            sole,
            (
                (0.00, 0.116, 0.188, 0.003),
                (0.03, 0.122, 0.196, 0.003),
                (0.05, 0.116, 0.188, 0.003),
            ),
            col,
            folds=8,
            cols=56,
            thickness=0.005,
            center=center,
            mode='cloth',
        )
        folded_lathe(
            f'雨靴口{suffix}',
            trim,
            (
                (0.78, 0.108, 0.116, 0.008),
                (0.84, 0.118, 0.126, 0.010),
                (0.90, 0.112, 0.120, 0.008),
            ),
            col,
            folds=12,
            cols=64,
            scallop=0.010,
            thickness=0.006,
            center=center,
            mode='cloth',
        )
        gem(f'雨靴鸭脸{suffix}', vinyl, (center[0], center[1] - 0.18, 0.16), (0.048, 0.022, 0.042), col, mode='vinyl')
        gem(f'雨靴鸭眼{suffix}', eye, (center[0] - 0.018, center[1] - 0.21, 0.18), (0.010, 0.007, 0.012), col, mode='metal')
        gem(f'雨靴鸭眼{suffix}.001', eye, (center[0] + 0.018, center[1] - 0.21, 0.18), (0.010, 0.007, 0.012), col, mode='metal')
        gem(f'雨靴鸭嘴{suffix}', duck, (center[0], center[1] - 0.22, 0.14), (0.026, 0.014, 0.012), col, mode='vinyl')

    for sign, suffix in ((-1, ''), (1, '.001')):
        one(sign, suffix)


def build_slipper(col, plush, inner, eye):
    def one(sign, suffix):
        center = shoe_center(sign)
        folded_lathe(
            f'拖鞋{suffix}',
            plush,
            (
                (0.03, 0.110, 0.178, 0.008),
                (0.09, 0.116, 0.190, 0.008),
                (0.17, 0.106, 0.146, 0.007),
                (0.25, 0.094, 0.112, 0.006),
                (0.34, 0.084, 0.090, 0.004),
            ),
            col,
            folds=10,
            cols=72,
            thickness=0.009,
            center=center,
            mode='fur',
        )
        folded_lathe(
            f'拖鞋底{suffix}',
            inner,
            (
                (0.00, 0.114, 0.184, 0.003),
                (0.03, 0.118, 0.190, 0.003),
            ),
            col,
            folds=8,
            cols=56,
            thickness=0.005,
            center=center,
            mode='cloth',
        )
        for ear, ear_suffix in ((-1, ''), (1, '.001')):
            lock(
                f'兔耳{suffix}{ear_suffix}',
                plush,
                (
                    (center[0] + 0.034 * ear, center[1] - 0.12, 0.28, 0.038),
                    (center[0] + 0.040 * ear, center[1] - 0.16, 0.42, 0.034),
                    (center[0] + 0.030 * ear, center[1] - 0.14, 0.56, 0.018),
                ),
                col,
                ratio=0.62,
                grooves=False,
                axis=(0.0, 1.0, 0.0),
            )
            lock(
                f'兔耳内{suffix}{ear_suffix}',
                inner,
                (
                    (center[0] + 0.030 * ear, center[1] - 0.12, 0.30, 0.016),
                    (center[0] + 0.032 * ear, center[1] - 0.13, 0.42, 0.012),
                ),
                col,
                ratio=0.55,
                grooves=False,
            )
        gem(f'兔鼻{suffix}', inner, (center[0], center[1] - 0.20, 0.13), (0.018, 0.012, 0.014), col, mode='cloth')
        gem(f'兔眼{suffix}', eye, (center[0] - 0.030, center[1] - 0.18, 0.17), (0.011, 0.008, 0.012), col, mode='metal')
        gem(f'兔眼{suffix}.001', eye, (center[0] + 0.030, center[1] - 0.18, 0.17), (0.011, 0.008, 0.012), col, mode='metal')

    for sign, suffix in ((-1, ''), (1, '.001')):
        one(sign, suffix)


def build_jetpack(col, tank, metal, flame, strap):
    for sign, suffix in ((-1, ''), (1, '.001')):
        folded_lathe(
            f'火箭筒{suffix}',
            tank,
            (
                (2.46, 0.12, 0.12, 0.006),
                (2.58, 0.14, 0.14, 0.007),
                (2.86, 0.145, 0.145, 0.007),
                (3.10, 0.140, 0.140, 0.006),
                (3.24, 0.12, 0.12, 0.004),
            ),
            col,
            folds=10,
            cols=64,
            thickness=0.007,
            center=(0.16 * sign, 1.18),
            mode='vinyl',
        )
        folded_lathe(
            f'火箭帽{suffix}',
            metal,
            (
                (3.22, 0.13, 0.13, 0.003),
                (3.36, 0.10, 0.10, 0.003),
                (3.50, 0.04, 0.04, 0.0),
                (3.60, 0.01, 0.01, 0.0),
            ),
            col,
            folds=8,
            cols=48,
            thickness=0.005,
            center=(0.16 * sign, 1.18),
            mode='metal',
        )
        folded_lathe(
            f'火箭喷口{suffix}',
            metal,
            (
                (2.38, 0.08, 0.08, 0.003),
                (2.46, 0.12, 0.12, 0.003),
                (2.50, 0.11, 0.11, 0.003),
            ),
            col,
            folds=8,
            cols=40,
            thickness=0.005,
            center=(0.16 * sign, 1.18),
            mode='metal',
        )
        flame_obj = folded_lathe(
            f'火箭焰{suffix}',
            flame,
            (
                (1.96, 0.02, 0.02, 0.0),
                (2.12, 0.08, 0.08, 0.006),
                (2.28, 0.11, 0.11, 0.005),
                (2.40, 0.09, 0.09, 0.003),
            ),
            col,
            folds=8,
            cols=40,
            thickness=0.0,
            center=(0.16 * sign, 1.18),
            mode='vinyl',
        )
        paint(flame_obj, mode='vinyl', folds=8, origin=(0.16 * sign, 1.18), z0=1.96, z1=2.40)
        folded_lathe(
            f'火箭环{suffix}',
            metal,
            (
                (2.76, 0.148, 0.148, 0.003),
                (2.82, 0.152, 0.152, 0.003),
                (2.88, 0.148, 0.148, 0.003),
            ),
            col,
            folds=8,
            cols=48,
            thickness=0.004,
            center=(0.16 * sign, 1.18),
            mode='metal',
        )
        folded_tube(
            f'火箭背带{suffix}',
            strap,
            (
                (0.10 * sign, 0.18, 3.22),
                (0.16 * sign, 0.62, 3.05),
                (0.16 * sign, 1.08, 2.70),
            ),
            0.018,
            col,
            folds=4,
            cols=16,
            thickness=0.004,
            mode='cloth',
            taper=1.0,
        )
        gem(f'火箭钉{suffix}', metal, (0.16 * sign, 1.32, 2.96), (0.016, 0.010, 0.016), col)
    folded_lathe(
        '火箭背板',
        metal,
        (
            (2.58, 0.18, 0.05, 0.003),
            (2.88, 0.20, 0.06, 0.003),
            (3.18, 0.18, 0.05, 0.003),
        ),
        col,
        folds=6,
        cols=48,
        thickness=0.007,
        center=(0.0, 1.08),
        mode='metal',
    )


def build_wand(col, stick, star_mat, bow, lining):
    folded_tube(
        '魔法棒杆',
        stick,
        (
            (0.92, -0.16, 2.22),
            (0.98, -0.28, 2.48),
            (1.04, -0.40, 2.74),
        ),
        0.018,
        col,
        folds=6,
        cols=20,
        thickness=0.0,
        mode='cloth',
        taper=0.78,
    )
    stroke(
        '魔法棒缠带',
        bow,
        [
            (
                0.96 + 0.012 * cos(index * 0.7),
                -0.24 - 0.012 * sin(index * 0.7),
                2.34 + index * 0.012,
            )
            for index in range(28)
        ],
        0.004,
        col,
    )
    star_prism('魔法星星', star_mat, (1.06, -0.46, 2.92), 0.17, 0.070, 0.048, col)
    gem('魔法星心', star_mat, (1.06, -0.48, 2.92), (0.046, 0.024, 0.046), col)
    ribbon_bow('魔法棒结', bow, lining, col, (1.00, -0.34, 2.56), scale=0.82, facing=-1.0)


def build_plush(col, fur, inner, bow, lining, eye):
    gem('泰迪身', fur, (0.90, -0.26, 2.28), (0.14, 0.12, 0.15), col, mode='fur')
    gem('泰迪头', fur, (0.90, -0.28, 2.50), (0.12, 0.11, 0.12), col, mode='fur')
    gem('泰迪嘴', inner, (0.90, -0.38, 2.45), (0.050, 0.030, 0.036), col, mode='fur')
    gem('泰迪鼻', eye, (0.90, -0.40, 2.47), (0.016, 0.010, 0.012), col, mode='metal')
    gem('泰迪眼', eye, (0.84, -0.38, 2.54), (0.014, 0.008, 0.016), col, mode='metal')
    gem('泰迪眼.001', eye, (0.96, -0.38, 2.54), (0.014, 0.008, 0.016), col, mode='metal')
    gem('泰迪耳', fur, (0.80, -0.28, 2.60), (0.046, 0.030, 0.046), col, mode='fur')
    gem('泰迪耳.001', fur, (1.00, -0.28, 2.60), (0.046, 0.030, 0.046), col, mode='fur')
    gem('泰迪耳内', inner, (0.80, -0.31, 2.60), (0.026, 0.016, 0.026), col, mode='fur')
    gem('泰迪耳内.001', inner, (1.00, -0.31, 2.60), (0.026, 0.016, 0.026), col, mode='fur')
    folded_tube('泰迪臂', fur, ((0.78, -0.24, 2.34), (0.74, -0.26, 2.22)), 0.038, col, folds=6, cols=20, thickness=0.004, mode='fur', taper=0.86)
    folded_tube('泰迪臂.001', fur, ((1.02, -0.24, 2.34), (1.06, -0.26, 2.22)), 0.038, col, folds=6, cols=20, thickness=0.004, mode='fur', taper=0.86)
    folded_tube('泰迪腿', fur, ((0.84, -0.24, 2.16), (0.82, -0.26, 2.06)), 0.036, col, folds=6, cols=20, thickness=0.004, mode='fur', taper=0.90)
    folded_tube('泰迪腿.001', fur, ((0.96, -0.24, 2.16), (0.98, -0.26, 2.06)), 0.036, col, folds=6, cols=20, thickness=0.004, mode='fur', taper=0.90)
    ribbon_bow('泰迪结', bow, lining, col, (0.90, -0.40, 2.36), scale=0.74, facing=-1.0)


def build_lollipop(col, stick, candy):
    folded_tube(
        '棒棒糖杆',
        stick,
        (
            (0.92, -0.16, 2.22),
            (0.96, -0.26, 2.46),
            (0.99, -0.34, 2.66),
        ),
        0.013,
        col,
        folds=4,
        cols=16,
        thickness=0.0,
        mode='cloth',
        taper=0.9,
    )

    def sample(time, around):
        angle = tau * around
        radius = 0.02 + 0.17 * time
        swirl = 0.012 * sin(6 * angle + time * 10)
        return (
            1.00 + (radius + swirl) * cos(angle),
            -0.40 + 0.018 * sin(pi * time),
            2.84 + (radius + swirl) * sin(angle),
        )

    candy_obj = sheet('棒棒糖', candy, 28, 72, sample, col, True, 0.020)
    paint(candy_obj, mode='candy', folds=10, origin=(1.00, -0.40), z0=2.64, z1=3.02, rainbow=True)
    stroke(
        '棒棒糖圈',
        stick,
        [(1.00 + 0.19 * cos(tau * index / 64), -0.40, 2.84 + 0.19 * sin(tau * index / 64)) for index in range(64)],
        0.007,
        col,
        cyclic=True,
    )


def build_mint_dress(col, silk, lace, ribbon):
    folded_lathe(
        '试穿胸衣',
        silk,
        (
            ((996 - 324) * 0.005, 0.140, 0.135, 0.000),
            ((996 - 337) * 0.005, 0.355, 0.210, 0.000),
            ((996 - 355) * 0.005, 0.405, 0.270, 0.008),
            ((996 - 390) * 0.005, 0.370, 0.280, 0.012),
            ((996 - 411) * 0.005, 0.345, 0.260, 0.015),
            ((996 - 423) * 0.005, 0.330, 0.245, 0.005),
            ((996 - 459) * 0.005, 0.355, 0.270, 0.005),
        ),
        col,
        folds=16,
        cols=144,
        thickness=0.009,
        mode='cloth',
    )
    for tier, fabric in ((0, lace), (1, silk)):
        folds = 24 if tier == 0 else 28

        def petticoat(time, around, tier=tier, folds=folds):
            angle = tau * (around + 0.5 * tier / folds)
            phase = tau * folds * around
            pleat = cos(phase + 0.5 * sin(time * 6)) + 0.21 * cos(2 * phase)
            radius = 67 + (153 - 13 * tier) * time ** 0.78 + time ** 3 * (9 * pleat + 3 * sin(5 * angle))
            scallop = 5 * cos(phase) + 2 * cos(3 * phase) + 3 * sin(5 * angle + 0.8 * tier)
            down = 452 + (242 + 44 * tier) * time + time ** 5 * scallop
            return sakura_xyz(radius * sin(angle), radius * cos(angle) * 0.89, down)

        sheet(f'试穿衬裙{tier}', fabric, 38, folds * 16, petticoat, col, True, 0.007)
        paint(bpy.data.objects[f'试穿衬裙{tier}'], mode='cloth', folds=folds, origin=(0.0, 0.0), z0=1.20, z1=2.72)
        for line, trim_mat in ((0.954, lace), (1.0, lace)):
            stroke(
                f'试穿绣边{tier}{int(line * 1000)}',
                trim_mat,
                [petticoat(line, index / 320) for index in range(320)],
                0.007,
                col,
                cyclic=True,
            )
        for index in range(folds):
            around = index / folds
            point = petticoat(0.91, around)
            flower(
                f'试穿衬花{tier}{index}',
                lace,
                point,
                0.060 if tier == 0 else 0.038,
                col,
                angle=(around + 0.5 * tier / folds) * tau,
                tilt=0.40,
                core=ribbon,
            )
            if tier:
                for offset in range(5):
                    gem(
                        f'试穿蕾丝珠{index}{offset}',
                        lace,
                        petticoat(0.974, around + offset / (5 * folds)),
                        (0.008, 0.008, 0.008),
                        col,
                    )
            for sign in (-1, 1):
                stroke(
                    f'试穿衬叶{tier}{index}{sign}',
                    lace,
                    [petticoat(0.91 - 0.028 * time, around + sign * 0.012 * time) for time in [step / 12 for step in range(13)]],
                    0.004,
                    col,
                )
    for index in range(10):
        middle = (index + 0.5) * tau / 10
        length = 202 + 12 * cos(2 * middle) + 7 * sin(3 * middle + 0.4)

        def panel_angle(time, offset, middle=middle):
            return middle + offset * (0.316 + 0.035 * time ** 4) + time * 0.035

        def panel(time, fraction, length=length, panel_angle=panel_angle):
            offset = 2.0 * fraction - 1.0
            angle = panel_angle(time, offset)
            fold = 5 * cos(offset * pi) + 3 * cos(offset * 2 * pi + 0.6 * sin(middle))
            radius = 68 + 157 * time ** 0.78 + (5 + fold) * sin(time * pi) + time ** 4 * (
                5 * cos(offset * pi / 2) + 4 * offset - 15 * offset ** 4
            )
            down = 450 + time * length - time ** 4 * (21 * offset ** 2 + 20 * offset ** 6 + 6 * offset)
            return sakura_xyz(radius * sin(angle), 0.89 * radius * cos(angle), down)

        sheet(f'试穿裙片{index}', silk, 42, 42, panel, col, False, 0.011)
        paint(bpy.data.objects[f'试穿裙片{index}'], mode='cloth', folds=8, origin=(0.0, 0.0), z0=1.42, z1=2.73)

        def embroidery(time, fraction, lift=0.012, panel=panel, panel_angle=panel_angle):
            point = Vector(panel(time, fraction))
            angle = panel_angle(time, 2.0 * fraction - 1.0)
            return tuple(point + Vector((sin(angle), -cos(angle), -0.0024)) * lift)

        sheet(
            f'试穿裙缘{index}',
            lace,
            3,
            64,
            lambda time, across, embroidery=embroidery: embroidery(0.975 + 0.025 * time, across),
            col,
            False,
            0.003,
        )
        paint(bpy.data.objects[f'试穿裙缘{index}'], mode='cloth', folds=6, origin=(0.0, 0.0), z0=1.42, z1=1.62)
        for edge in (0.008, 0.992):
            stroke(
                f'试穿嵌线{index}{int(edge * 1000)}',
                lace,
                [embroidery(time, edge) for time in [0.05 + 0.95 * step / 59 for step in range(60)]],
                0.0055,
                col,
            )
        flower(f'试穿裙花{index}', lace, embroidery(0.82, 0.5, 0.016), 0.118, col, angle=middle, tilt=0.61, core=ribbon)
        flower(f'试穿裙花小{index}', lace, embroidery(0.59, 0.43, 0.016), 0.046, col, angle=middle, tilt=0.55, core=ribbon)
        for sign in (-1, 1):
            def vine(time, sign=sign, embroidery=embroidery):
                return embroidery(0.845 + 0.015 * sin(5 * time) - 0.12 * time ** 3, 0.5 + sign * (0.06 + 0.31 * time), 0.016)

            stroke(f'试穿藤{index}{sign}', lace, [vine(step / 35) for step in range(36)], 0.0042, col)
            for step, time in enumerate((0.32, 0.56, 0.78)):
                origin = Vector(vine(time))
                for direction in (-1, 1):
                    delta = Vector((sign * 0.045 * cos(middle), sign * 0.045 * sin(middle), direction * 0.050))
                    leaf(
                        f'试穿绣叶{index}{sign}{step}{direction}',
                        lace,
                        tuple(origin),
                        tuple(delta),
                        0.042,
                        col,
                    )
            flower(f'试穿藤花{index}{sign}', lace, vine(1.0), 0.042, col, angle=middle, tilt=0.60, core=ribbon)
    folded_lathe(
        '试穿腰带',
        ribbon,
        (
            ((996 - 415) * 0.005, 0.335, 0.265, 0.006),
            ((996 - 431) * 0.005, 0.365, 0.285, 0.007),
            ((996 - 444) * 0.005, 0.365, 0.290, 0.007),
            ((996 - 459) * 0.005, 0.380, 0.300, 0.006),
        ),
        col,
        folds=16,
        cols=112,
        thickness=0.006,
        mode='cloth',
    )
    for sign in (-1, 1):
        for facing, face_name in ((1, '前'), (-1, '后')):
            def collar(time, across, sign=sign, facing=facing):
                outer = spline(
                    np.array([(0, 52, 334), (14, 60, 351), (34, 56, 358), (51, 47, 348), (63, 31, 332), (66, 0, 326)], float),
                    across,
                )
                inner = Vector((21 * sin(across * pi / 2), 23 * cos(across * pi / 2), 317 - 5 * across))
                position = inner.lerp(Vector(outer), time)
                return sakura_xyz(
                    sign * position.x,
                    facing * (position.y + sin(time * pi) * 10 * cos(across * pi / 2)),
                    position.z - 6 * sin(time * pi),
                )

            sheet(f'试穿翻领{face_name}{sign}', lace, 20, 48, collar, col, False, 0.006)
            paint(bpy.data.objects[f'试穿翻领{face_name}{sign}'], mode='cloth', folds=8, origin=(0.0, 0.0), z0=3.20, z1=3.40)
            stroke(
                f'试穿领缘{face_name}{sign}',
                lace,
                [collar(0.94, index / 64) for index in range(65)],
                0.004,
                col,
            )
            flower(
                f'试穿领花{face_name}{sign}',
                lace,
                sakura_xyz(sign * 30, facing * 59, 343),
                0.052,
                col,
                0 if facing == 1 else pi,
                0.33,
                core=ribbon,
            )
            for bead in range(18):
                gem(f'试穿领珠{face_name}{sign}{bead}', lace, collar(1.0, bead / 17), (0.012, 0.012, 0.012), col)
        stroke(
            f'试穿胸省{sign}',
            lace,
            [sakura_xyz(sign * 31, 48 + 4 * sin(time * pi), 352 + 66 * time) for time in [step / 24 for step in range(25)]],
            0.006,
            col,
        )
    for height in (359, 378, 397):
        gem(f'试穿金扣{height}', ribbon, sakura_xyz(0, 58, height), (0.020, 0.014, 0.020), col, mode='metal')
        gem(f'试穿珠扣{height}', lace, sakura_xyz(0, 60, height), (0.014, 0.010, 0.014), col)
    for sign, suffix in ((-1, ''), (1, '.001')):
        folded_lathe(
            f'试穿袖{suffix}',
            silk,
            (
                ((996 - 331) * 0.005, 0.012, 0.012, 0.000),
                ((996 - 342) * 0.005, 0.105, 0.135, 0.006),
                ((996 - 371) * 0.005, 0.170, 0.200, 0.014),
                ((996 - 388) * 0.005, 0.165, 0.180, 0.016),
                ((996 - 403) * 0.005, 0.115, 0.130, 0.010),
                ((996 - 408) * 0.005, 0.105, 0.110, 0.004),
            ),
            col,
            folds=12,
            cols=112,
            thickness=0.007,
            center=(0.43 * sign, -0.02),
            mode='cloth',
        )
        folded_lathe(
            f'试穿袖口{suffix}',
            lace,
            (
                ((996 - 404) * 0.005, 0.105, 0.115, 0.006),
                ((996 - 410) * 0.005, 0.110, 0.120, 0.008),
                ((996 - 423) * 0.005, 0.145, 0.150, 0.016),
                ((996 - 425) * 0.005, 0.140, 0.145, 0.016),
            ),
            col,
            folds=14,
            cols=96,
            scallop=0.014,
            thickness=0.005,
            center=(0.45 * sign, -0.02),
            mode='cloth',
        )
    ribbon_bow('试穿结', ribbon, lace, col, sakura_xyz(0, 71, 438), scale=2.05, facing=-1.0)
    ribbon_bow('试穿后结', ribbon, lace, col, sakura_xyz(0, -71, 438), scale=1.85, facing=1.0)
    gem('试穿腰星', ribbon, sakura_xyz(0, 88, 438), (0.042, 0.018, 0.042), col, mode='metal')


def build_bob(col, hair, fine, light):
    def cap_sample(time, around):
        angle = tau * around
        front = 0.5 * (1.0 + cos(angle))
        max_polar = 2.22 - 1.22 * front ** 1.06
        polar = max_polar * time
        volume = 1.0 + 0.014 * sin(18 * angle + polar * 5) * sin(polar)
        nape = 0.03 * (2.718281828 ** (-((angle - pi) / 0.62) ** 2 - ((polar - 2.05) / 0.34) ** 2))
        return (
            0.56 * sin(polar) * sin(angle) * volume,
            -0.54 * sin(polar) * cos(angle) * volume + 0.01,
            4.78 - 1.14 * (1.0 - cos(polar)) - nape,
        )

    cap = sheet('试穿短发', hair, 52, 144, cap_sample, col, True, 0.008)
    paint(cap, mode='hair', folds=18, origin=(0.0, 0.01), z0=3.48, z1=4.78)

    bangs = []
    for index in range(15):
        t = index / 14
        x = -0.34 + 0.68 * t
        sweep = 0.04 * sin((t - 0.5) * pi)
        bangs.append((
            (x * 0.18, -0.42, 4.58, 0.030),
            (x * 0.55 + sweep, -0.56, 4.44, 0.062),
            (x * 0.92 + sweep, -0.58, 4.28, 0.054),
            (x * 1.02, -0.52, 4.14, 0.018),
        ))
    for index, points in enumerate(bangs):
        lock(
            '试穿刘海' if index == 0 else f'试穿刘海.{index:03d}',
            hair if index % 2 == 0 else light,
            points,
            col,
            ratio=0.44,
            strand=fine,
        )
    for layer, z_shift in enumerate((0.00, 0.05)):
        for index in range(11):
            t = index / 10
            x = -0.30 + 0.60 * t
            lock(
                f'试穿刘海层{layer}{index}',
                light if (index + layer) % 2 else hair,
                (
                    (x * 0.16, -0.40, 4.60 - z_shift, 0.024),
                    (x * 0.62, -0.54, 4.46 - z_shift, 0.048),
                    (x * 0.96, -0.56, 4.30 - z_shift, 0.040),
                    (x * 1.04, -0.50, 4.18 - z_shift, 0.014),
                ),
                col,
                ratio=0.42,
                strand=fine,
            )

    for sign, suffix in ((-1, ''), (1, '.001')):
        for lock_i in range(12):
            yaw = lock_i / 11
            lock(
                f'试穿侧发{suffix}' if lock_i == 0 else f'试穿侧发{suffix}.{lock_i:03d}',
                hair if lock_i % 2 == 0 else light,
                (
                    (0.18 * sign + 0.10 * yaw * sign, -0.10 + 0.08 * yaw, 4.56, 0.038),
                    (0.40 * sign + 0.06 * yaw * sign, -0.22 + 0.10 * yaw, 4.30, 0.058),
                    (0.52 * sign, -0.16 + 0.08 * yaw, 4.00, 0.052),
                    (0.46 * sign, -0.08 + 0.04 * yaw, 3.74, 0.034),
                    (0.34 * sign, -0.02, 3.56, 0.014),
                ),
                col,
                ratio=0.46,
                strand=fine,
            )
        for lock_i in range(11):
            yaw = lock_i / 10
            lock(
                f'试穿后发{suffix}' if lock_i == 0 else f'试穿后发{suffix}.{lock_i:03d}',
                hair if lock_i < 6 else light,
                (
                    (0.04 * sign + 0.10 * yaw * sign, 0.14, 4.50, 0.040),
                    (0.12 * sign + 0.22 * yaw * sign, 0.36, 4.18, 0.058),
                    (0.14 * sign + 0.24 * yaw * sign, 0.42, 3.84, 0.050),
                    (0.10 * sign + 0.16 * yaw * sign, 0.34, 3.58, 0.028),
                    (0.06 * sign + 0.10 * yaw * sign, 0.26, 3.46, 0.012),
                ),
                col,
                ratio=0.50,
                strand=fine,
            )
        for lock_i, drop in enumerate((0.00, 0.06, 0.12, 0.18)):
            lock(
                f'试穿内层{suffix}{lock_i}',
                hair,
                (
                    (0.16 * sign, 0.02, 4.48 - drop, 0.034),
                    (0.34 * sign, 0.10, 4.18 - drop, 0.050),
                    (0.40 * sign, 0.08, 3.86 - drop, 0.042),
                    (0.32 * sign, 0.04, 3.62 - drop, 0.016),
                ),
                col,
                ratio=0.48,
                strand=fine,
            )
        lock(
            f'试穿鬓发{suffix}',
            light,
            (
                (0.14 * sign, -0.30, 4.54, 0.030),
                (0.30 * sign, -0.42, 4.34, 0.048),
                (0.38 * sign, -0.36, 4.12, 0.036),
                (0.32 * sign, -0.26, 3.94, 0.014),
            ),
            col,
            ratio=0.44,
            strand=fine,
        )
        lock(
            f'试穿太阳穴{suffix}',
            hair,
            (
                (0.20 * sign, -0.20, 4.60, 0.036),
                (0.42 * sign, -0.32, 4.38, 0.054),
                (0.50 * sign, -0.26, 4.10, 0.044),
                (0.42 * sign, -0.14, 3.82, 0.016),
            ),
            col,
            ratio=0.46,
            strand=fine,
        )
        lock(
            f'试穿额角{suffix}',
            hair,
            (
                (0.16 * sign, -0.36, 4.56, 0.034),
                (0.34 * sign, -0.44, 4.38, 0.050),
                (0.42 * sign, -0.38, 4.18, 0.038),
                (0.36 * sign, -0.28, 4.00, 0.014),
            ),
            col,
            ratio=0.44,
            strand=fine,
        )
        lock(
            f'试穿耳发{suffix}',
            light,
            (
                (0.28 * sign, -0.08, 4.42, 0.028),
                (0.46 * sign, -0.10, 4.18, 0.042),
                (0.48 * sign, -0.06, 3.92, 0.034),
                (0.38 * sign, -0.02, 3.70, 0.012),
            ),
            col,
            ratio=0.44,
            strand=fine,
        )
        lock(
            f'试穿冠侧{suffix}',
            hair,
            (
                (0.16 * sign, 0.00, 4.74, 0.034),
                (0.36 * sign, 0.06, 4.56, 0.050),
                (0.46 * sign, 0.04, 4.32, 0.042),
                (0.42 * sign, 0.00, 4.10, 0.016),
            ),
            col,
            ratio=0.46,
            strand=fine,
        )
        lock(
            f'试穿冠侧亮{suffix}',
            light,
            (
                (0.22 * sign, 0.08, 4.70, 0.028),
                (0.40 * sign, 0.12, 4.50, 0.042),
                (0.48 * sign, 0.08, 4.26, 0.034),
                (0.40 * sign, 0.04, 4.06, 0.012),
            ),
            col,
            ratio=0.44,
            strand=fine,
        )
    lock(
        '试穿顶发',
        light,
        (
            (0.00, -0.04, 4.78, 0.030),
            (0.02, -0.18, 4.66, 0.048),
            (0.00, -0.30, 4.54, 0.036),
            (-0.02, -0.28, 4.42, 0.014),
        ),
        col,
        ratio=0.46,
        strand=fine,
    )
    for index, yaw in enumerate((-0.72, -0.56, -0.40, -0.24, -0.08, 0.08, 0.24, 0.40, 0.56, 0.72)):
        lock(
            f'试穿冠发{index}',
            hair if index % 2 == 0 else light,
            (
                (yaw * 0.14, 0.02, 4.80, 0.030),
                (yaw * 0.38, -0.04, 4.66, 0.046),
                (yaw * 0.62, -0.10, 4.46, 0.040),
                (yaw * 0.74, -0.12, 4.22, 0.016),
            ),
            col,
            ratio=0.44,
            strand=fine,
        )
    for index, yaw in enumerate((-0.62, -0.42, -0.22, 0.00, 0.22, 0.42, 0.62)):
        lock(
            f'试穿顶盖{index}',
            hair if index % 2 == 0 else light,
            (
                (yaw * 0.18, 0.12, 4.78, 0.030),
                (yaw * 0.36, 0.28, 4.58, 0.046),
                (yaw * 0.44, 0.34, 4.34, 0.038),
                (yaw * 0.36, 0.28, 4.10, 0.014),
            ),
            col,
            ratio=0.46,
            strand=fine,
        )
    for sign, suffix in ((-1, ''), (1, '.001')):
        for lock_i, yaw in enumerate((0.18, 0.34, 0.50, 0.66)):
            lock(
                f'试穿顶侧{suffix}{lock_i}',
                hair if lock_i % 2 == 0 else light,
                (
                    (0.10 * sign + 0.08 * yaw * sign, 0.06, 4.76, 0.028),
                    (0.28 * sign + 0.10 * yaw * sign, 0.04, 4.58, 0.044),
                    (0.42 * sign + 0.08 * yaw * sign, -0.02, 4.36, 0.038),
                    (0.46 * sign, -0.04, 4.14, 0.014),
                ),
                col,
                ratio=0.44,
                strand=fine,
            )
    gem('试穿发夹', light, (0.30, -0.30, 4.32), (0.018, 0.010, 0.028), col)
    gem('试穿发夹珠', light, (0.32, -0.32, 4.28), (0.010, 0.008, 0.010), col)


def build_plain_shoes(col, leather, sole, bow, lining):
    def one(sign, suffix):
        center = shoe_center(sign)
        folded_lathe(
            f'试穿便鞋{suffix}',
            leather,
            (
                (0.04, 0.102, 0.176, 0.005),
                (0.10, 0.108, 0.188, 0.006),
                (0.17, 0.098, 0.146, 0.005),
                (0.25, 0.088, 0.108, 0.004),
                (0.33, 0.080, 0.086, 0.003),
            ),
            col,
            folds=10,
            cols=72,
            thickness=0.007,
            center=center,
            mode='vinyl',
        )
        folded_lathe(
            f'试穿便鞋衬{suffix}',
            lining,
            (
                (0.10, 0.088, 0.148, 0.003),
                (0.22, 0.082, 0.112, 0.003),
                (0.30, 0.074, 0.082, 0.002),
            ),
            col,
            folds=8,
            cols=48,
            thickness=0.004,
            center=center,
            mode='cloth',
        )
        folded_lathe(
            f'试穿便鞋底{suffix}',
            sole,
            (
                (0.00, 0.108, 0.182, 0.003),
                (0.03, 0.112, 0.190, 0.003),
                (0.05, 0.108, 0.184, 0.003),
            ),
            col,
            folds=8,
            cols=56,
            thickness=0.005,
            center=center,
            mode='cloth',
        )
        sheet(
            f'便鞋带{suffix}',
            leather,
            8,
            48,
            lambda time, around, center=center: (
                center[0] + 0.092 * sin(tau * around),
                center[1] - 0.02 - 0.08 * max(0.0, -cos(tau * around)),
                0.18 + 0.04 * time,
            ),
            col,
            True,
            0.004,
        )
        paint(bpy.data.objects[f'便鞋带{suffix}'], mode='vinyl', folds=8, origin=center, z0=0.18, z1=0.22)
        ribbon_bow(
            f'便鞋结{suffix}',
            bow,
            lining,
            col,
            (center[0], center[1] - 0.13, 0.18),
            scale=0.52,
            facing=-1.0,
        )

    for sign, suffix in ((-1, ''), (1, '.001')):
        one(sign, suffix)


slots = {name: ensure_collection(name) for name in BATCH2_COLLECTIONS + REMAKE_COLLECTIONS}
for col in slots.values():
    replace_collection_objects(col)

eye = material('心愿 · 豆豆眼', '3a2420', 0.28)
duck = material('心愿 · 鸭嘴', 'ff9a3c', 0.32, coat=0.25)
lining = material('心愿 · 奶油滚边', 'fff0d9', 0.42, sheen=0.12, tint=True)
build_strawhat(
    slots['HeadwearStrawhat'],
    material('心愿 · 草帽', 'f0c85a', 0.62, sheen=0.08, tint=True),
    material('心愿 · 草帽丝带', 'ff7ea1', 0.34, sheen=0.22, tint=True),
    material('心愿 · 草帽结', 'ff7ea1', 0.32, sheen=0.24, tint=True),
    lining,
)
build_raincoat(
    slots['DressRaincoat'],
    material('心愿 · 雨衣', 'ffe566', 0.18, coat=0.55, tint=True),
    material('心愿 · 雨衣领', 'fff4b0', 0.28, sheen=0.10, tint=True),
    lining,
    duck,
    eye,
)
build_pajama_top(
    slots['TopPajama'],
    material('心愿 · 睡衣', '7cc6fe', 0.52, sheen=0.16, tint=True),
    material('心愿 · 睡衣边', 'e8f6ff', 0.46, sheen=0.12, tint=True),
    lining,
)
build_pajama_bottom(
    slots['BottomPajama'],
    bpy.data.materials['心愿 · 睡衣'],
    bpy.data.materials['心愿 · 睡衣边'],
)
build_sneaker(
    slots['ShoesSneaker'],
    material('心愿 · 运动鞋', 'fff8f0', 0.46, sheen=0.08, tint=True),
    material('心愿 · 鞋底', '8fbfae', 0.50, tint=True),
    material('心愿 · 鞋带', 'ffffff', 0.38, tint=True),
    material('心愿 · 鞋侧条', '8ce0c5', 0.40, sheen=0.10, tint=True),
)
build_rainboot(
    slots['ShoesRainboot'],
    material('心愿 · 雨靴', 'ffe566', 0.16, coat=0.62, tint=True),
    material('心愿 · 雨靴口', 'fff4b0', 0.30, tint=True),
    material('心愿 · 雨靴底', 'e0b84a', 0.48, tint=True),
    duck,
    eye,
)
build_slipper(
    slots['ShoesSlipper'],
    material('心愿 · 拖鞋', 'ff85a1', 0.72, sheen=0.28, tint=True),
    material('心愿 · 兔鼻', 'ff9eb5', 0.48, sheen=0.12, tint=True),
    eye,
)
build_jetpack(
    slots['BackJetpack'],
    material('心愿 · 火箭包', '7cc6fe', 0.28, coat=0.25, tint=True),
    material('心愿 · 火箭金属', 'e8eef2', 0.24, 0.62, tint=True),
    material('心愿 · 火箭焰', 'ff9a5a', 0.32, emit=1.4, tint=True),
    material('心愿 · 火箭带', 'd7e8f4', 0.48, tint=True),
)
build_wand(
    slots['HandWand'],
    material('心愿 · 魔法棒', 'fff8ee', 0.34, sheen=0.08, tint=True),
    material('心愿 · 魔法星', 'ffd15a', 0.18, 0.48, emit=0.25, tint=True),
    material('心愿 · 魔法结', 'ff85a1', 0.32, sheen=0.22, tint=True),
    lining,
)
build_plush(
    slots['HandPlush'],
    material('心愿 · 泰迪', 'c48a62', 0.78, sheen=0.30, tint=True),
    material('心愿 · 泰迪内衬', 'e8c2a4', 0.62, sheen=0.16, tint=True),
    material('心愿 · 泰迪结', 'ff7ea1', 0.34, sheen=0.20, tint=True),
    lining,
    eye,
)
build_lollipop(
    slots['HandLollipop'],
    material('心愿 · 糖杆', 'ffffff', 0.32, tint=True),
    material('心愿 · 棒棒糖', 'ff85a1', 0.12, coat=0.85, tint=True),
)
build_mint_dress(
    slots['DressAlt'],
    material('换装试穿 · 薄荷', '8ce0c5', 0.36, sheen=0.18, tint=True),
    material('换装试穿 · 奶油', 'fff0d9', 0.42, sheen=0.12, tint=True),
    material('换装试穿 · 薄荷结', '5fbfa6', 0.32, sheen=0.20, tint=True),
)
hair_mat = bpy.data.materials.get('巧克力栗素发')
if hair_mat is None:
    hair_mat = material('巧克力栗素发', '60332f', 0.46, sheen=0.08, tint=True)
else:
    material('巧克力栗素发', '60332f', 0.46, sheen=0.08, tint=True)
build_bob(
    slots['HairAlt'],
    hair_mat,
    material('心愿 · 短发丝', '7a4338', 0.44, tint=True),
    material('心愿 · 短发亮', '8a5344', 0.42, sheen=0.10, tint=True),
)
build_plain_shoes(
    slots['ShoesAlt'],
    material('换装试穿 · 便鞋', 'fff4ea', 0.28, coat=0.35, tint=True),
    material('换装试穿 · 便鞋底', 'c45d72', 0.42, tint=True),
    material('换装试穿 · 便鞋结', 'fff0d9', 0.34, sheen=0.18, tint=True),
    lining,
)

bpy.ops.wm.save_mainfile()
print(f'saved {source.relative_to(root)}')
print('batch2', {name: len(slots[name].objects) for name in BATCH2_COLLECTIONS})
print('remake', {name: len(slots[name].objects) for name in REMAKE_COLLECTIONS})
