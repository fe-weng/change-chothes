"""Export the wardrobe working copy as a switchable skinned GLB.

Does not overwrite P1.13 or legacy preview files. Skips clothing-to-skin
FabricAO so removing a bow or swapping a dress cannot leave baked shadows.
Skinning happens after join and decimate so every slot shares SakuraRig.
"""
from pathlib import Path
import json
import math
import struct

import bpy
import numpy as np
from mathutils import Matrix


root = Path(__file__).resolve().parents[2]
source = root / 'assets/blender/wardrobe/sakura-c.blend'
target = root / 'assets/preview/wardrobe/sakura-dress.glb'
forbidden = {
    (root / 'assets/preview/sakura-c.glb').resolve(),
    (root / 'assets/preview/p1.13/sakura-c.glb').resolve(),
}

SLOTS = {
    'Face': 1.0,
    'Body': 0.82,
    'Hair': 0.20,
    'HairAlt': 1.0,
    'Headwear': 0.28,
    'HeadwearStrawhat': 1.0,
    'DressSakura': 0.20,
    'DressAlt': 1.0,
    'DressRaincoat': 1.0,
    'TopPajama': 1.0,
    'BottomPajama': 1.0,
    'Shoes': 0.32,
    'ShoesAlt': 1.0,
    'ShoesSneaker': 1.0,
    'ShoesRainboot': 1.0,
    'ShoesSlipper': 1.0,
    'BackJetpack': 1.0,
    'HandWand': 1.0,
    'HandPlush': 1.0,
    'HandLollipop': 1.0,
}
BONE_NAMES = (
    'hips', 'torso', 'head',
    'leftArm', 'rightArm', 'leftElbow', 'rightElbow', 'handR',
    'leftLeg', 'rightLeg',
)
SLOT_BONES = {
    'Face': ('head',),
    'Hair': ('head',),
    'HairAlt': ('head',),
    'Headwear': ('head',),
    'HeadwearStrawhat': ('head',),
    'Shoes': ('leftLeg', 'rightLeg'),
    'ShoesAlt': ('leftLeg', 'rightLeg'),
    'ShoesSneaker': ('leftLeg', 'rightLeg'),
    'ShoesRainboot': ('leftLeg', 'rightLeg'),
    'ShoesSlipper': ('leftLeg', 'rightLeg'),
    'Body': BONE_NAMES,
    'DressSakura': ('hips', 'torso', 'head', 'leftArm', 'rightArm', 'leftElbow', 'rightElbow'),
    'DressAlt': ('hips', 'torso', 'leftArm', 'rightArm', 'leftElbow', 'rightElbow'),
    'DressRaincoat': ('hips', 'torso', 'leftArm', 'rightArm', 'leftElbow', 'rightElbow'),
    'TopPajama': ('torso', 'leftArm', 'rightArm', 'leftElbow', 'rightElbow'),
    'BottomPajama': ('hips', 'leftLeg', 'rightLeg'),
    'BackJetpack': ('torso',),
    'HandWand': ('handR',),
    'HandPlush': ('handR',),
    'HandLollipop': ('handR',),
}
SHOE_SLOTS = {'Shoes', 'ShoesAlt', 'ShoesSneaker', 'ShoesRainboot', 'ShoesSlipper'}
RIGID_SLOTS = {
    'Face', 'Hair', 'HairAlt', 'Headwear', 'HeadwearStrawhat',
    'Shoes', 'ShoesAlt', 'ShoesSneaker', 'ShoesRainboot', 'ShoesSlipper',
    'BackJetpack', 'HandWand', 'HandPlush', 'HandLollipop',
}
SLEEVED_SLOTS = {'DressSakura', 'DressAlt', 'DressRaincoat', 'TopPajama'}
BONE_SIGMA = {
    'hips': 0.085,
    'torso': 0.090,
    'head': 0.095,
    'leftArm': 0.058,
    'rightArm': 0.058,
    'leftElbow': 0.055,
    'rightElbow': 0.055,
    'handR': 0.048,
    'leftLeg': 0.070,
    'rightLeg': 0.070,
}


def fail(message):
    raise RuntimeError(message)


