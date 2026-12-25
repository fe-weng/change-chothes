"""Rebuild only DressAlt as a casual Peter Pan A-line dress.

Opens the wardrobe working copy. Does not rebuild HairAlt, ShoesAlt, or any
second-batch collection. Does not run sakura.py or prepare_wardrobe_batch2.py.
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
PROTECTED = (
    'Body',
    'Face',
    'Hair',
    'HairAlt',
    'Headwear',
    'HeadwearStrawhat',
    'DressSakura',
    'DressRaincoat',
    'TopPajama',
    'BottomPajama',
    'Shoes',
    'ShoesAlt',
    'ShoesSneaker',
    'ShoesRainboot',
    'ShoesSlipper',
    'BackJetpack',
    'HandWand',
    'HandPlush',
    'HandLollipop',
)


def fail(message):
    raise RuntimeError(message)


if Path(bpy.data.filepath).resolve() != source.resolve():
    fail(f'请打开工作副本 {source.relative_to(root)}，不要改 P1.13 原工程')
if source.resolve() == p113.resolve():
    fail('工作副本不能指向 P1.13 原工程')


def srgb(code):
    return tuple((value / 255) ** 2.2 for value in bytes.fromhex(code))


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


def paint(obj, mode='cloth', folds=12, origin=(0.0, 0.0), z0=0.0, z1=1.0, axis=None):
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


def folded_lathe(name, mat, rings, col, folds=16, cols=112, scallop=0.0, thickness=0.008, center=(0.0, 0.0)):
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
    paint(obj, mode='cloth', folds=folds, origin=center, z0=keys[0][0], z1=keys[-1][0])
    return obj


def folded_tube(name, mat, points, radius, col, folds=8, cols=32, thickness=0.006, taper=0.82):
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
    paint(obj, mode='cloth', folds=folds, axis=(samples[0], samples[-1]), z0=samples[0].z, z1=samples[-1].z)
    return obj


def tube(name, mat, points, radius, col, cols=12):
    return folded_tube(name, mat, points, radius, col, folds=0, cols=cols, thickness=0.0, taper=1.0)


def stroke(name, mat, points, radius, col, cyclic=False):
    path = list(points)
    if cyclic and path:
        path = path + [path[0]]
    return tube(name, mat, path, radius, col, cols=10)


def gem(name, mat, center, size, col):
    def sample(time, around):
        angle = tau * around
        return (
            center[0] + size[0] * sin(pi * time) * sin(angle),
            center[1] + size[1] * sin(pi * time) * cos(angle),
            center[2] - size[2] * cos(pi * time),
        )

    obj = sheet(name, mat, 14, 24, sample, col, True, 0.0)
    paint(obj, mode='cloth', folds=6, origin=(center[0], center[1]), z0=center[2] - size[2], z1=center[2] + size[2])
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
        wing = sheet(f'{prefix}翼{suffix}', mat, 28, 36, loop(sign), col, True, 0.004)
        paint(wing, mode='cloth', folds=8, origin=(cx, cy), z0=cz - 0.06 * scale, z1=cz + 0.06 * scale)
        stroke(
            f'{prefix}滚边{suffix}',
            lining,
            [loop(sign)(1.0, index / 36) for index in range(36)],
            0.0026 * scale,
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

        ribbon = sheet(f'{prefix}尾{suffix}', mat, 18, 16, tail, col, False, 0.0035)
        paint(ribbon, mode='cloth', folds=6, origin=(cx, cy), z0=cz - 0.11 * scale, z1=cz)

    def knot(time, around):
        x = 2.0 * time - 1.0
        roll = 1.0 - 0.22 * x ** 6 + 0.06 * cos(2 * pi * x)
        angle = tau * around
        return (
            cx + 0.018 * scale * x,
            cy + facing * 0.016 * scale * roll * cos(angle),
            cz - 0.016 * scale * roll * sin(angle),
        )

    knot_obj = sheet(f'{prefix}心', mat, 16, 28, knot, col, True, 0.003)
    paint(knot_obj, mode='cloth', folds=6, origin=(cx, cy), z0=cz - 0.02 * scale, z1=cz + 0.02 * scale)
    gem(f'{prefix}结心', lining, (cx, cy + facing * 0.014 * scale, cz), (0.012 * scale, 0.008 * scale, 0.012 * scale), col)


def replace_collection_objects(col):
    for obj in list(col.objects):
        data = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if data is not None and data.users == 0:
            if isinstance(data, bpy.types.Mesh):
                bpy.data.meshes.remove(data)
            elif isinstance(data, bpy.types.Curve):
                bpy.data.curves.remove(data)


def collection_counts():
    counts = {}
    for name in PROTECTED:
        col = bpy.data.collections.get(name)
        if col is None:
            fail(f'缺少受保护集合 {name}')
        counts[name] = len(col.objects)
    return counts


def join_into(target_name, extra_names):
    target = bpy.data.objects.get(target_name)
    if target is None:
        fail(f'缺少 {target_name}')
    bpy.ops.object.select_all(action='DESELECT')
    target.select_set(True)
    for name in extra_names:
        obj = bpy.data.objects.get(name)
        if obj is None:
            fail(f'缺少 {name}')
        obj.select_set(True)
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.join()
    target.name = target_name
    if target.data is not None:
        target.data.name = target_name
    target.select_set(False)
    return target


def build_mint_aline(col, silk, cream, ribbon):
    folded_lathe(
        '试穿胸衣',
        silk,
        (
            (3.385, 0.172, 0.156, 0.002),
            (3.35, 0.220, 0.194, 0.003),
            (3.26, 0.286, 0.232, 0.006),
            (3.16, 0.418, 0.248, 0.008),
            (3.04, 0.402, 0.238, 0.008),
            (2.90, 0.338, 0.224, 0.006),
            (2.72, 0.302, 0.214, 0.006),
        ),
        col,
        folds=14,
        cols=128,
        thickness=0.009,
    )
    folds = 20

    def skirt(time, around):
        angle = tau * around
        phase = tau * folds * around
        pleat = 0.018 * cos(phase) + 0.007 * cos(2 * phase)
        radius = 0.268 + (0.50 - 0.268) * (time ** 0.78) + pleat * (0.30 + 0.70 * time)
        z = 2.74 + (1.60 - 2.74) * time + 0.016 * (time ** 4) * cos(phase)
        return (radius * sin(angle), -radius * 0.92 * cos(angle), z)

    sheet('试穿裙摆', silk, 42, folds * 12, skirt, col, True, 0.010)
    paint(bpy.data.objects['试穿裙摆'], mode='cloth', folds=folds, origin=(0.0, 0.0), z0=1.58, z1=2.74)
    stroke(
        '试穿裙摆滚边',
        cream,
        [skirt(1.0, index / 240) for index in range(240)],
        0.006,
        col,
        cyclic=True,
    )

    def ruffle(time, around):
        angle = tau * around
        phase = tau * 24 * around
        radius = 0.496 + 0.046 * time + 0.014 * cos(phase)
        z = 1.62 - 0.078 * time + 0.014 * time * cos(phase)
        return (radius * sin(angle), -radius * 0.92 * cos(angle), z)

    sheet('试穿裙摆荷叶', cream, 10, 24 * 10, ruffle, col, True, 0.006)
    paint(bpy.data.objects['试穿裙摆荷叶'], mode='cloth', folds=24, origin=(0.0, 0.0), z0=1.52, z1=1.64)

    folded_lathe(
        '试穿腰带',
        ribbon,
        (
            (2.70, 0.272, 0.210, 0.004),
            (2.76, 0.282, 0.218, 0.004),
            (2.82, 0.272, 0.210, 0.004),
        ),
        col,
        folds=12,
        cols=96,
        thickness=0.005,
    )

    for sign, suffix in ((-1, ''), (1, '.001')):
        def collar(time, across, sign=sign):
            theta = 0.08 + 1.28 * across
            roundness = sin(across * pi) ** 0.55
            radius = 0.168 + (0.092 + 0.036 * (1.0 - across)) * time * (0.62 + 0.38 * roundness)
            x = sign * radius * sin(theta)
            y = -0.07 - radius * cos(theta) * 0.78 - 0.018 * time
            z = 3.34 - 0.015 * time - 0.14 * (1.0 - across) ** 1.05 * time + 0.010 * sin(time * pi)
            return (x, y, z)

        sheet(f'试穿娃娃领{suffix}', cream, 16, 28, collar, col, False, 0.005)
        paint(bpy.data.objects[f'试穿娃娃领{suffix}'], mode='cloth', folds=6, origin=(0.0, -0.08), z0=3.18, z1=3.34)
        stroke(
            f'试穿领缘{suffix}',
            ribbon,
            [collar(1.0, index / 28) for index in range(29)],
            0.0036,
            col,
        )

        folded_lathe(
            f'试穿胸衣侧{suffix}',
            silk,
            (
                (3.30, 0.148, 0.140, 0.004),
                (3.16, 0.162, 0.152, 0.006),
                (3.02, 0.158, 0.148, 0.006),
                (2.94, 0.146, 0.138, 0.004),
            ),
            col,
            folds=10,
            cols=48,
            thickness=0.007,
            center=(0.274 * sign, -0.008),
        )
        folded_lathe(
            f'试穿胸衣肩{suffix}',
            silk,
            (
                (3.424, 0.152, 0.142, 0.002),
                (3.34, 0.214, 0.196, 0.004),
                (3.22, 0.242, 0.220, 0.006),
                (3.06, 0.226, 0.206, 0.005),
            ),
            col,
            folds=10,
            cols=72,
            thickness=0.008,
            center=(0.270 * sign, -0.008),
        )
        folded_lathe(
            f'试穿袖{suffix}',
            silk,
            (
                (3.386, 0.168, 0.174, 0.002),
                (3.32, 0.180, 0.186, 0.006),
                (3.20, 0.190, 0.196, 0.010),
                (3.10, 0.178, 0.184, 0.010),
                (3.02, 0.160, 0.166, 0.008),
                (2.978, 0.148, 0.154, 0.005),
            ),
            col,
            folds=12,
            cols=96,
            thickness=0.007,
            center=(0.378 * sign, -0.016),
        )
        folded_lathe(
            f'试穿袖口{suffix}',
            cream,
            (
                (2.958, 0.140, 0.146, 0.005),
                (3.002, 0.152, 0.158, 0.007),
                (3.048, 0.146, 0.152, 0.005),
            ),
            col,
            folds=12,
            cols=64,
            scallop=0.005,
            thickness=0.005,
            center=(0.378 * sign, -0.016),
        )

    for index, height in enumerate((3.16, 3.04, 2.92)):
        gem(f'试穿扣{index}', cream, (0.0, -0.262, height), (0.016, 0.010, 0.016), col)

    ribbon_bow('试穿结', ribbon, cream, col, (0.0, -0.236, 2.76), scale=0.78, facing=-1.0)
    join_into(
        '试穿胸衣',
        ('试穿胸衣肩', '试穿胸衣肩.001', '试穿胸衣侧', '试穿胸衣侧.001'),
    )


before = collection_counts()
dress = bpy.data.collections.get('DressAlt')
if dress is None:
    fail('缺少集合 DressAlt')
replace_collection_objects(dress)
build_mint_aline(
    dress,
    material('换装试穿 · 薄荷', '8ce0c5', 0.36, sheen=0.18, tint=True),
    material('换装试穿 · 奶油', 'fff0d9', 0.42, sheen=0.12, tint=True),
    material('换装试穿 · 薄荷结', '5fbfa6', 0.32, sheen=0.20, tint=True),
)
after = collection_counts()
if after != before:
    fail(f'受保护集合被改动: {before} -> {after}')
if len(dress.objects) < 12:
    fail(f'DressAlt 物件过少: {len(dress.objects)}')
names = {obj.name for obj in dress.objects}
for required in ('试穿胸衣', '试穿裙摆', '试穿袖', '试穿袖.001', '试穿袖口', '试穿袖口.001', '试穿娃娃领', '试穿娃娃领.001'):
    if required not in names:
        fail(f'DressAlt 缺少 {required}')
for banned in ('试穿裙片0', '试穿衬裙0', '试穿翻领前-1', '试穿后结', '试穿肩', '试穿肩.001', '试穿腋', '试穿腋.001', '试穿胸衣肩', '试穿胸衣肩.001', '试穿胸衣侧', '试穿胸衣侧.001'):
    if banned in names:
        fail(f'DressAlt 仍留着应合并或旧部件 {banned}')

bpy.ops.wm.save_mainfile()
print(f'saved {source.relative_to(root)}')
print('dressAlt', len(dress.objects))
print('protected', after)
