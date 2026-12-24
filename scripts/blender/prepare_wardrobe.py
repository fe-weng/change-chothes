"""Prepare a wardrobe working copy from the P1.13 Sakura blend.

Opens only assets/blender/wardrobe/sakura-c.blend. Does not rebuild P1.13
and does not write the display GLB.
"""
from math import cos, sin, tau
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector


root = Path(__file__).resolve().parents[2]
source = root / 'assets/blender/wardrobe/sakura-c.blend'
p113 = root / 'assets/blender/p1.13/sakura-c.blend'

HEADWEAR_PREFIXES = ('金冠', '八重樱 · 花瓣', '花瓣金边', '花蕊', '星芒', '珍珠', '金叶')
SLOT_COLLECTIONS = (
    'Face', 'Body', 'Hair', 'HairAlt', 'Headwear',
    'DressSakura', 'DressAlt', 'Shoes', 'ShoesAlt',
)
MOUNT_NAMES = ('HairMount', 'HeadwearMount', 'DressMount', 'ShoesMount', 'HandMount')
BONE_CHAIN = (
    ('hips', None, (0.0, 0.0, 2.08), (0.0, 0.0, 2.28)),
    ('torso', 'hips', (0.0, 0.0, 2.28), (0.0, 0.0, 3.18)),
    ('head', 'torso', (0.0, 0.0, 3.42), (0.0, 0.0, 4.05)),
    ('leftArm', 'torso', (-0.28, 0.0, 3.15), (-0.52, -0.02, 2.72)),
    ('leftElbow', 'leftArm', (-0.52, -0.02, 2.72), (-0.78, -0.08, 2.38)),
    ('rightArm', 'torso', (0.28, 0.0, 3.15), (0.52, -0.02, 2.72)),
    ('rightElbow', 'rightArm', (0.52, -0.02, 2.72), (0.78, -0.08, 2.38)),
    ('handR', 'rightElbow', (0.86, -0.12, 2.28), (0.96, -0.16, 2.18)),
    ('leftLeg', 'hips', (-0.20, 0.0, 2.02), (-0.21, 0.0, 0.32)),
    ('rightLeg', 'hips', (0.20, 0.0, 2.02), (0.21, 0.0, 0.32)),
)


def fail(message):
    raise RuntimeError(message)


if Path(bpy.data.filepath).resolve() != source.resolve():
    fail(f'请打开工作副本 {source.relative_to(root)}，不要改 P1.13 原工程')
if source.resolve() == p113.resolve():
    fail('工作副本不能指向 P1.13 原工程')


def collection_by_prefix(prefix):
    for col in bpy.data.collections:
        if col.name.startswith(prefix):
            return col
    fail(f'找不到集合 {prefix}')


def ensure_collection(name):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def relink(obj, col):
    for owner in list(obj.users_collection):
        owner.objects.unlink(obj)
    col.objects.link(obj)


def material(name, color, rough=0.48, metal=0.0):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True
    mat.diffuse_color = (*color, 1)
    shader = next((node for node in mat.node_tree.nodes if node.type == 'BSDF_PRINCIPLED'), None)
    if shader is None:
        raise RuntimeError(f'材质 {name} 缺少 Principled BSDF')
    shader.inputs['Base Color'].default_value = (*color, 1)
    shader.inputs['Roughness'].default_value = rough
    shader.inputs['Metallic'].default_value = metal
    return mat


def mesh_object(name, mat, verts, faces, col):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.materials.append(mat)
    for poly in mesh.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def lathe(name, mat, rings, col, cols=48, cap_bottom=True, cap_top=True, center=(0.0, 0.0)):
    verts = []
    faces = []
    cx, cy = center
    for z, rx, ry in rings:
        for i in range(cols):
            angle = tau * i / cols
            verts.append((cx + rx * sin(angle), cy - ry * cos(angle), z))
    for row in range(len(rings) - 1):
        for i in range(cols):
            a = row * cols + i
            b = row * cols + (i + 1) % cols
            c = (row + 1) * cols + (i + 1) % cols
            d = (row + 1) * cols + i
            faces.append((a, b, c, d))
    if cap_bottom:
        base = len(verts)
        z, _, _ = rings[0]
        verts.append((cx, cy, z))
        for i in range(cols):
            faces.append((base, (i + 1) % cols, i))
    if cap_top:
        top = len(verts)
        z, _, _ = rings[-1]
        verts.append((cx, cy, z))
        start = (len(rings) - 1) * cols
        for i in range(cols):
            faces.append((top, start + i, start + (i + 1) % cols))
    return mesh_object(name, mat, verts, faces, col)