if not bpy.app.background or Path(bpy.data.filepath).resolve() != source.resolve():
    fail(f'请在后台打开 {source.relative_to(root)} 后运行导出脚本')
if target.resolve() in forbidden:
    fail('换装导出不能覆盖旧版或 P1.13 GLB')


def select(objects):
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:
        obj.hide_set(False)
        obj.hide_viewport = False
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]


def apply_modifiers(obj):
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    for modifier in list(obj.modifiers):
        try:
            bpy.ops.object.modifier_apply(modifier=modifier.name)
        except RuntimeError:
            obj.modifiers.remove(modifier)


def point_colors(mesh, name):
    attr = mesh.color_attributes.get(name)
    if attr is None:
        return None
    if attr.domain == 'POINT':
        buf = np.empty(len(mesh.vertices) * 4, dtype=np.float32)
        attr.data.foreach_get('color', buf)
        return buf.reshape(-1, 4)
    if attr.domain != 'CORNER':
        fail(f'{mesh.name} 的 {name} 使用了无法导出的颜色域 {attr.domain}')
    corner = np.empty(len(mesh.loops) * 4, dtype=np.float32)
    attr.data.foreach_get('color', corner)
    corner = corner.reshape(-1, 4)
    points = np.zeros((len(mesh.vertices), 4), dtype=np.float32)
    counts = np.zeros(len(mesh.vertices), dtype=np.float32)
    for loop in mesh.loops:
        points[loop.vertex_index] += corner[loop.index]
        counts[loop.vertex_index] += 1
    counts = np.maximum(counts, 1)[:, None]
    return points / counts


def compose_export_color(obj):
    mesh = obj.data
    colors = np.ones((len(mesh.vertices), 4), dtype=np.float32)
    tint = point_colors(mesh, 'SakuraTint')
    shade = point_colors(mesh, 'BodyShade')
    if tint is not None:
        colors[:, :3] *= tint[:, :3]
        colors[:, 3] = tint[:, 3]
    if shade is not None:
        colors[:, :3] *= shade[:, :3]
    existing = mesh.color_attributes.get('ExportColor')
    if existing is not None:
        mesh.color_attributes.remove(existing)
    layer = mesh.color_attributes.new(name='ExportColor', type='FLOAT_COLOR', domain='POINT')
    layer.data.foreach_set('color', colors.astype(np.float32).ravel())
    mesh.color_attributes.active_color = layer
    mesh.color_attributes.render_color_index = mesh.color_attributes.find('ExportColor')


def prepare_painted_materials():
    whitened = []
    for mat in bpy.data.materials:
        tree = mat.node_tree
        if tree is None:
            continue
        principled = tree.nodes.get('Principled BSDF')
        if principled is None:
            continue
        base = principled.inputs['Base Color']
        if not base.links:
            continue
        source_node = base.links[0].from_node
        if getattr(source_node, 'attribute_name', None) != 'SakuraTint':
            continue
        for link in list(base.links):
            tree.links.remove(link)
        base.default_value = (1, 1, 1, 1)
        whitened.append(mat.name)
    return whitened


def shade_body(obj):
    colors = obj.data.color_attributes.new(name='BodyShade', type='BYTE_COLOR', domain='POINT')
    for vertex, color in zip(obj.data.vertices, colors.data):
        height = (obj.matrix_world @ vertex.co).z
        edge = 1 - abs(vertex.normal.y)
        shade = 0.18 * edge ** 2
        if height < 2.05:
            shade += 0.16 * max(0, min(1, (2.05 - height) / 1.7))
        color.color = (1 - 0.42 * shade, 1 - 0.70 * shade, 1 - shade, 1)


def convert_collection(col):
    objects = [obj for obj in col.objects if obj.type in {'MESH', 'CURVE'}]
    if not objects:
        fail(f'集合 {col.name} 没有可导出网格')
    for obj in objects:
        if obj.type == 'CURVE':
            obj.data.bevel_resolution = 0
        world = obj.matrix_world.copy()
        obj.parent = None
        obj.matrix_world = world
    select(objects)
    bpy.ops.object.convert(target='MESH')
    meshes = []
    for obj in list(col.objects):
        if obj.type != 'MESH':
            continue
        apply_modifiers(obj)
        meshes.append(obj)
    return meshes


