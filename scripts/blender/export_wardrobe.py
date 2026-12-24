"""Export the wardrobe working copy as a switchable GLB.

Does not overwrite P1.13 or legacy preview files. Skips clothing-to-skin
FabricAO so removing a bow or swapping a dress cannot leave baked shadows.
"""
from pathlib import Path
import json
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
    'DressSakura': 0.20,
    'DressAlt': 1.0,
    'Shoes': 0.32,
    'ShoesAlt': 1.0,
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
    if name in {'Shoes', 'ShoesAlt', 'Body'}:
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
for part in parts:
    part.parent = None
    part.matrix_world = Matrix.Identity(4)

whitened = prepare_painted_materials()
export_objects = parts + [
    bpy.data.objects['SakuraRig'],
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
    export_skins=False,
    export_meshopt_compression_enable=True,
    export_vertex_color='ACTIVE',
)
report = glb_report(target)
report['whitenedMaterials'] = whitened
report_path = target.with_name('export-report.json')
report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(f'{target}: {target.stat().st_size:,} bytes')
print(json.dumps({
    'bytes': report['bytes'],
    'meshes': report['meshes'],
    'triangles': report['triangles'],
    'materials': report['materials'],
    'ymin': report['ymin'],
    'nodes': report['nodes'],
}, ensure_ascii=False))