def open_front(obj, y_cut=-0.06):
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    faces = [face for face in bm.faces if face.calc_center_median().y < y_cut]
    if faces:
        bmesh.ops.delete(bm, geom=faces, context='FACES')
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def world_center(obj):
    corners = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return sum(corners, Vector()) / 8


def replace_object(name):
    obj = bpy.data.objects.get(name)
    if obj is None:
        return
    mesh = obj.data if obj.type == 'MESH' else None
    bpy.data.objects.remove(obj, do_unlink=True)
    if mesh is not None and mesh.users == 0:
        bpy.data.meshes.remove(mesh)


def tube(name, mat, points, radius, col, cols=12):
    verts = []
    faces = []
    pts = [Vector(point) for point in points]
    for index, point in enumerate(pts):
        if index == 0:
            tangent = (pts[1] - pts[0]).normalized()
        elif index == len(pts) - 1:
            tangent = (pts[-1] - pts[-2]).normalized()
        else:
            tangent = (pts[index + 1] - pts[index - 1]).normalized()
        helper = Vector((1.0, 0.0, 0.0)) if abs(tangent.x) < 0.86 else Vector((0.0, 1.0, 0.0))
        side = tangent.cross(helper).normalized()
        up = side.cross(tangent).normalized()
        for step in range(cols):
            angle = tau * step / cols
            verts.append(tuple(point + (side * cos(angle) + up * sin(angle)) * radius))
    for row in range(len(pts) - 1):
        for step in range(cols):
            a = row * cols + step
            b = row * cols + (step + 1) % cols
            c = (row + 1) * cols + (step + 1) % cols
            d = (row + 1) * cols + step
            faces.append((a, b, c, d))
    start = len(verts)
    verts.append(tuple(pts[0]))
    for step in range(cols):
        faces.append((start, (step + 1) % cols, step))
    end = len(verts)
    verts.append(tuple(pts[-1]))
    base = (len(pts) - 1) * cols
    for step in range(cols):
        faces.append((end, base + step, base + (step + 1) % cols))
    return mesh_object(name, mat, verts, faces, col)


def raise_mesh_top(obj, target_top, from_z):
    bpy.context.view_layer.update()
    world = [obj.matrix_world @ vertex.co for vertex in obj.data.vertices]
    current_top = max(point.z for point in world)
    if current_top >= target_top - 1e-4:
        return
    inverse = obj.matrix_world.inverted()
    lift = target_top - current_top
    span = max(current_top - from_z, 1e-6)
    for vertex, point in zip(obj.data.vertices, world):
        if point.z <= from_z:
            continue
        point.z += lift * (point.z - from_z) / span
        vertex.co = inverse @ point
    obj.data.update()


def stretch_mesh_z(obj, new_bottom, new_top):
    bpy.context.view_layer.update()
    world = [obj.matrix_world @ vertex.co for vertex in obj.data.vertices]
    zmin = min(point.z for point in world)
    zmax = max(point.z for point in world)
    span = max(zmax - zmin, 1e-6)
    inverse = obj.matrix_world.inverted()
    for vertex, point in zip(obj.data.vertices, world):
        point.z = new_bottom + (point.z - zmin) / span * (new_top - new_bottom)
        vertex.co = inverse @ point
    obj.data.update()


