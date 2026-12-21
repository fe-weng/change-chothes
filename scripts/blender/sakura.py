import sys
from math import cos, sin, pi, exp, sqrt, tau
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector


root = Path(__file__).resolve().parents[2]
preview = '--preview' in sys.argv
output = root / 'assets/blender'
if preview:
    output = root / '.wecode/runtime/cache/work/sakura'
output.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.world = bpy.data.worlds.new('柔光棚')
scene.world.use_nodes = True
world = scene.world.node_tree
world.nodes['Background'].inputs[0].default_value = (.72, .65, .72, 1)
light_path = world.nodes.new('ShaderNodeLightPath')
mix = world.nodes.new('ShaderNodeMixShader')
paper = world.nodes.new('ShaderNodeBackground')
paper.inputs[0].default_value = (1.25, 1.52, 1.39, 1)
world.links.new(light_path.outputs[0], mix.inputs[0])
world.links.new(world.nodes['Background'].outputs[0], mix.inputs[1])
world.links.new(paper.outputs[0], mix.inputs[2])
world.links.new(mix.outputs[0], world.nodes['World Output'].inputs[0])
scene.render.engine = 'CYCLES'
scene.cycles.samples = 4 if preview else 24
scene.cycles.max_bounces = 3
scene.cycles.use_denoising = True
scene.view_settings.exposure = -.48
scene.view_settings.view_transform = 'Khronos PBR Neutral'
scene.render.image_settings.file_format = 'PNG'
scene.render.resolution_percentage = 40 if preview else 100
scene.render.resolution_x = 1200
scene.render.resolution_y = 1800


def section(name):
    global collection
    collection = bpy.data.collections.new(name)
    scene.collection.children.link(collection)


def place(name, data):
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
    return obj


def space(point):
    horizontal, depth, down = point
    return Vector((horizontal, -depth, 996-down)) * .005