def is_sakura_sleeve(name):
    return (
        name.startswith('灯笼袖')
        or name.startswith('袖口')
        or name.startswith('雨衣袖')
        or name.startswith('睡衣袖')
        or name.startswith('试穿袖')
    )


def write_vertex_weights(obj, weights_for_point):
    obj.vertex_groups.clear()
    groups = {name: obj.vertex_groups.new(name=name) for name in BONE_NAMES}
    for vertex in obj.data.vertices:
        point = obj.matrix_world @ vertex.co
        weights = weights_for_point(point, obj.name)
        chosen = sorted(weights.items(), key=lambda item: item[1], reverse=True)[:4]
        total = sum(weight for _, weight in chosen) or 1.0
        kept = [(name, weight) for name, weight in chosen if weight / total >= 0.02]
        if not kept:
            kept = [chosen[0]]
        kept_total = sum(weight for _, weight in kept) or 1.0
        for name, weight in kept:
            groups[name].add([vertex.index], weight / kept_total, 'REPLACE')


def sakura_dress_weights(bones):
    def weights_for_point(point, name):
        height = smoothstep(2.45, 2.90, point.z)
        weights = {'hips': 1.0 - height, 'torso': height}
        if name.startswith('雨衣帽'):
            return {'head': 1.0}
        if name.startswith('试穿腋') or name.startswith('试穿肩'):
            return weights
        if not is_sakura_sleeve(name):
            return weights
        side = 'left' if point.x < 0 else 'right'
        upper = f'{side}Arm'
        elbow = f'{side}Elbow'
        if name.startswith('袖口') or name.startswith('雨衣袖口') or name.startswith('睡衣袖口') or name.startswith('试穿袖口'):
            forearm = 1.0 - smoothstep(2.86, 2.96, point.z)
            return {upper: 1.0 - forearm, elbow: forearm}
        arms = arm_names(point)
        raw = []
        for bone_name in arms:
            distance = dist_segment(point, *bones[bone_name])
            sigma = BONE_SIGMA[bone_name] * 2.5
            raw.append((bone_name, math.exp(-(distance * distance) / (2 * sigma * sigma))))
        total = sum(weight for _, weight in raw) or 1.0
        sleeve = {bone_name: weight / total for bone_name, weight in raw}
        lower = 1.0 - smoothstep(2.96, 3.10, point.z)
        if lower > 0.0:
            sleeve = {bone_name: weight * (1.0 - lower * 0.65) for bone_name, weight in sleeve.items()}
            sleeve[elbow] = sleeve.get(elbow, 0.0) + lower * 0.65
        if name.startswith('试穿袖') and not name.startswith('试穿袖口'):
            inner = 1.0 - smoothstep(0.24, 0.38, abs(point.x))
            top = smoothstep(3.18, 3.38, point.z)
            hold = inner * top * 0.22
        else:
            inner = 1.0 - smoothstep(0.70, 0.98, abs(point.x))
            top = smoothstep(3.16, 3.30, point.z)
            hold = inner * top
        mixed = {bone_name: weight * (1.0 - hold) for bone_name, weight in sleeve.items()}
        mixed['torso'] = mixed.get('torso', 0.0) + hold
        return mixed
    return weights_for_point