def ensure_body_fill(body_col, skin):
    replace_object('胸腰臀')
    replace_object('换装颈')
    replace_object('换装肩')
    replace_object('肩关节')
    replace_object('肩关节.001')
    lathe(
        '胸腰臀',
        skin,
        (
            (1.82, 0.220, 0.160),
            (1.94, 0.348, 0.208),
            (2.06, 0.402, 0.228),
            (2.16, 0.386, 0.220),
            (2.28, 0.312, 0.188),
            (2.40, 0.248, 0.162),
            (2.54, 0.214, 0.148),
            (2.74, 0.226, 0.162),
            (2.94, 0.262, 0.182),
            (3.08, 0.286, 0.192),
            (3.18, 0.268, 0.184),
        ),
        body_col,
        cols=56,
    )
    lathe(
        '换装颈',
        skin,
        (
            (3.34, 0.118, 0.108),
            (3.46, 0.102, 0.096),
            (3.58, 0.100, 0.094),
            (3.66, 0.104, 0.098),
        ),
        body_col,
        cols=32,
    )
    lathe(
        '换装肩',
        skin,
        (
            (3.16, 0.248, 0.176),
            (3.24, 0.286, 0.188),
            (3.32, 0.236, 0.164),
            (3.40, 0.148, 0.124),
        ),
        body_col,
        cols=48,
    )
    for sign, suffix in ((-1, ''), (1, '.001')):
        lathe(
            f'肩关节{suffix}',
            skin,
            (
                (3.08, 0.108, 0.098),
                (3.16, 0.136, 0.118),
                (3.24, 0.128, 0.112),
                (3.32, 0.086, 0.080),
            ),
            body_col,
            cols=28,
            center=(0.348 * sign, -0.012),
        )
        arm = bpy.data.objects.get('手臂与手掌' if sign < 0 else '手臂与手掌.001')
        if arm is not None:
            raise_mesh_top(arm, 3.26, 2.98)
    neck = bpy.data.objects.get('颈肩')
    if neck is not None:
        neck.hide_set(True)
        neck.hide_render = True
        neck.hide_viewport = True
    for sign, name in ((-1, '腿'), (1, '腿.001')):
        leg = bpy.data.objects.get(name)
        if leg is not None:
            stretch_mesh_z(leg, 0.12, 2.10)
    for sign, name in ((-1, '脚'), (1, '脚.001')):
        replace_object(name)
        lathe(
            name,
            skin,
            (
                (0.0, 0.062, 0.128),
                (0.040, 0.070, 0.142),
                (0.100, 0.066, 0.100),
                (0.170, 0.064, 0.078),
                (0.250, 0.070, 0.080),
                (0.330, 0.074, 0.082),
            ),
            body_col,
            cols=28,
            center=(0.200 * sign, -0.020),
        )