def material(name, code, rough=.48, metal=0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    color = tuple((value / 255)**2.2 for value in bytes.fromhex(code)) + (1,)
    mat.diffuse_color = color
    shader = mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = color
    shader.inputs['Roughness'].default_value = rough
    shader.inputs['Metallic'].default_value = metal
    return mat


skin = material('蜜桃瓷肌', 'ffceb3')
hair = material('巧克力栗', '62352f', .49)
light = material('焦糖发束', '794234', .46)
fine = material('铜棕发丝', '995d4a', .52)
pink = material('樱粉绸缎', 'dc7188', .32)
rose = material('玫瑰缎带', 'c94067', .31)
lining = material('花瓣里衬', 'f49ca6')
cream = material('香草蕾丝', 'fff0d9')
gold = material('香槟金', 'ffb548', .27, .58)
thread = material('淡金绣线', 'ffcf83', .38, .25)
shoe = material('覆盆子漆皮', 'ba365c', .22)
sole = material('红茶鞋底', '6d2937')


def mesh(name, mat, points, faces, smooth=True):
    data = bpy.data.meshes.new(name)
    data.from_pydata([space(point) for point in points], [], faces)
    data.materials.append(mat)
    if smooth:
        data.polygons.foreach_set('use_smooth', [True]*len(faces))
    return place(name, data)


def sheet(name, mat, rows, cols, sample, loop=True, thickness=0):
    stride = cols if loop else cols+1
    points = [sample(row/rows, col/cols) for row in range(rows+1) for col in range(stride)]
    faces = []
    for row in range(rows):
        for col in range(cols):
            start = row*stride + col
            end = row*stride + (col+1)%stride
            faces.append((start, start+stride, end+stride, end))
    obj = mesh(name, mat, points, faces)
    if thickness:
        obj.modifiers.new('布厚', 'SOLIDIFY').thickness = thickness*.005
    return obj


def spline(keys, time):
    step = time*(len(keys)-1)
    index = min(int(step), len(keys)-2)
    blend = step-index
    before, start, end, after = [keys[max(0, min(len(keys)-1, index+offset))] for offset in (-1, 0, 1, 2)]
    return start + .5*blend*(end-before + blend*(2*before-5*start+4*end-after + blend*(3*(start-end)+after-before)))


def lathe(name, mat, profile, folds=0, cols=64):
    keys = np.array(profile, float)
    def sample(time, around):
        down, width, depth, center, front, *ripples = spline(keys, time)
        angle = tau*around
        wave = ripples[0]*cos(folds*angle+.4*sin(time*pi)) if ripples else 0
        return center+(width+wave)*sin(angle), front+(depth+wave)*cos(angle), down
    return sheet(name, mat, len(keys)*4, cols, sample)


def stroke(name, mat, points, radius, cyclic=False):
    data = bpy.data.curves.new(name, 'CURVE')
    data.dimensions = '3D'
    data.materials.append(mat)
    data.bevel_depth = .005*radius
    data.bevel_resolution = 2
    path = data.splines.new('POLY')
    path.points.add(len(points)-1)
    for vertex, point in zip(path.points, points):
        vertex.co = (*space(point[:3]), 1)
        if len(point)>3:
            vertex.radius = point[3]
    path.use_cyclic_u = cyclic
    return place(name, data)


def lock(name, mat, control, ratio=.56, grooves=False, axis=(0,1,0)):
    keys = np.array(control, float)
    steps = len(keys)*7
    frames = []
    for time in np.linspace(0, 1, steps+1):
        center = spline(keys, time)
        tangent = Vector((spline(keys, min(1,time+.001))-spline(keys, max(0,time-.001)))[:3]).normalized()
        across = tangent.cross(Vector(axis)).normalized()
        normal = across.cross(tangent)
        frames.append((Vector(center[:3]), across*center[3], normal*center[3]*ratio))
    def surface(time, around):
        center, across, normal = frames[round(time*steps)]
        angle = around*tau
        volume = 1+.017*cos(9*angle+time*4)+.009*sin(14*angle-time*5) if grooves else 1
        return center + (across*sin(angle)+normal*cos(angle))*volume
    sheet(name, mat, steps, 64 if grooves else 16, surface)
    if grooves:
        for offset in (-.14, .07, .095):
            stroke('发丝', fine, [(*surface(time, offset+.04*sin(time*5)), sin(pi*time)**.65) for time in np.linspace(0,1,steps+1)], .51)


def gem(name, mat, center, size):
    def sample(time, around):
        return Vector(center) + Vector((size[0]*sin(pi*time)*sin(tau*around), size[1]*sin(pi*time)*cos(tau*around), -size[2]*cos(pi*time)))
    return sheet(name, mat, 10, 20, sample)


section('01 · 脸型与五官')
face = material('手绘 · 莓果眼与腮红', 'ffceb3', .64)
head = lathe('脸颊 · 眉骨 · 下颌', face, [(76,.1,.1,0,-5),(85,50,60,0,-5),(120,88,94,0,-2),(169,98,100,0,0),(201,96,97,0,-1),(226,92,94,0,1),(243,86,89,0,6),(257,78,82,0,12),(273,63,69,0,21),(287,44,48,0,33),(296,23,26,0,47),(299,.2,.2,0,60)],cols=160)
for vertex in head.data.vertices:
    horizontal, depth, down = vertex.co/.005
    down = 996-down
    if depth < -45:
        vertex.co.y -= .005*(8*exp(-(horizontal/8)**2-((down-243)/6)**2)+4*exp(-(horizontal/9)**2-((down-235)/15)**2)-3*exp(-((abs(horizontal)-41)/24)**2-((down-220)/15)**2)+4*exp(-(horizontal/21)**2-((down-268)/10)**2))
uv = head.data.uv_layers.new()
for loop in head.data.loops:
    horizontal, depth, height = head.data.vertices[loop.vertex_index].co/.005
    uv.data[loop.index].uv = ((horizontal+112)/224, (306-996+height)/240)


def paint():
    size = 1536
    down, horizontal = np.mgrid[0:size,0:size].astype('f')
    down = 306-down*240/size
    horizontal = horizontal*224/size-112
    side = np.sign(horizontal)
    distance = abs(horizontal)
    pixels = np.ones((size,size,4), 'f')
    def ink(code, alpha):
        opacity = np.clip(alpha,0,1)
        for channel, value in enumerate(bytes.fromhex(code)):
            pixels[:,:,channel] += (value/255-pixels[:,:,channel])*opacity
    def dot(center, level, width, height, color, strength=1, softness=.08):
        field = ((distance-center)/width)**2+((down-level)/height)**2
        ink(color, np.clip((1-field)/softness,0,1)*strength)
    ink('ffdac2', 1)
    ink('ff7d78', .71*np.exp(-((distance-59)/20)**2-((down-247)/12)**2))
    dot(0,245,8,5,'ef8976',.58,1)
    dot(0,243,1.25,1,'fffceb')
    for center in (53,58,63):
        dot(center,246, .8,2,'fff1d8',.73)
    local = (distance-44)/22
    level = down-222+local*3
    arch = np.sqrt(np.maximum(0,1-local**2))
    upper = -22*arch
    lower = 19*arch
    ink('c76a61', .43*np.exp(-((level+18)/13)**2-local**4))
    ink('fff6ee', (level>upper)&(level<lower))
    ink('af7787', ((level>upper)&(level<lower))*np.clip((-level-6)/27,0,1))
    iris = np.sqrt(((distance-41)/17.8)**2+((level-1)/21)**2)
    inside = (level>upper)&(level<lower)&(iris<1)
    ink('451427', inside)
    ink('d53265', inside*np.clip((level+13)/26,0,1)*np.clip((1-iris)*10,0,1))
    ink('ff967c', inside*np.exp(-((iris-.76)/.15)**2)*np.clip(level/13,0,1))
    dot(41,220,8.5,13,'461027',.94,.35)
    dot(41,228,5,6,'b62a54',.72,1)
    ink('421a21', (abs(local)<1)&(level<upper+1.5)&(level>upper-(4+local*2)*arch-1))
    ink('753435', (local>.1)&(level>lower-1)&(level<lower+.6)&(local<1))
    for start, height, length in [(52,199,9),(58,202,11),(62,206,12),(65,212,11),(66,218,9)]:
        fraction = (distance-start)/length
        ink('411923', (fraction>0)&(fraction<1)&(abs(down-height+6*fraction**2)<3.4*(1-fraction)))
    dot(41-side*6,212,3.9,3.7,'fffdf5')
    dot(41+side*8,219,1.7,1.6,'fff6d4')
    for center, height, radius in [(34,232,1.3),(45,235,1.2),(50,230,2),(38,236,.7)]:
        dot(center,height,radius,radius,'fff2c7')
    brow = (distance-43)/19
    ink('97503b', abs(down-173-6*brow**2)<2.4*(1-brow**2))
    smile = distance/16
    mouth = (down>262+1.7*smile**2)&(down<277-14*smile**2)
    ink('802929', mouth)
    ink('ff8980', mouth & (down>268+6*smile**2))
    ink('fffdf4', mouth & (down<265-5*smile**2)&(down>262.6))
    dot(15,264,1.8,1.6,'782723')
    image = bpy.data.images.new('樱桃微笑 · 彩绘', size, size, alpha=False)
    image.pixels.foreach_set(pixels.ravel())
    image.pack()
    texture = face.node_tree.nodes.new('ShaderNodeTexImage')
    texture.image = image
    texture.location = (-350,300)
    face.node_tree.links.new(texture.outputs[0], face.node_tree.nodes['Principled BSDF'].inputs[0])


paint()
section('02 · 发型 | 分缝与卷束')
def cap(time, around):
    angle = tau*around
    limit = 1.03+1.79*(1-exp(-((1-cos(angle))/.49)**1.6))
    polar = limit*time
    volume = 1+.012*sin(20*angle+polar*4)*sin(polar)
    return 132*sin(polar)*sin(angle)*volume, 132*sin(polar)*cos(angle)*volume-10, 178-125*cos(polar)


sheet('发根', hair, 64, 160, cap)
for sign in (-1,1):
    def curl(points, shade=hair, ratio=.56):
        lock('卷发',shade,[(sign*pos,front,down,radius) for pos,front,down,radius in points],ratio,True)
    for index, root_angle in enumerate((-.48,-.13,.26,.58,.99,1.42,1.76,2.16,2.46)):
        phase = 1.7*index+.6*sign
        angle = root_angle+.038*sin(phase)
        breadth = .233+.023*cos(phase)
        def comb(time, around):
            sweep = time*1.49
            flow = time*time*(3-2*time)
            part = angle+breadth*sin(around*tau)+(.97-.22*angle)*flow
            part += .065*sin(phase+time*3)*sin(pi*time)
            radius = 1+.033*cos(tau*around)+.006*cos(3*tau*around+time*4+phase)
            radius -= (.12 if index == 0 else .043)*exp(-(time/.083)**2)
            width = 137*sin(sweep)*radius
            depth = -10-136*cos(sweep)*sin(part)*radius
            height = 178-129*cos(sweep)*cos(part)*radius
            gather = time**3
            seam = 2.3*sin(3*part+.4)*(1-time)**3
            return seam+sign*(width-31*gather), depth-36*gather, height+105*gather
        sheet('梳纹 · 中分',hair,52,40,comb)
        for offset in (-.11,.035,.064):
            stroke('梳纹高光',fine,[(*comb(time,offset+.018*sin(phase+time*5)),sin(pi*time)) for time in np.linspace(0,1,55)],.4)
    curl([(99,-56,236,8),(104,-47,266,24),(109,-44,289,26),(120,-49,319,32),(139,-56,345,19)],hair,1.53)
    curl([(0,45,74,4),(62,65,99,30),(103,48,151,32),(118,36,210,23),(104,14,265,14),(96,6,289,3)])
    curl([(9,78,86,4),(74,88,122,15),(120,60,172,12),(145,41,212,6),(137,37,239,2),(121,35,247,.2)],light)
    curl([(68,79,146,9),(88,69,188,14),(82,58,229,11),(77,54,251,6),(65,56,260,.3)],light)
    curl([(104,-36,271,14),(122,-52,314,33),(156,-64,364,42),(145,-61,397,41),(119,-48,436,31),(136,-36,465,23),(171,-35,460,14),(176,-35,444,7),(164,-34,440,.3)])
    curl([(107,-25,283,10),(138,-26,331,19),(154,-19,370,23),(135,-15,403,21),(112,-12,436,14),(118,-7,460,9),(143,-6,472,.3)],light)
    curl([(110,-78,303,11),(164,-92,347,23),(183,-86,386,19),(157,-80,422,16),(147,-76,452,14),(166,-66,480,12),(158,-48,496,8),(137,-36,496,4),(132,-35,484,.3)])
    curl([(120,-40,318,4),(180,-37,340,7),(211,-32,373,4),(204,-31,400,2),(183,-30,406,.3)],light)
    curl([(114,-13,304,2),(144,-7,333,6),(171,-3,369,5),(162,3,398,3),(134,4,419,.2)],light)
    curl([(145,-48,389,6),(186,-47,412,10),(204,-46,438,8),(195,-45,457,5),(172,-42,464,.2)],light)
    curl([(97,44,108,2),(137,27,157,4),(143,32,191,2),(131,43,204,.2)],light)
    curl([(86,58,182,3),(85,61,222,7),(76,63,252,5),(64,61,266,2),(53,57,263,.15)],hair)
    curl([(105,-60,288,11),(143,-103,337,27),(162,-130,379,30),(144,-111,414,25),(126,-85,449,15),(146,-65,467,3)],hair,1.15)
    curl([(133,-51,389,7),(157,-43,419,13),(183,-38,452,10),(184,-34,479,8),(166,-33,496,6),(146,-32,490,3),(144,-32,481,.15)],hair)
    lock('侧卷',light,[(sign*114,-46,289,8),(sign*147,-87,330,17),(sign*178,-127,362,15),(sign*179,-112,395,16),(sign*166,-67,422,15),(sign*150,-47,450,11),(sign*158,-60,472,8),(sign*173,-90,475,6),(sign*178,-103,457,3),(sign*178,-92,449,.2)],.65,True,(sign,0,0))
    for index in range(3):
        shift = index*24
        lock('鬓发 · 侧梳',hair if index!=1 else light,[(sign*54,74-shift,79,3),(sign*104,60-shift,119,19),(sign*128,33-shift,166,22),(sign*128,3-shift,211,17),(sign*119,-23-shift*.5,252,12),(sign*107,-45,283,.5)],.43,True,(sign,0,0))


def fringe(points, shade=hair):
    lock('斜刘海',shade,points,.43,True)


fringe([(13,79,81,5),(-14,102,102,27),(-48,113,145,33),(-85,97,182,24),(-119,77,196,10),(-146,59,185,.2)])
fringe([(12,86,81,3),(44,106,112,22),(65,106,155,24),(92,95,192,17),(119,79,205,8),(142,60,191,.2)])
fringe([(13,91,82,3),(2,117,119,19),(-29,130,155,17),(-68,119,173,9),(-98,105,165,.2)],light)
fringe([(14,94,87,3),(17,127,128,8),(8,128,167,6),(-8,118,190,3),(-23,110,195,.15)],light)
fringe([(20,93,84,2),(56,119,119,9),(88,109,158,8),(122,83,179,5),(143,56,174,.2)],light)


def star(center, radius, facing=1):
    points = [Vector(center)+Vector((0, facing*radius*.48,0))]
    for index in range(10):
        angle = index*pi/5
        length = radius if index%2==0 else radius*.51
        points.append(Vector(center)+Vector((length*sin(angle),0,-length*cos(angle))))
    obj = mesh('星芒',gold,points,[(0,index+1,(index+1)%10+1) for index in range(10)],False)
    obj.modifiers.new('金托','SOLIDIFY').thickness=.009
    bevel = obj.modifiers.new('磨边','BEVEL')
    bevel.width=.003
    bevel.segments=3


def flower(center, radius, mat=cream, angle=0, tilt=0):
    right = Vector((cos(angle),-sin(angle),0))
    down = Vector((sin(angle)*sin(tilt),cos(angle)*sin(tilt),cos(tilt)))
    normal = down.cross(right)
    for index in range(5):
        phase = index*tau/5
        outward = right*sin(phase)-down*cos(phase)
        across = right*cos(phase)+down*sin(phase)
        def petal(time, around):
            width = sin(pi*time)**.6*(.22+.29*time)
            length = time-.085*time**5*exp(-14*sin(around*tau)**2)
            cup = .15*time+.16*time**4+.11*width*cos(around*tau)+.08*sin(around*tau)**2
            return Vector(center)+radius*(outward*length+across*width*sin(tau*around)+normal*cup)
        sheet('八重樱 · 花瓣',mat,10,12,petal)
    gem('花蕊',gold, Vector(center)+normal*.2*radius,(radius*.21,)*3)


def bow(center, scale, facing=1, long=False):
    def local(horizontal, front, down):
        return Vector(center)+scale*Vector((horizontal,front*facing,down))
    for sign in (-1,1):
        def loop(time, around):
            angle = tau*around
            width = 9+18*sin(time*2.08)
            return local(sign*(3+48*time+4*sin(pi*time)+4*cos(angle)*time),
                         (5+8*time)*cos(angle)+3*sin(2.5*pi*sin(angle))*sin(pi*time),
                         width*sin(angle)-5*time)
        sheet('缎带 · 蝶翼',pink,26,48,loop,True,1.4)
        stroke('滚边',lining,[loop(1,index/64) for index in range(64)],.85,True)
        def tail(time, across):
            offset = across*2-1
            return local(sign*(8+(40 if long else 21)*time+offset*(10+time*16)),
                         -2+time*(83 if long else 4)+4*sin(offset*4+time*2)-6*offset*time*long,
                         7+(98 if long else 51)*time-17*offset*time**3)
        sheet('缎带 · 垂尾',pink,24,24,tail,False,1.6)
        for edge in (0,1):
            stroke('绸边',lining,[tail(index/32,edge) for index in range(33)],.9)
        stroke('绸边',lining,[tail(1,index/32) for index in range(33)],.9)
    gem('蝴蝶结心',rose,center,(12*scale,13*scale,14*scale))


section('03 · 樱花冠与发带')
def crown(angle):
    return 94*sin(angle), 61*cos(angle), 61+44*(1-cos(angle))
stroke('金冠',gold,[crown(angle) for angle in np.linspace(-1.37,1.37,90)],4)
for sign in (-1,1):
    bow((sign*109,22,288),.99)
    bow((sign*110,-104,291),.95,-1)
    lathe('束发绸带',rose,[(282,19,35,sign*107,-40),(286,22,39,sign*107,-40),(292,22,39,sign*107,-40),(296,19,36,sign*107,-40)])
    for index in range(1,9):
        angle = sign*index*.145
        center = Vector(crown(angle))
        gem('珍珠',cream,center,(5,5,5))
        if index in (3,5,7):
            flower(center+Vector((0,5,-5)), 14 if index==5 else 10, lining if index==3 else cream,angle*.54)
        if index in (3,6,8):
            lock('金叶',gold,[(*center,1),(*(center+Vector((sign*6,1,-11))),6),(*(center+Vector((sign*14,1,-20))),.2)],.32)
flower((0,62,42),33)
star((0,73,41),15)
flower((0,-55,46),28,cream,pi)
star((0,-66,46),13,-1)
section('04 · 身体与手部')
lathe('颈肩',skin,[(265,20,21,0,4),(310,20,21,0,4),(320,26,27,0,3),(334,73,42,0,0),(360,70,44,0,0)])
for sign in (-1,1):
    gem('耳廓',skin,(89*sign,40,239),(16,17,22))
    gem('耳窝',material('耳粉','e99a80'),(101*sign,43,239),(5,10,14))
    gem('珠坠',cream,(98*sign,45,257),(5,5,6))
    lathe('手臂与手掌',skin,[(365,21,22,76*sign,0),(411,18,19,87*sign,2),(449,16,17,103*sign,4),(468,17,17,115*sign,7),(497,14,14,136*sign,11),(524,10,11,156*sign,16),(537,14,11,170*sign,22),(546,12,10,183*sign,23),(551,5,7,188*sign,22)])
    for finger in range(4):
        base = 177+finger*4
        tip = 201+finger*4
        front = 32-finger*6
        lock('指尖',skin,[(sign*base,front,540,4.5),(sign*(base+12),front,545,4.1),(sign*tip,front,555+3*sin(finger),3.5),(sign*(tip+2),front,558+3*sin(finger),.2)],1)
    lock('拇指',skin,[(sign*166,25,536,6),(sign*172,34,548,5),(sign*182,39,555,4),(sign*185,40,555,.3)],1)
    lathe('腿',skin,[(592,34,37,40*sign,0),(706,32,33,40*sign,0),(748,27,29,41*sign,5),(793,29,31,43*sign,-2),(832,26,26,43*sign,-3),(887,20,21,43*sign,0),(940,19,19,43*sign,0)])


section('05 · 泡袖与胸衣')
lathe('公主线胸衣',pink,[(324,28,27,0,0,0),(337,71,42,0,0,0),(355,81,54,0,0,1),(390,74,56,0,0,2),(423,66,49,0,0,1),(459,71,54,0,0,1)],14,112)
for sign in (-1,1):
    lathe('灯笼袖',pink,[(331,2,2,72*sign,0,0),(342,21,27,77*sign,0,1),(371,34,40,86*sign,0,3),(388,33,36,89*sign,0,4),(403,23,26,89*sign,0,2),(408,21,22,89*sign,0,0)],9,90)
    lathe('袖口',cream,[(404,21,23,89*sign,0,1),(410,22,24,90*sign,0,2),(423,29,30,93*sign,0,4),(425,28,29,93*sign,0,4)],12,96)
    for facing in (-1,1):
        def collar(time, across):
            outer = spline(np.array([(0,52,334),(14,60,351),(34,56,358),(51,47,348),(63,31,332),(66,0,326)],float),across)
            inner = Vector((21*sin(across*pi/2),23*cos(across*pi/2),317-5*across))
            position = inner.lerp(Vector(outer),time)
            return sign*position.x,facing*(position.y+sin(time*pi)*10*cos(across*pi/2)),position.z-6*sin(time*pi)
        sheet('花瓣翻领',cream,20,48,collar,False,1.4)
        stroke('领缘',thread,[collar(.94,index/64) for index in range(65)],.85)
        flower((sign*30,facing*59,343),10,lining,0 if facing==1 else pi,.33)
        for index in range(25):
            gem('领花边',cream,collar(1,index/24),(2.6,2.6,2.6))
    stroke('胸省',lining,[(sign*31,48+4*sin(time*pi),352+66*time) for time in np.linspace(0,1,30)],1.6)
for height in (359,378,397):
    gem('金扣',gold,(0,58,height),(4,3,4))
    gem('珠扣',cream,(0,60,height),(2.7,2,2.7))
lathe('褶腰封',rose,[(415,67,53,0,0),(419,72,57,0,0),(426,71,56,0,0),(431,73,57,0,0),(438,71,56,0,0),(444,73,58,0,0),(452,72,57,0,0),(459,76,60,0,0)],cols=96)
bow((0,71,438),1.05,1,True)
star((0,88,438),23)
bow((0,-71,438),1.05,-1,True)


section('06 · 花瓣外裙与双层蕾丝')
for tier in (0,1):
    def petticoat(time, around):
        angle = tau*around
        pleat = cos(32*angle+.4*sin(time*6)) + .27*cos(64*angle)
        radius = 67+(152-7*tier)*time**.78+time**3*pleat*8
        return radius*sin(angle),radius*cos(angle)*.89,452+(247+40*tier)*time+time**4*(3*pleat-4*abs(sin(32*angle))**4)
    sheet('绣花衬裙',cream,38,512,petticoat,True,1.3)
    for line in (.954,1):
        stroke('绣边',lining if line<1 else cream,[petticoat(line,index/640) for index in range(640)],1.4,True)
    for index in range(32):
        around=index/32
        point=Vector(petticoat(.91,around))
        flower(point, 11 if not tier else 7, lining, around*tau,.4)
        if tier:
            for offset in range(7):
                gem('蕾丝珠点',lining,petticoat(.974,around+offset/224),(1.25,)*3)
        for sign in (-1,1):
            stroke('叶纹',thread,[(*petticoat(.91-.028*time,around+sign*.012*time),sin(time*pi)) for time in np.linspace(0,1,12)],2.1)
for index in range(10):
    middle=(index+.5)*tau/10
    def panel(time, fraction):
        offset = 2*fraction-1
        angle = middle+offset*.316+time*.035
        radius=68+157*time**.78+5*sin(time*pi)+4*cos(offset*pi)*sin(pi*time)+3*cos(offset*2*pi)*sin(pi*time)
        down=450+time*211-time**4*(14*abs(offset)+27*offset**4)
        return radius*sin(angle), .89*radius*cos(angle),down
    sheet('樱瓣裙片',pink,42,42,panel,False,2.2)
    def embroidery(time, fraction, lift=2):
        point=Vector(panel(time,fraction))
        angle=middle+(fraction-.5)*.632
        return point+Vector((sin(angle),cos(angle),-.48))*lift
    sheet('金色裙缘',thread,3,64,lambda time,across: embroidery(.975+.025*time,across),False,.6)
    for edge in (.008,.992):
        stroke('嵌线',thread,[embroidery(time,edge) for time in np.linspace(.05,1,60)],1.45)
    flower(embroidery(.82,.5,3),21,cream,middle,.61)
    for sign in (-1,1):
        def vine(time):
            return embroidery(.845+.015*sin(5*time)-.12*time**3,.5+sign*(.06+.31*time),3)
        stroke('金枝',thread,[vine(time) for time in np.linspace(0,1,36)],1)
        for step in (.32,.56,.78):
            origin=vine(step)
            for direction in (-1,1):
                delta=Vector((sign*9*cos(middle),-sign*9*sin(middle),direction*10))
                lock('绣叶',thread,[(*origin,.2),(*(origin+delta*.55),3),(*(origin+delta),.12)],.46,axis=(sin(middle),cos(middle),0))
        flower(vine(1),8,lining,middle,.6)
    flower(embroidery(.59,.43,3),8,cream,middle,.55)


section('07 · 玛丽珍与短袜')
for sign in (-1,1):
    center=43*sign
    lathe('堆堆袜',cream,[(866,23,23,center,0,1),(885,24,24,center,0,.5),(900,22,23,center,0,.6),(911,26,26,center,0,.8),(922,23,24,center,0,.8),(938,25,31,center,5,.7),(964,27,47,center,15,0),(979,25,47,center,16,0)],22,110)
    lathe('袜口荷叶边',cream,[(866,24,24,center,0,1),(872,25,25,center,0,2),(889,32,33,center,0,4),(892,31,32,center,0,4)],14,98)
    lathe('漆皮鞋',shoe,[(949,26,40,center,8),(955,29,51,center,13),(964,32,62,center,21),(978,33,65,center,23),(987,31,62,center,22),(990,24,50,center,20)])
    lathe('鞋口内衬',cream,[(916,22,24,center,0),(927,23,28,center,3),(938,25,36,center,7),(953,26,42,center,11),(966,28,53,center,17)])
    lathe('鞋底',sole,[(984,31,62,center,22),(987,32,64,center,22),(993,31,63,center,22),(996,28,60,center,22),(996,.1,.1,center,22)])
    def strap(time, around):
        angle=tau*around
        return center+28*sin(angle),5+(32+9*time)*cos(angle),940+time*11-12*cos(angle)
    sheet('鞋带',shoe,6,64,strap,True,2)
    stroke('搭扣',gold,[(center+sign*29,12+10*cos(angle),942+10*sin(angle)) for angle in np.linspace(0,tau,5)[:-1]],2.4,True)


bpy.context.view_layer.update()
for obj in scene.objects:
    origin = sum((Vector(corner) for corner in obj.bound_box),Vector())/8
    obj.data.transform(Matrix.Translation(-origin))
    obj.location = origin


section('09 · 摄影棚')
for name, location, power, width, tint in [
    ('主光',(-520,750,-230),480,4,(1,.91,.82)),('柔光',(470,600,300),235,4,(1,.86,.91)),
    ('轮廓',(470,-350,-80),400,2,(1,.76,.52)),('发光',(-500,-310,195),350,2,(1,.78,.66)),
    ('裙下补光',(0,490,950),86,3,(1,.91,.85)),('背面柔光',(0,-620,680),120,4,(1,.94,.87))]:
    lamp = place(name,bpy.data.lights.new(name,'AREA'))
    lamp.location = space(location)
    lamp.rotation_euler = (space((0,0,440))-lamp.location).to_track_quat('-Z','Y').to_euler()
    lamp.data.energy = power
    lamp.data.size = width
    lamp.data.color = tint
views = {}
for name, angle in [('front',0),('side',pi/2),('back',pi),('face',0)]:
    camera = place(name,bpy.data.cameras.new(name))
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = 1.92 if name=='face' else 5.36
    camera.location = space((1900*sin(angle),1900*cos(angle),180 if name=='face' else 502))
    camera.rotation_euler = (pi/2,0,angle)
    views[name] = camera
scene.camera = views['front']
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            viewport = area.spaces.active
            viewport.region_3d.view_perspective = 'CAMERA'
            viewport.shading.color_type = 'TEXTURE'
            viewport.overlay.show_overlays = False
if not preview:
    bpy.ops.wm.save_as_mainfile(filepath=str(output/'sakura-c.blend'), compress=True)
for name, camera in views.items():
    if '--portrait' in sys.argv and name!='face':
        continue
    scene.camera = camera
    if name=='face':
        scene.render.resolution_x = scene.render.resolution_y = 1500
    scene.render.filepath = str(output/f'{name}.png')
    bpy.ops.render.render(write_still=True)