def join_slot(name, ratio):
    col = bpy.data.collections.get(name)
    if col is None:
        fail(f'缺少换装集合 {name}')
    meshes = convert_collection(col)
    meshes = [obj for obj in meshes if not obj.hide_render and not obj.hide_viewport]
    if not meshes:
        fail(f'集合 {name} 没有可导出网格')
    if name == 'Body':
        for obj in meshes:
            if obj.data.color_attributes.get('BodyShade') is None:
                shade_body(obj)
    if name != 'Face':
        for obj in meshes:
            compose_export_color(obj)
    if name in SLEEVED_SLOTS:
        rig = bpy.data.objects.get('SakuraRig')
        if rig is None:
            fail('缺少预留骨架 SakuraRig')
        bones = {bone.name: (bone.head_local.copy(), bone.tail_local.copy()) for bone in rig.data.bones}
        weight_fn = sakura_dress_weights(bones)
        for obj in meshes:
            write_vertex_weights(obj, weight_fn)
    select(meshes)
    if len(meshes) > 1:
        bpy.ops.object.join()
    part = bpy.context.active_object
    part.name = name
    if ratio < 1:
        modifier = part.modifiers.new('换装减面', 'DECIMATE')
        modifier.ratio = ratio
        bpy.ops.object.modifier_apply(modifier=modifier.name)
    if part.data.color_attributes.get('ExportColor'):
        part.data.color_attributes.active_color = part.data.color_attributes['ExportColor']
        part.data.color_attributes.render_color_index = part.data.color_attributes.find('ExportColor')
    part.data.transform(Matrix.Scale(0.4, 4) @ part.matrix_world)
    if name in SHOE_SLOTS or name == 'Body':
        for vertex in part.data.vertices:
            vertex.co.z = max(0, vertex.co.z)
    part.matrix_world = Matrix.Identity(4)
    return part


def scale_rig():
    rig = bpy.data.objects.get('SakuraRig')
    if rig is None:
        fail('缺少预留骨架 SakuraRig')
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    for bone in rig.data.edit_bones:
        bone.head *= 0.4
        bone.tail *= 0.4
    bpy.ops.object.mode_set(mode='OBJECT')
    for name in ('HairMount', 'HeadwearMount', 'DressMount', 'ShoesMount', 'HandMount'):
        empty = bpy.data.objects.get(name)
        if empty is None:
            fail(f'缺少挂点 {name}')
        empty.location *= 0.4
        empty.empty_display_size *= 0.4


def dist_segment(point, head, tail):
    span = tail - head
    denom = span.length_squared
    if denom < 1e-12:
        return (point - head).length
    t = max(0.0, min(1.0, (point - head).dot(span) / denom))
    return (point - (head + span * t)).length


def nearest_distance(point, bones, names):
    return min(dist_segment(point, *bones[name]) for name in names)


def arm_names(point):
    if point.x < 0:
        return ('leftArm', 'leftElbow')
    return ('rightArm', 'rightElbow', 'handR')


def body_candidates(point, bones):
    x, z = point.x, point.z
    if z >= 1.38 and abs(x) < 0.16:
        return ('head', 'torso')
    if 0.92 <= z <= 1.34 and 0.05 <= abs(x) <= 0.26:
        extra = ('torso', 'head') if z >= 1.22 else ('torso',)
        return arm_names(point) + extra
    if z >= 1.30 and abs(x) >= 0.09:
        return arm_names(point) + ('torso', 'head')
    if z >= 0.86 and abs(x) >= 0.18:
        return arm_names(point)
    if z >= 0.94 and abs(x) >= 0.09:
        return arm_names(point) + ('torso',)
    if z <= 0.80:
        return (('leftLeg', 'hips') if x < 0 else ('rightLeg', 'hips'))
    if z <= 0.98:
        leg = 'leftLeg' if x < 0 else 'rightLeg'
        return ('hips', 'torso', leg)
    return ('torso', 'hips', 'head')


def dress_candidates(point, bones):
    x, z = point.x, point.z
    if z >= 0.92 and abs(x) >= 0.20:
        return arm_names(point) + (('torso',) if abs(x) < 0.28 else ())
    if z >= 1.26:
        return ('torso', 'head')
    if z >= 1.04:
        return ('torso', 'hips')
    return ('hips',)


def slot_candidates(slot, point, bones):
    if slot == 'Body':
        return body_candidates(point, bones)
    if slot == 'DressSakura':
        return dress_candidates(point, bones)
    if slot == 'DressAlt':
        return ('torso', 'hips') if point.z >= 1.02 else ('hips', 'torso')
    if slot == 'DressRaincoat':
        return dress_candidates(point, bones)
    if slot == 'TopPajama':
        if point.z >= 0.92 and abs(point.x) >= 0.18:
            return arm_names(point) + ('torso',)
        return ('torso',)
    if slot == 'BottomPajama':
        if point.z >= 0.96:
            return ('hips', 'torso')
        return (('leftLeg', 'hips') if point.x < 0 else ('rightLeg', 'hips'))
    if slot in SHOE_SLOTS:
        return ('leftLeg',) if point.x < 0 else ('rightLeg',)
    return SLOT_BONES[slot]


