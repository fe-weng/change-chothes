from pathlib import Path
import json
import struct
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


root = Path(__file__).resolve().parents[2]
legacy_source = root / 'assets/blender/sakura-c.blend'
legacy_target = root / 'assets/preview/sakura-c.glb'


def script_args():
    if '--' not in sys.argv:
        return []
    return sys.argv[sys.argv.index('--') + 1:]


def parse_export_target():
    args = script_args()
    version = None
    index = 0
    while index < len(args):
        token = args[index]
        if token == '--version':
            if index + 1 >= len(args):
                raise RuntimeError('请在 --version 后提供版本名，例如 p1.13')
            version = args[index + 1]
            index += 2
            continue
        raise RuntimeError(f'无法识别的导出参数：{token}')
    if version is None:
        return None, legacy_source, legacy_target
    if version != 'p1.13':
        raise RuntimeError('目前只支持独立导出已提交的 p1.13，避免覆盖旧版 GLB')
    source = root / 'assets/blender' / version / 'sakura-c.blend'
    target = root / 'assets/preview' / version / 'sakura-c.glb'
    if target.resolve() == legacy_target.resolve():
        raise RuntimeError('分版导出不能写入旧版 GLB 路径')
    return version, source, target


version, source, target = parse_export_target()
if not bpy.app.background or Path(bpy.data.filepath).resolve() != source.resolve():
    expected = source.relative_to(root)
    raise RuntimeError(f'请在后台打开 {expected} 后运行导出脚本')
if not source.is_file():
    raise RuntimeError(f'找不到源工程：{source}')

groups = {
    '01': ('Face', 1),
    '02': ('Hair', .20),
    '03': ('CrownAndBows', .28),
    '04': ('Body', .48),
    '05': ('Bodice', .26),
    '06': ('Skirt', .18),
    '07': ('ShoesAndSocks', .32),
}


def select(objects):
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]


def bake_fabric_shadows():
    layers = ('缎带 · 蝶翼', '缎带 · 垂尾', '蝴蝶结心', '樱瓣裙片', '绣花衬裙')
    casters = layers + ('卷发', '灯笼袖', '花瓣翻领', '星芒', '八重樱 · 花瓣')
    points, faces = [], []
    for obj in bpy.context.scene.objects:
        if not obj.name.startswith(casters):
            continue
        start = len(points)
        points.extend(obj.matrix_world @ vertex.co for vertex in obj.data.vertices)
        faces.extend(tuple(start+index for index in face.vertices) for face in obj.data.polygons)
    surface = BVHTree.FromPolygons(points, faces)
    directions = []
    for index in range(64):
        height = (index+.5)/64
        spread = (1-height**2)**.5
        angle = index*2.399963
        directions.append(Vector((spread*np.cos(angle), spread*np.sin(angle), height)))
    for obj in bpy.context.scene.objects:
        if not obj.name.startswith(layers+('褶腰封', '公主线胸衣')):
            continue
        lace = obj.name.startswith('绣花衬裙')
        ribbon = obj.name.startswith(('缎带', '蝴蝶结心'))
        strength = 3.2 if lace else .42 if ribbon else 1.45
        if lace:
            hem = min(vertex.co.z for vertex in obj.data.vertices)
        colors = obj.data.color_attributes.new(name='FabricAO', type='BYTE_COLOR', domain='POINT')
        for vertex, color in zip(obj.data.vertices, colors.data):
            point = obj.matrix_world @ vertex.co
            outward = Vector((point.x, point.y, 0)).normalized()
            if ribbon:
                outward = Vector((0, 1 if obj.location.y > 0 else -1, 0))
            origin = point + outward*.009 + Vector((0,0,.006))
            blocked = 0
            for direction in directions:
                if direction.dot(outward) < (-.45 if lace else -.18):
                    continue
                distance = surface.ray_cast(origin, direction, .52)[3]
                if distance is not None:
                    blocked += 1-distance/.52
            shade = min(.72, blocked*strength/30)
            if lace:
                overlap = min(1, max(0, (vertex.co.z-hem-.05)/.16))
                shade *= .1 + .9*overlap*overlap*(3-2*overlap)
            color.color = (1-.86*shade, 1-.96*shade, 1-shade, 1)


def shade_loop_lining(obj):
    mesh = obj.data
    colors = mesh.color_attributes['FabricAO'].data
    shell_size = len(mesh.vertices)//2
    first_shell = mesh.vertices[:shell_size]
    facing = sum(vertex.normal.dot(Vector((0, vertex.co.y, vertex.co.z))) for vertex in first_shell)
    lining = colors[:shell_size] if facing < 0 else colors[shell_size:]
    for color in lining:
        color.color = (.22, .055, .105, 1)


def shade_limbs(obj):
    colors = obj.data.color_attributes.new(name='FabricAO', type='BYTE_COLOR', domain='POINT')
    for vertex, color in zip(obj.data.vertices, colors.data):
        height = (obj.matrix_world @ vertex.co).z
        edge = 1-abs(vertex.normal.y)
        shade = .24*edge**2
        if obj.name.startswith('腿'):
            shade += .32*max(0, min(1, (height-1.04)/.29))
        elif obj.name.startswith('手臂'):
            shade += .26*max(0, min(1, (height-2.67)/.21))
        elif obj.name.startswith('堆堆袜'):
            shade += .27*max(0, min(1, (height-.43)/.1))
        color.color = (1-.60*shade, 1-.94*shade, 1-shade, 1)


