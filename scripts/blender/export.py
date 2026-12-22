from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


root = Path(__file__).resolve().parents[2]
source = root / 'assets/blender/sakura-c.blend'
target = root / 'assets/preview/sakura-c.glb'
if not bpy.app.background or Path(bpy.data.filepath).resolve() != source:
    raise RuntimeError('请在后台打开 sakura-c.blend 后运行导出脚本')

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
    if key in ('03', '04', '05', '06', '07'):
        for obj in objects:
            if obj.name.startswith('缎带 · 蝶翼'):
                shade_loop_lining(obj)
            if obj.name.startswith(('腿', '手臂', '指尖', '拇指', '堆堆袜', '袜口荷叶边', '袖口')):
                shade_limbs(obj)
            if not obj.data.color_attributes.get('FabricAO'):
                colors = obj.data.color_attributes.new(name='FabricAO', type='BYTE_COLOR', domain='POINT')
                colors.data.foreach_set('color', np.ones(len(colors.data)*4, dtype=np.float32))
    if len(objects) > 1:
        bpy.ops.object.join()
    part = bpy.context.active_object
    part.name = name
    if ratio < 1:
        modifier = part.modifiers.new('预览减面', 'DECIMATE')
        modifier.ratio = ratio
        bpy.ops.object.modifier_apply(modifier=modifier.name)
    part.data.transform(Matrix.Scale(.4, 4) @ part.matrix_world)
    if name == 'ShoesAndSocks':
        for vertex in part.data.vertices:
            vertex.co.z = max(0, vertex.co.z)
    part.matrix_world = Matrix.Identity(4)
    parts.append(part)

assert len(parts) == len(groups)
select(parts)
target.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.gltf(
    filepath=str(target), export_format='GLB', use_selection=True,
    export_yup=True, export_animations=False, export_cameras=False,
    export_lights=False, export_meshopt_compression_enable=True, export_vertex_color='ACTIVE',
)
print(f'{target}: {target.stat().st_size:,} bytes')