def smoothstep(edge0, edge1, value):
    if edge1 == edge0:
        return 0.0 if value < edge0 else 1.0
    t = max(0.0, min(1.0, (value - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def body_weight_map(body, index):
    weights = {}
    for group in body.data.vertices[index].groups:
        weights[body.vertex_groups[group.group].name] = group.weight
    return weights


def assign_dress_weights(part, rig, slot, body=None):
    bones = {bone.name: (bone.head_local.copy(), bone.tail_local.copy()) for bone in rig.data.bones}
    part.vertex_groups.clear()
    groups = {name: part.vertex_groups.new(name=name) for name in BONE_NAMES}
    sleeved = slot in SLEEVED_SLOTS
    for vertex in part.data.vertices:
        point = vertex.co
        height = smoothstep(0.98, 1.16, point.z)
        weights = {'hips': 1.0 - height, 'torso': height}
        sleeve = 0.0
        if sleeved:
            arm_distance = nearest_distance(point, bones, arm_names(point))
            near_arm = 1.0 - smoothstep(0.10, 0.22, arm_distance)
            sleeve = near_arm * smoothstep(0.15, 0.20, abs(point.x)) * smoothstep(1.10, 1.16, point.z)
        if sleeve > 0.0:
            mixed = {name: weight * (1.0 - sleeve) for name, weight in weights.items()}
            arms = arm_names(point)
            raw = []
            for name in arms:
                distance = dist_segment(point, *bones[name])
                sigma = BONE_SIGMA[name]
                raw.append((name, math.exp(-(distance * distance) / (2 * sigma * sigma))))
            total = sum(weight for _, weight in raw) or 1.0
            for name, weight in raw:
                mixed[name] = mixed.get(name, 0.0) + sleeve * weight / total
            weights = mixed
        chosen = sorted(weights.items(), key=lambda item: item[1], reverse=True)[:4]
        total = sum(weight for _, weight in chosen) or 1.0
        kept = [(name, weight) for name, weight in chosen if weight / total >= 0.02]
        if not kept:
            kept = [chosen[0]]
        kept_total = sum(weight for _, weight in kept) or 1.0
        for name, weight in kept:
            groups[name].add([vertex.index], weight / kept_total, 'REPLACE')


def assign_weights(part, rig, slot, body=None):
    if slot in {'DressSakura', 'DressRaincoat', 'TopPajama', 'DressAlt'}:
        assign_dress_weights(part, rig, slot, body)
        return
    bones = {bone.name: (bone.head_local.copy(), bone.tail_local.copy()) for bone in rig.data.bones}
    missing = [name for name in BONE_NAMES if name not in bones]
    if missing:
        fail(f'骨架缺少骨骼 {missing}')
    part.vertex_groups.clear()
    groups = {name: part.vertex_groups.new(name=name) for name in BONE_NAMES}
    rigid = slot in RIGID_SLOTS
    for vertex in part.data.vertices:
        point = vertex.co
        names = slot_candidates(slot, point, bones)
        if rigid or len(names) == 1:
            groups[names[0]].add([vertex.index], 1.0, 'REPLACE')
            continue
        raw = []
        for name in names:
            distance = dist_segment(point, *bones[name])
            sigma = BONE_SIGMA[name]
            raw.append((name, math.exp(-(distance * distance) / (2 * sigma * sigma))))
        raw.sort(key=lambda item: item[1], reverse=True)
        chosen = raw[:4]
        total = sum(weight for _, weight in chosen)
        if total <= 1e-8:
            nearest = min(names, key=lambda name: dist_segment(point, *bones[name]))
            groups[nearest].add([vertex.index], 1.0, 'REPLACE')
            continue
        for name, weight in chosen:
            normalized = weight / total
            if normalized >= 0.02:
                groups[name].add([vertex.index], normalized, 'REPLACE')
        assigned = sum(group.weight for group in vertex.groups)
        if assigned <= 1e-8:
            nearest = min(names, key=lambda name: dist_segment(point, *bones[name]))
            groups[nearest].add([vertex.index], 1.0, 'REPLACE')
        elif abs(assigned - 1.0) > 1e-4:
            for group in vertex.groups:
                group.weight /= assigned


def audit_weights(part):
    unweighted = 0
    max_influences = 0
    for vertex in part.data.vertices:
        weights = [group.weight for group in vertex.groups if group.weight > 1e-4]
        if not weights or abs(sum(weights) - 1.0) > 0.02:
            unweighted += 1
        max_influences = max(max_influences, len(weights))
    if unweighted:
        fail(f'{part.name} 有 {unweighted} 个顶点权重不合格')
    if max_influences > 4:
        fail(f'{part.name} 单顶点影响数超过 4')
    return {'vertices': len(part.data.vertices), 'maxInfluences': max_influences}


def attach_skin(part, rig):
    part.parent = rig
    part.matrix_parent_inverse = rig.matrix_world.inverted()
    modifier = part.modifiers.new('SakuraSkin', 'ARMATURE')
    modifier.object = rig
    modifier.use_vertex_groups = True


def bind_part(part, rig, slot, body=None):
    if slot in SLEEVED_SLOTS and part.vertex_groups:
        stats = audit_weights(part)
        attach_skin(part, rig)
        return stats
    assign_weights(part, rig, slot, body)
    stats = audit_weights(part)
    attach_skin(part, rig)
    return stats


def transfer_weights(source, target):
    from mathutils.kdtree import KDTree
    target.vertex_groups.clear()
    groups = {group.name: target.vertex_groups.new(name=group.name) for group in source.vertex_groups}
    tree = KDTree(len(source.data.vertices))
    for index, vertex in enumerate(source.data.vertices):
        tree.insert(vertex.co, index)
    tree.balance()
    for vertex in target.data.vertices:
        _coord, source_index, _distance = tree.find(vertex.co)
        for group in source.data.vertices[source_index].groups:
            name = source.vertex_groups[group.group].name
            groups[name].add([vertex.index], group.weight, 'REPLACE')
    return audit_weights(target)


def evaluated_points(obj):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    points = [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices]
    evaluated.to_mesh_clear()
    return points


def reset_pose(rig):
    for bone in rig.pose.bones:
        bone.rotation_mode = 'XYZ'
        bone.rotation_euler = (0.0, 0.0, 0.0)
        bone.location = (0.0, 0.0, 0.0)
        bone.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()


def max_edge_stretch(mesh, rest, posed):
    worst = 1.0
    for edge in mesh.edges:
        start, end = edge.vertices
        rest_length = (rest[start] - rest[end]).length
        if rest_length < 0.004:
            continue
        posed_length = (posed[start] - posed[end]).length
        worst = max(worst, posed_length / rest_length)
    return worst


def check_skin_follow(rig, parts):
    by_name = {part.name: part for part in parts}
    reset_pose(rig)
    rest = {name: evaluated_points(by_name[name]) for name in ('Body', 'DressSakura', 'Hair', 'Shoes')}
    rig.pose.bones['rightArm'].rotation_euler[0] = 1.15
    rig.pose.bones['head'].rotation_euler[2] = 0.35
    rig.pose.bones['hips'].location[1] = 0.12
    bpy.context.view_layer.update()
    posed = {name: evaluated_points(by_name[name]) for name in rest}

    def moved(name, predicate):
        deltas = [
            (posed[name][index] - rest[name][index]).length
            for index, point in enumerate(rest[name])
            if predicate(point)
        ]
        if not deltas:
            fail(f'{name} 蒙皮抽查没有取到顶点')
        return max(deltas)

    sleeve = moved('DressSakura', lambda point: point.x > 0.16 and point.z > 1.16)
    arm = moved('Body', lambda point: point.x > 0.22 and 0.90 < point.z < 1.28)
    hair = moved('Hair', lambda point: point.z > 1.45)
    shoe = moved('Shoes', lambda point: point.z < 0.20)
    reset_pose(rig)
    if sleeve < 0.04:
        fail(f'挥臂时袖口几乎没动，位移 {sleeve:.4f}')
    if arm < 0.04:
        fail(f'挥臂时手臂几乎没动，位移 {arm:.4f}')
    if hair < 0.02:
        fail(f'转头时头发几乎没动，位移 {hair:.4f}')
    if shoe < 0.08:
        fail(f'抬髋时鞋子几乎没动，位移 {shoe:.4f}')
    body_stretch = max_edge_stretch(by_name['Body'].data, rest['Body'], posed['Body'])
    dress_stretch = max_edge_stretch(by_name['DressSakura'].data, rest['DressSakura'], posed['DressSakura'])
    if body_stretch > 4.0:
        fail(f'挥臂时身体被拉长 {body_stretch:.2f} 倍')
    if dress_stretch > 10.0:
        fail(f'挥臂时裙子被拉长 {dress_stretch:.2f} 倍')
    return {
        'sleeveMove': round(sleeve, 4),
        'armMove': round(arm, 4),
        'hairMove': round(hair, 4),
        'shoeMove': round(shoe, 4),
        'bodyStretch': round(body_stretch, 3),
        'dressStretch': round(dress_stretch, 3),
    }


def glb_report(path):
    data = path.read_bytes()
    json_len = struct.unpack_from('<I', data, 12)[0]
    gltf = json.loads(data[20:20 + json_len])
    triangles = 0
    ymin = None
    nodes = [node.get('name') for node in gltf.get('nodes', [])]
    meshes = []
    for mesh in gltf.get('meshes', []):
        meshes.append(mesh.get('name'))
        for prim in mesh.get('primitives', []):
            attrs = prim.get('attributes', {})
            accessor = gltf['accessors'][prim['indices'] if 'indices' in prim else attrs['POSITION']]
            triangles += accessor['count'] // 3
            position = gltf['accessors'][attrs['POSITION']]
            ymin = position['min'][1] if ymin is None else min(ymin, position['min'][1])
    return {
        'source': str(source.relative_to(root)),
        'target': str(path.relative_to(root)),
        'bytes': path.stat().st_size,
        'meshes': meshes,
        'nodes': nodes,
        'triangles': triangles,
        'materials': len(gltf.get('materials', [])),
        'ymin': ymin,
        'skins': len(gltf.get('skins', [])),
    }


parts = [join_slot(name, ratio) for name, ratio in SLOTS.items()]
scale_rig()
rig = bpy.data.objects['SakuraRig']
for part in parts:
    part.parent = None
    part.matrix_world = Matrix.Identity(4)

skin_stats = {}
by_name = {part.name: part for part in parts}
by_name = {part.name: part for part in parts}
skin_stats['Body'] = bind_part(by_name['Body'], rig, 'Body')
for part in parts:
    if part.name == 'Body':
        continue
    skin_stats[part.name] = bind_part(part, rig, part.name, by_name['Body'])
follow = check_skin_follow(rig, parts)

whitened = prepare_painted_materials()
export_objects = parts + [
    rig,
    bpy.data.objects['HairMount'],
    bpy.data.objects['HeadwearMount'],
    bpy.data.objects['DressMount'],
    bpy.data.objects['ShoesMount'],
    bpy.data.objects['HandMount'],
]
select(export_objects)
target.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.gltf(
    filepath=str(target),
    export_format='GLB',
    use_selection=True,
    export_yup=True,
    export_animations=False,
    export_cameras=False,
    export_lights=False,
    export_skins=True,
    export_influence_nb=4,
    export_meshopt_compression_enable=True,
    export_vertex_color='ACTIVE',
)
report = glb_report(target)
report['whitenedMaterials'] = whitened
report['skinStats'] = skin_stats
report['followCheck'] = follow
if report['skins'] < 1:
    fail('换装 GLB 没有导出皮肤')
report_path = target.with_name('export-report.json')
report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(f'{target}: {target.stat().st_size:,} bytes')
print(json.dumps({
    'bytes': report['bytes'],
    'meshes': report['meshes'],
    'triangles': report['triangles'],
    'materials': report['materials'],
    'ymin': report['ymin'],
    'skins': report['skins'],
    'followCheck': follow,
    'nodes': report['nodes'],
}, ensure_ascii=False))
