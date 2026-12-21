from pathlib import Path

import bpy
from mathutils import Matrix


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
    if len(objects) > 1:
        bpy.ops.object.join()
    part = bpy.context.active_object
    part.name = name
    if ratio < 1:
        modifier = part.modifiers.new('预览减面', 'DECIMATE')
        modifier.ratio = ratio
        bpy.ops.object.modifier_apply(modifier=modifier.name)
    part.data.transform(Matrix.Scale(.4, 4) @ part.matrix_world)
    part.matrix_world = Matrix.Identity(4)
    parts.append(part)

assert len(parts) == len(groups)
select(parts)
target.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.gltf(
    filepath=str(target), export_format='GLB', use_selection=True,
    export_yup=True, export_animations=False, export_cameras=False,
    export_lights=False, export_meshopt_compression_enable=True,
)
print(f'{target}: {target.stat().st_size:,} bytes')