def ensure_alt_outfit(dress_col, hair_col, shoes_col, mint, cream, hair_mat, shoe_mat):
    if bpy.data.objects.get('试穿胸衣') is None:
        lathe(
            '试穿胸衣',
            mint,
            (
                (2.62, 0.250, 0.180),
                (2.86, 0.252, 0.182),
                (3.04, 0.268, 0.190),
                (3.20, 0.278, 0.196),
                (3.32, 0.188, 0.148),
            ),
            dress_col,
            cols=48,
            cap_top=False,
        )
        lathe(
            '试穿裙摆',
            mint,
            (
                (2.78, 0.258, 0.190),
                (2.40, 0.34, 0.26),
                (2.05, 0.43, 0.33),
                (1.72, 0.50, 0.38),
            ),
            dress_col,
            cols=48,
            cap_bottom=False,
            cap_top=False,
        )
        lathe(
            '试穿腰带',
            cream,
            (
                (2.68, 0.258, 0.186),
                (2.76, 0.262, 0.190),
            ),
            dress_col,
            cols=40,
            cap_bottom=False,
            cap_top=False,
        )
    replace_object('试穿短发')
    replace_object('试穿刘海')
    for index in range(1, 5):
        replace_object(f'试穿刘海.{index:03d}')
    replace_object('试穿侧发')
    replace_object('试穿侧发.001')
    cap = lathe(
        '试穿短发',
        hair_mat,
        (
            (3.76, 0.50, 0.42),
            (3.94, 0.545, 0.48),
            (4.14, 0.55, 0.50),
            (4.22, 0.54, 0.51),
            (4.44, 0.47, 0.45),
            (4.62, 0.28, 0.26),
            (4.74, 0.08, 0.07),
        ),
        hair_col,
        cols=80,
        cap_bottom=False,
        center=(0.0, 0.02),
    )
    mesh = cap.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    faces = [
        face for face in bm.faces
        if face.calc_center_median().y < -0.30 and face.calc_center_median().z < 4.16 and abs(face.calc_center_median().x) < 0.34
    ]
    if faces:
        bmesh.ops.delete(bm, geom=faces, context='FACES')
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    bang_roots = (-0.22, -0.11, 0.0, 0.11, 0.22)
    for index, root_x in enumerate(bang_roots):
        tube(
            '试穿刘海' if index == 0 else f'试穿刘海.{index:03d}',
            hair_mat,
            (
                (root_x * 0.72, -0.42, 4.46),
                (root_x, -0.50, 4.34),
                (root_x * 1.05, -0.52, 4.22),
                (root_x * 0.92, -0.48, 4.12),
            ),
            0.055 if index in (0, 4) else 0.062,
            hair_col,
            cols=10,
        )
    for sign, suffix in ((-1, ''), (1, '.001')):
        lathe(
            f'试穿侧发{suffix}',
            hair_mat,
            (
                (3.68, 0.13, 0.18),
                (3.88, 0.16, 0.20),
                (4.10, 0.15, 0.19),
                (4.28, 0.11, 0.14),
                (4.40, 0.07, 0.09),
            ),
            hair_col,
            cols=28,
            center=(0.40 * sign, -0.22),
        )
    for sign, suffix in ((-1, ''), (1, '.001')):
        shoe_name = f'试穿便鞋{suffix}'
        if bpy.data.objects.get(shoe_name) is None:
            lathe(
                shoe_name,
                shoe_mat,
                (
                    (0.0, 0.086, 0.138),
                    (0.040, 0.090, 0.146),
                    (0.120, 0.082, 0.108),
                    (0.210, 0.074, 0.082),
                    (0.300, 0.070, 0.072),
                ),
                shoes_col,
                cols=28,
                center=(0.215 * sign, -0.060),
            )


def remap_face_back():
    head = bpy.data.objects.get('脸颊 · 眉骨 · 下颌')
    if head is None or head.type != 'MESH':
        raise RuntimeError('找不到头部网格')
    while len(head.data.materials) > 1:
        head.data.materials.pop(index=1)
    uv = head.data.uv_layers.active
    if uv is None:
        raise RuntimeError('头部缺少 UV')
    skin_uv = (0.50, 0.86)
    for poly in head.data.polygons:
        poly.material_index = 0
        poly.use_smooth = True
        center = head.matrix_world @ poly.center
        painted = center.y < -0.08 and abs(center.x) < 0.40 and 3.52 < center.z < 4.46
        if painted:
            continue
        for loop_index in poly.loop_indices:
            uv.data[loop_index].uv = skin_uv


def reshape_ears(body_col, skin, inner):
    for sign, suffix in ((-1, ''), (1, '.001')):
        replace_object(f'耳廓{suffix}')
        replace_object(f'耳窝{suffix}')
        replace_object(f'耳垂{suffix}')
        helix = []
        bowl = []
        for index in range(22):
            turn = index / 21
            angle = -0.72 + turn * 4.55
            helix.append((
                0.458 * sign,
                -0.188 + 0.046 * cos(angle),
                3.786 + 0.064 * sin(angle),
            ))
            bowl.append((
                0.470 * sign,
                -0.186 + 0.024 * cos(angle + 0.18),
                3.790 + 0.034 * sin(angle + 0.18),
            ))
        tube(f'耳廓{suffix}', skin, helix, 0.018, body_col, cols=12)
        tube(f'耳窝{suffix}', inner, bowl, 0.009, body_col, cols=10)
        lathe(
            f'耳垂{suffix}',
            skin,
            (
                (3.688, 0.016, 0.020),
                (3.712, 0.020, 0.024),
                (3.736, 0.014, 0.018),
            ),
            body_col,
            cols=16,
            center=(0.468 * sign, -0.214),
        )