def point_colors(mesh, name):
    attr = mesh.color_attributes.get(name)
    if attr is None:
        return None
    if attr.domain == 'POINT':
        buf = np.empty(len(mesh.vertices) * 4, dtype=np.float32)
        attr.data.foreach_get('color', buf)
        return buf.reshape(-1, 4)
    if attr.domain != 'CORNER':
        raise RuntimeError(f'{mesh.name} 的 {name} 使用了无法导出的颜色域 {attr.domain}')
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
    ao = point_colors(mesh, 'FabricAO')
    if tint is not None:
        colors[:, :3] *= tint[:, :3]
        colors[:, 3] = tint[:, 3]
    if ao is not None:
        colors[:, :3] *= ao[:, :3]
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


def glb_report(path):
    data = path.read_bytes()
    json_len = struct.unpack_from('<I', data, 12)[0]
    gltf = json.loads(data[20:20 + json_len])
    triangles = 0
    ymin = None
    color_meshes = []
    for mesh in gltf.get('meshes', []):
        has_color = False
        for prim in mesh.get('primitives', []):
            attrs = prim.get('attributes', {})
            accessor = gltf['accessors'][prim['indices'] if 'indices' in prim else attrs['POSITION']]
            triangles += accessor['count'] // 3
            if 'COLOR_0' in attrs:
                has_color = True
            position = gltf['accessors'][attrs['POSITION']]
            ymin = position['min'][1] if ymin is None else min(ymin, position['min'][1])
        if has_color:
            color_meshes.append(mesh.get('name'))
    materials = []
    for mat in gltf.get('materials', []):
        pbr = mat.get('pbrMetallicRoughness', {})
        materials.append({
            'name': mat.get('name'),
            'baseColorFactor': pbr.get('baseColorFactor', [1, 1, 1, 1]),
        })
    return {
        'source': str(source.relative_to(root)),
        'target': str(path.relative_to(root)),
        'version': version or 'legacy',
        'bytes': path.stat().st_size,
        'meshes': len(gltf.get('meshes', [])),
        'triangles': triangles,
        'materials': len(gltf.get('materials', [])),
        'ymin': ymin,
        'colorMeshes': color_meshes,
        'materialFactors': materials,
        'extensionsUsed': gltf.get('extensionsUsed', []),
    }


bake_fabric_shadows()
parts = []
for collection in bpy.data.collections:
    key = collection.name[:2]
    if key not in groups:
        continue
    name, ratio = groups[key]
    objects = list(collection.objects)
    for obj in objects:
        if obj.type == 'CURVE':
            obj.data.bevel_resolution = 0
    select(objects)
    bpy.ops.object.convert(target='MESH')
    objects = [bpy.data.objects[obj.name] for obj in objects]
    if key in ('03', '04', '05', '06', '07'):
        for obj in objects:
            if obj.name.startswith('缎带 · 蝶翼'):
                shade_loop_lining(obj)
            if obj.name.startswith(('腿', '手臂', '指尖', '拇指', '堆堆袜', '袜口荷叶边', '袖口')):
                shade_limbs(obj)
            if not obj.data.color_attributes.get('FabricAO'):
                colors = obj.data.color_attributes.new(name='FabricAO', type='BYTE_COLOR', domain='POINT')
                colors.data.foreach_set('color', np.ones(len(colors.data)*4, dtype=np.float32))
    if key != '01':
        for obj in objects:
            compose_export_color(obj)
    if len(objects) > 1:
        bpy.ops.object.join()
    part = bpy.context.active_object
    part.name = name
    if ratio < 1:
        modifier = part.modifiers.new('预览减面', 'DECIMATE')
        modifier.ratio = ratio
        bpy.ops.object.modifier_apply(modifier=modifier.name)
    if part.data.color_attributes.get('ExportColor'):
        part.data.color_attributes.active_color = part.data.color_attributes['ExportColor']
        part.data.color_attributes.render_color_index = part.data.color_attributes.find('ExportColor')
    part.data.transform(Matrix.Scale(.4, 4) @ part.matrix_world)
    if name == 'ShoesAndSocks':
        for vertex in part.data.vertices:
            vertex.co.z = max(0, vertex.co.z)
    part.matrix_world = Matrix.Identity(4)
    parts.append(part)

assert len(parts) == len(groups)
whitened = prepare_painted_materials()
select(parts)
target.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.gltf(
    filepath=str(target), export_format='GLB', use_selection=True,
    export_yup=True, export_animations=False, export_cameras=False,
    export_lights=False, export_meshopt_compression_enable=True, export_vertex_color='ACTIVE',
)
report = glb_report(target)
report['whitenedMaterials'] = whitened
report_path = target.with_name('export-report.json')
report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(f'{target}: {target.stat().st_size:,} bytes')
print(json.dumps({
    'source': report['source'],
    'bytes': report['bytes'],
    'meshes': report['meshes'],
    'triangles': report['triangles'],
    'materials': report['materials'],
    'ymin': report['ymin'],
    'colorMeshes': report['colorMeshes'],
    'whitenedMaterials': whitened,
}, ensure_ascii=False))