def organize_slots():
    slots = {name: ensure_collection(name) for name in SLOT_COLLECTIONS}

    def source_objects(prefix, slot_name):
        found = []
        source = next((col for col in bpy.data.collections if col.name.startswith(prefix)), None)
        if source is not None:
            found.extend(list(source.objects))
        found.extend(obj for obj in slots[slot_name].objects if obj not in found)
        return found

    for obj in source_objects('01', 'Face'):
        relink(obj, slots['Face'])
    for obj in source_objects('04', 'Body'):
        relink(obj, slots['Body'])
    for obj in source_objects('02', 'Hair'):
        relink(obj, slots['Hair'])
    crown_objects = []
    crown_src = next((col for col in bpy.data.collections if col.name.startswith('03')), None)
    if crown_src is not None:
        crown_objects.extend(list(crown_src.objects))
    for obj in crown_objects:
        target = slots['Headwear'] if obj.name.startswith(HEADWEAR_PREFIXES) and world_center(obj).z > 4.2 else slots['Hair']
        relink(obj, target)
    for obj in source_objects('05', 'DressSakura') + source_objects('06', 'DressSakura'):
        relink(obj, slots['DressSakura'])
    for obj in source_objects('07', 'Shoes'):
        relink(obj, slots['Shoes'])
    return slots


def ensure_rig():
    if bpy.data.objects.get('SakuraRig') is None:
        arm_data = bpy.data.armatures.new('SakuraRig')
        arm_obj = bpy.data.objects.new('SakuraRig', arm_data)
        bpy.context.scene.collection.objects.link(arm_obj)
        bpy.context.view_layer.objects.active = arm_obj
        bpy.ops.object.mode_set(mode='EDIT')
        bones = {}
        for name, parent, head, tail in BONE_CHAIN:
            bone = arm_data.edit_bones.new(name)
            bone.head = head
            bone.tail = tail
            if parent:
                bone.parent = bones[parent]
            bones[name] = bone
        bpy.ops.object.mode_set(mode='OBJECT')
    mounts = {
        'HairMount': (0.0, 0.0, 4.04),
        'HeadwearMount': (0.0, -0.07, 4.64),
        'DressMount': (0.0, 0.0, 3.02),
        'ShoesMount': (0.0, -0.06, 0.13),
        'HandMount': (0.93, -0.13, 2.245),
    }
    for name, location in mounts.items():
        empty = bpy.data.objects.get(name)
        if empty is None:
            empty = bpy.data.objects.new(name, None)
            empty.empty_display_type = 'PLAIN_AXES'
            empty.empty_display_size = 0.08
            bpy.context.scene.collection.objects.link(empty)
        empty.parent = None
        empty.location = location


slots = organize_slots()
skin = bpy.data.materials['蜜桃瓷肌']
plain_skin = material('蜜桃瓷肌素体', tuple(skin.diffuse_color[:3]), 0.48)
ensure_body_fill(slots['Body'], plain_skin)
remap_face_back()
reshape_ears(slots['Body'], plain_skin, bpy.data.materials['耳粉'])
ensure_alt_outfit(
    slots['DressAlt'],
    slots['HairAlt'],
    slots['ShoesAlt'],
    material('换装试穿 · 薄荷', (0.45, 0.78, 0.70), 0.42),
    material('换装试穿 · 奶油', (0.96, 0.90, 0.78), 0.5),
    material('巧克力栗素发', tuple(bpy.data.materials['巧克力栗'].diffuse_color[:3]), 0.46),
    material('换装试穿 · 便鞋', (0.93, 0.86, 0.72), 0.38),
)
ensure_rig()
bpy.ops.wm.save_mainfile()
print(f'saved {source.relative_to(root)}')
print('slots', {name: len(slots[name].objects) for name in SLOT_COLLECTIONS})
print('mounts', [name for name in MOUNT_NAMES if bpy.data.objects.get(name)])
print('bones', [bone.name for bone in bpy.data.objects['SakuraRig'].data.bones])
