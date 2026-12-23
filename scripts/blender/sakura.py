import sys
from math import cos, sin, pi, exp, sqrt, tau
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector


root = Path(__file__).resolve().parents[2]
preview = '--preview' in sys.argv
output = root / 'assets/blender'
if '--study' in sys.argv:
    output = output / 'p1.9'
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
hair = material('巧克力栗', '60332f', .46)
light = material('焦糖发束', '764038', .43)
fine = material('铜棕发丝', '945947', .46)
strand = material('栗色发影', '49232a', .56)
petal_white = material('樱冠瓷白', 'fff5ec', .41)
pink = material('樱粉绸缎', 'dc7188', .32)
rose = material('玫瑰缎带', 'c94067', .31)
lining = material('花瓣里衬', 'f49ca6')
cream = material('香草蕾丝', 'fff0d9')
ivory = material('杏仁纱', 'f6d7bf', .62)
gold = material('香槟金', 'ffb548', .27, .58)
thread = material('淡金绣线', 'ffcf83', .38, .25)
shoe = material('覆盆子漆皮', 'ba365c', .22)
sole = material('红茶鞋底', '6d2937')

roots = material('栗色绞束', '60332f', .61)
roots.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .18
silk = material('樱粉丝绸', 'd66480', .28)
silk_shader = silk.node_tree.nodes['Principled BSDF']
silk_shader.inputs['Sheen Weight'].default_value = .19
silk_shader.inputs['Sheen Tint'].default_value = (1,.59,.48,1)
for painted in (skin, hair, light, roots, silk):
    tree = painted.node_tree
    pigment = tree.nodes.new('ShaderNodeAttribute')
    pigment.attribute_name = 'SakuraTint'
    pigment.location = (-340,320)
    tree.links.new(pigment.outputs['Color'],tree.nodes['Principled BSDF'].inputs['Base Color'])


def tint_surface(data, mat, points, name, stride):
    horizontal, depth, down = np.asarray(points).T
    colors = np.tile(mat.diffuse_color,(len(points),1))
    if mat == silk:
        along = np.linspace(0,1,len(points)//stride).repeat(stride)
        across = np.tile(np.arange(stride)/stride,len(points)//stride)
        if name == '樱瓣裙片':
            wave = tau*(across-.5)+.23*np.sin(5*along+horizontal*.013)
            fold = .5+.5*np.cos(2*wave+.65*np.sin(wave))
            shadow = .25*np.exp(-(along/.23)**2)+.24*(2*across-1)**4
            sheen = fold**5*np.exp(-((along-.42)/.29)**2)
        else:
            folds = 9 if name == '灯笼袖' else 16
            fold = .5+.5*np.cos(tau*folds*across+.4*np.sin(pi*along))
            shadow = .23*(2*along-1)**4
            sheen = fold**3*np.exp(-((along-.39)/.24)**2)
        colors[:,:3] *= (1-shadow-.19*(1-fold))[:,None]
        colors[:,:3] += sheen[:,None]*[.27,.135,.115]
    elif mat == skin:
        warmth = sum(np.exp(-((down-level)/width)**2) for level,width in
                     ((321,17),(398,22),(462,22),(548,17),(705,34),(751,24),(866,25)))
        colors[:,:3] *= 1-warmth[:,None]*[.045,.23,.24]
        if name in ('手臂与手掌','腿'):
            profile = horizontal.reshape(-1,stride)
            edge = abs(profile-profile.mean(axis=1,keepdims=True))/np.maximum(np.ptp(profile,axis=1,keepdims=True)*.5,1)
            colors[:,:3] *= 1.13-edge.reshape(-1,1)**2*[.25,.38,.36]
            glow = np.exp(-((edge.ravel()-.2)/.42)**2-((down-805)/50)**2)
            colors[:,:3] += glow[:,None]*[.09,.095,.085]
    else:
        angle = np.arctan2(horizontal,depth+10)
        phase = tau*(np.arange(len(points))%stride)/stride
        fiber = phase+.15*np.sin(down*.026+angle)
        crest = np.where(down<275,119+12*np.cos(3*angle),359+14*np.sin(abs(horizontal)*.055))
        crest += 4*np.sin(5*fiber)+2*np.sin(13*fiber)
        gleam = np.exp(-((down-crest)/16)**2)+.65*np.exp(-((down-448)/13)**2)
        glint = np.exp(-((down-crest)/6)**2)*(.5+.5*np.sin(9*fiber))**3
        shade = np.exp(-((down-275)/52)**2)+.65*np.exp(-((down-418)/21)**2)
        colors[:,:3] *= 1+gleam[:,None]*[.54,.68,.59]-shade[:,None]*[.33,.39,.26]
        colors[:,:3] *= (1+.075*np.sin(11*fiber)+.055*np.cos(19*fiber))[:,None]
        colors[:,:3] += glint[:,None]*[.23,.112,.062]
    layer = data.color_attributes.new(name='SakuraTint',type='FLOAT_COLOR',domain='POINT')
    layer.data.foreach_set('color',colors.astype('f').ravel())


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
    if mat in (skin,hair,light,roots,silk):
        tint_surface(obj.data,mat,points,name,stride)
    if thickness:
        obj.modifiers.new('布厚', 'SOLIDIFY').thickness = thickness*.005
    return obj


def spline(keys, time):
    step = time*(len(keys)-1)
    index = min(int(step), len(keys)-2)
    blend = step-index
    before, start, end, after = [keys[max(0, min(len(keys)-1, index+offset))] for offset in (-1, 0, 1, 2)]
    return start + .5*blend*(end-before + blend*(2*before-5*start+4*end-after + blend*(3*(start-end)+after-before)))


def lathe(name, mat, profile, folds=0, cols=64, scallop=0):
    keys = np.array(profile, float)
    def sample(time, around):
        down, width, depth, center, front, *ripples = spline(keys, time)
        angle = tau*around
        wave = ripples[0]*cos(folds*angle+.4*sin(time*pi)) if ripples else 0
        hem = scallop*time**3*cos(folds*angle)
        return center+(width+wave)*sin(angle), front+(depth+wave)*cos(angle), down-hem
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
        for offset, tint in ((-.14,fine),(-.065,strand),(.07,fine),(.095,fine),(.41,strand),(.54,fine)):
            stroke('发丝', tint, [(*surface(time, offset+.038*sin(time*5+offset)), sin(pi*time)**.85) for time in np.linspace(0,1,steps+1)], .39)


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
    ink('d88070', .35*np.clip((distance-54)/41,0,1)**2+.28*np.clip((down-273)/26,0,1)**2)
    ink('fff1d9', .26*np.exp(-(distance/32)**2-((down-236)/23)**2))
    ink('bf5e55', .20*np.exp(-((distance-46)/26)**2-((down-198)/9)**2))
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
    rays = np.arctan2(level-1, distance-41)
    glints = .78+.13*np.sin(29*rays)+.09*np.sin(53*rays)
    ink('ffaf8a', inside*np.exp(-((iris-.76)/.17)**2)*np.clip(level/13,0,1)*glints)
    ink('fa76a4', inside*np.exp(-((iris-.88)/.045)**2)*.32)
    dot(41,220,8.5,13,'461027',.94,.35)
    dot(41,228,5,6,'b62a54',.72,1)
    ink('421a21', (abs(local)<1)&(level<upper+1.5)&(level>upper-(4+local*2)*arch-1))
    ink('753435', (local>.1)&(level>lower-1)&(level<lower+.6)&(local<1))
    for start, height, length in [(50,198,6),(54,200,8),(58,202,10),(62,206,11),(65,212,10),(66,218,7)]:
        fraction = (distance-start)/length
        ink('411923', (fraction>0)&(fraction<1)&(abs(down-height+6*fraction**2)<2.65*(1-fraction)))
    dot(41-side*6,212,8,7,'ffc9df',.34,1)
    dot(41-side*6,212,4.4,4.1,'fffdf5')
    dot(41-side*1.2,207,1.25,1.15,'fff8df')
    dot(41+side*8,219,1.7,1.6,'fff6d4')
    for center, height, radius in [(34,232,1.3),(45,235,1.2),(50,230,2),(38,236,.7)]:
        dot(center,height,radius,radius,'fff2c7')
    brow = (distance-43)/19
    ink('97503b', abs(down-173-6*brow**2)<2.4*(1-brow**2))
    smile = distance/16
    mouth = (down>262-.75*smile**2)&(down<277-11*smile**2-5*smile**6)
    ink('802929', mouth)
    ink('ff8980', mouth & (down>268+6*smile**2))
    ink('fffdf4', mouth & (down<265-5*smile**2)&(down>262.6))
    dot(15,262,1.1,1,'782723')
    dot(0,280,6,1.5,'fff5da',.62,1)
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
    volume = 1+.008*sin(20*angle+polar*4)*sin(polar)
    # Keep the underlayer inside the V of the nape.
    nape = 14*exp(-((angle-pi)/.56)**2-((polar-2.85)/.34)**2)
    return 132*sin(polar)*sin(angle)*volume, 132*sin(polar)*cos(angle)*volume-10, 178-125*cos(polar)-nape


sheet('发根', hair, 64, 160, cap)


def parted_hair(sign):
    # Boundaries on the centre meridian, measured from the crown towards the nape.
    # All locks on a side share one surface, so their valleys can't open into gaps.
    parting = np.array([-.72,-.22,.15,.51,.74,1.01,1.30,1.63,2.02,2.34,2.66,2.94,3.36])
    parting += sign*np.array([0,0,.02,.008,-.012,.018,-.03,.022,.045,-.036,.043,-.02,0])
    accents = {4:.55,6:1 if sign>0 else .28,7:.26 if sign>0 else .8,9:.45}
    tie = Vector((.655,.395,.675)).normalized()
    steps, width = 80, 32
    points, colors, faces = [], [], []
    stride = (len(parting)-1)*width+1
    for row in range(steps+1):
        t = row/steps
        arc = sin(pi*t)
        for col in range(stride):
            i = min(col//width, len(parting)-2)
            u = col/width-i
            phase = 2.37*i+.64*sign
            theta = (1-u)*parting[i]+u*parting[i+1]
            theta += (.033*sin(9*theta+3*t+sign)+.052*sign*sin(4*theta))*arc
            # Travel over the ellipsoid to the bow. Arch at the crown, scoop under at the nape.
            root = Vector((0,sin(theta),-cos(theta)))
            x, back, z = root.slerp(tie,t*.974)
            bend = arc*(-.29*exp(-((theta-.48)/.63)**2)+.24*exp(-((theta-2.02)/.67)**2))
            back, z = back*cos(bend)-z*sin(bend), z*cos(bend)+back*sin(bend)
            ridge = sin(pi*u)**.52
            fullness = (.013+.013*arc)*(.85+.32*cos(phase))
            root_dip = exp(-(x/.06)**2)
            crown = exp(-((theta+.26)/.47)**2)*(1-t)**2
            radius = 1.015+fullness*ridge*(1+.42*(u-.5))*(1-root_dip)-.009*root_dip-.03*t**8-.07*crown
            # A few tapered subdivisions break up the large fans without detached tips.
            accent = accents.get(i,0)
            split = u-(.74-.29*sin(pi*t)+.25*cos(pi*t+phase))
            lift = accent*arc*exp(-((split-.14)/.14)**2)
            radius += .014*lift
            seam = (3.7*sin(2.1*theta-.7)+.6*sin(8*theta))*(1-t)**4
            pos = seam+sign*(138*x*radius-.38*(1-t)**6)
            depth = -10-137*back*radius
            down = 178+126*z*radius-12*exp(-(x/.14)**2-((theta-pi)/.54)**2)
            points.append((pos,depth,down))

            # Pigment follows each lock rather than a horizontal ring around the head.
            fiber = u+.033*sin(5*t+phase)*sin(pi*u)
            grain = .08*sin(19*fiber+phase)+.07*sin(41*fiber)+.06*sin(73*fiber+phase)
            value = (.5+.47*ridge+grain+.085*sin(phase))*(1-.4*exp(-(x/.043)**2))
            value *= 1-.15*exp(-((down-266)/52)**2)
            value += .14*lift-.48*accent*arc*exp(-(split/.072)**2)
            crest = 157-65*x+5*sin(phase)+4*sin(17*fiber)
            shine = exp(-((down-crest)/14)**2)*ridge*min(1,6*x)*(.92+.35*sin(38*fiber))
            shine += .65*exp(-(x/.013)**2-((theta-.78)/.47)**2)
            colors.append((.112*value+.136*shine,.041*value+.077*shine,.035*value+.068*shine,1))
            if row and col:
                k = row*stride+col
                face = (k-stride-1,k-1,k,k-stride)
                faces.append(face if sign>0 else face[::-1])
    obj = mesh('梳纹 · 中分',roots,points,faces)
    tint = obj.data.color_attributes.new(name='SakuraTint',type='FLOAT_COLOR',domain='POINT')
    tint.data.foreach_set('color',np.asarray(colors,dtype='f').ravel())

    # Trace fine strands on the sampled surface, tapering before the tie.
    surface = np.asarray(points).reshape(steps+1,stride,3)
    for i in range(2,len(parting)-2):
        for offset, ink, size in ((.06,strand,.46),(.34,fine,.19 if i<8 else .09),(.8,strand,.24)):
            phase = i*1.8+sign+offset*9
            path = []
            for row in range(steps+1):
                t = row/steps
                col = width*(i+offset+.052*sin(5*t+phase))
                k = int(col)
                a,b = surface[row,k:k+2]
                path.append((*(a+(col-k)*(b-a)),sin(pi*t)**.65*(.78+.22*cos(6*t+phase))))
            stroke('梳纹',ink,path,size)


for sign in (-1,1):
    parted_hair(sign)
    def curl(points, shade=hair, ratio=.56):
        controls = []
        for pos,front,down,radius in points:
            bend = max(0,(down-326)/190)
            sway = sign*bend*sin((down-336)/54)
            controls.append((sign*(pos+5.2*sway),front+4.2*sway,down+3.2*sign*bend,radius))
        lock('卷发',shade,controls,ratio,True)
    curl([(52,-41,71,1),(96,-76,109,9),(114,-98,164,11),(111,-101,212,9),(96,-87,249,6),(85,-66,272,.3)],hair,.54)
    curl([(81,-40,89,1),(117,-62,129,5),(143,-52,175,5),(137,-63,220,7),(113,-83,248,5),(89,-73,266,.4)],hair,.63)
    curl([(82,-62,96,.2),(118,-75,137,1.7),(154,-55,179,2.1),(151,-59,211,1.4),(129,-77,235,.2)],light)
    curl([(14,-37,294,.2),(32,-32,304+sign,.7),(54,-37,301-sign,.65),(75,-50,286,.2)],hair)
    if sign<0:
        curl([(75,-43,280,2),(56,-46,297,3),(49,-51,311,2),(54,-51,322,.2)],hair)
    curl([(101,-56,225,7),(104,-51,259,21),(109,-44,289,21),(120,-49,319,25),(139,-56,345,15)],hair,1.16)
    for offset, width in ((-20,10),(-3,15),(19,12)):
        lock('发根 · 绞束',roots,[
            (sign*112,-48+offset,239+offset*.5,2),(sign*126,-45+offset,266,width*.8),
            (sign*134,-43+offset,287,width),(sign*144,-52+offset,310,width+1),
            (sign*163,-73+offset,333,width*.7),(sign*175,-88+offset,352+offset*.5,.2)
        ],.52,True,(sign,0,0))
    lock('鬓发 · 收束',hair,[(sign*52,6,69,4),(sign*98,4,97,22),(sign*129,-8,148,26),(sign*132,-29,198,21),(sign*116,-47,248,13),(sign*105,-48,284,3)],.47,True,(sign,0,0))
    lock('鬓发 · 回弯',light,[(sign*79,41,92,2),(sign*122,23,134,10),(sign*145,-6,173,9),(sign*141,-36,213,7),(sign*117,-56,250,3),(sign*105,-55,274,.2)],.58,True,(sign,0,0))
    lock('鬓发 · 掠影',hair,[(sign*67,-10,74,3),(sign*104,-22,100,14),(sign*128,-32,140,18),(sign*133,-40,176,14),(sign*128,-48,206,10),(sign*116,-55,246,5),(sign*104,-49,272,.2)],.52,True,(sign,0,0))
    curl([(0,45,74,4),(62,65,99,30),(103,48,151,32),(118,36,210,23),(104,14,265,14),(96,6,289,3)])
    curl([(9,78,86,4),(74,88,122,15),(120,60,172,12),(145,41,212,6),(137,37,239,2),(121,35,247,.2)],light)
    curl([(68,79,146,9),(88,69,188,14),(82,58,229,11),(77,54,251,6),(65,56,260,.3)],light)
    curl([(104,-36,271,11),(124,-54,314,23),(164,-68,359,29),(154,-64,393,26),(116,-50,432,23),(126,-36,458,17),(158,-34,470,13),(188,-40,458,11),(196,-46,432,9),(174,-48,420,6),(158,-48,432,3),(166,-47,440,.2)])
    curl([(107,-25,283,8),(140,-28,331,14),(158,-20,370,17),(136,-16,405,15),(110,-12,438,10),(116,-7,462,7),(146,-6,474,.3)],light)
    curl([(110,-78,303,8),(168,-96,347,17),(190,-90,382,13),(162,-82,409,13),(132,-76,427,12),(124,-66,450,8),(146,-47,464,.2)])
    curl([(120,-40,318,3),(184,-38,340,5),(218,-32,373,3),(210,-31,400,1.6),(186,-30,406,.3)],light)
    curl([(127,-71,310,2),(175,-82,330,4),(214,-72,359,2.4),(222,-58,384,1.3),(208,-57,402,.15)],fine)
    curl([(147,-75,388,2.4),(186,-76,404,5),(210,-70,428,3.6),(206,-64,452,2.2),(186,-58,468,1.4),(170,-56,465,.15)],light)
    curl([(120,42,133,2),(145,24,153,4),(156,13,185,2.5),(148,22,204,1),(132,25,211,.15)],light)
    curl([(114,-13,304,2),(144,-7,333,6),(171,-3,369,5),(162,3,398,3),(134,4,419,.2)],light)
    curl([(145,-48,389,6),(186,-47,412,10),(204,-46,438,8),(195,-45,457,5),(172,-42,464,.2)],light)
    curl([(97,44,108,2),(137,27,157,4),(143,32,191,2),(131,43,204,.2)],light)
    curl([(86,58,182,3),(85,61,222,7),(76,63,252,5),(64,61,266,2),(53,57,263,.15)],hair)
    curl([(105,-60,288,8),(130,-98,322,16),(156,-118,349,20),(162,-126,372,21),(148,-122,396,20),(118,-112,419,15),(108,-96,440,11),(122,-76,460,7),(154,-63,468,.2)],hair,.82)
    curl([(112,-78,303,2.4),(136,-118,333,6),(150,-148,359,7.5),(146,-150,382,7),(124,-136,405,5),(106,-116,427,3),(104,-96,445,.2)],light)
    curl([(113,-56,410,6),(110,-78,446,12),(134,-96,463,13),(172,-90,478,10),(180,-62,498,8),(160,-38,513,6),(130,-36,509,4.5),(124,-48,493,2.2),(138,-56,488,.15)],hair,.88)
    curl([(124,-75,451,3),(166,-98,471,6),(186,-86,491,3.6),(180,-70,506,2.2),(164,-56,513,.2)],light)
    lock('侧卷',light,[(sign*114,-46,289,6),(sign*150,-90,330,13),(sign*184,-132,362,11),(sign*186,-116,395,12),(sign*192,-70,419,8),(sign*198,-46,445,6),(sign*182,-62,463,5),(sign*152,-96,465,4.5),(sign*132,-114,449,2.2),(sign*124,-98,439,.2)],.58,True,(sign,0,0))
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
            thickness = .30 if mat == petal_white else .11
            cup = .15*time+.16*time**4+thickness*width*cos(around*tau)+.08*sin(around*tau)**2
            return Vector(center)+radius*(outward*length+across*width*sin(tau*around)+normal*cup)
        sheet('八重樱 · 花瓣',mat,10,12,petal)
    gem('花蕊',gold, Vector(center)+normal*.2*radius,(radius*.21,)*3)


def bow(center, scale, facing=1, long=False):
    def local(horizontal, front, down):
        return Vector(center)+scale*Vector((horizontal,front*facing,down))
    for sign in (-1,1):
        def loop(time, around):
            angle = tau*around
            if not long:
                return local(sign*(3+48*time+4*sin(pi*time)+4*cos(angle)*time),
                             (5+8*time)*cos(angle)+3*sin(2.5*pi*sin(angle))*sin(pi*time),
                             (9+18*sin(time*2.08))*sin(angle)-5*time)
            width = 8+20*sin(time*2.13)
            fold = sin(2.25*pi*sin(angle)+.48*sign+.6*time)
            pinch = (1-time)**.7*sin(pi*time)**.55
            return local(sign*(3+48*time+4*sin(pi*time)+4*cos(angle)*time-5*time**3*sin(angle)**2),
                         (5+9*time+6*fold*pinch)*cos(angle),
                         width*sin(angle)-(6+sign)*time+2*fold*pinch)
        sheet('缎带 · 蝶翼',pink,26,48,loop,True,1.4)
        stroke('滚边',lining,[loop(1,index/64) for index in range(64)],.85,True)
        def tail(time, across):
            offset = across*2-1
            drape = sin(pi*time)*long
            return local(sign*(8+(40 if long else 21)*time+offset*(10+time*16)+5*drape),
                         -2+time*(83 if long else 4)+(4+3*drape)*sin(offset*4+time*2)-6*offset*time*long+8*drape,
                         7+(98 if long else 51)*time-(17*offset+5*long*(1-offset**2))*time**3)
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
for sign in (-1,1):
    stroke('花冠拱托',gold,[(sign*24*sin(pi*time),60-71*time,61-8*sin(pi*time)-8*time) for time in np.linspace(0,1,36)],2.4)
    lock('冠心托叶',gold,[(0,52,64,2),(sign*19,49,49,6),(sign*34,41,36,.2)],.42)
gem('花托',gold,(0,51,48),(13,9,14))
flower((0,57,43),34,petal_white,0,.32)
star((0,68,40),15)
section('04 · 身体与手部')
lathe('颈肩',skin,[(265,20,21,0,4),(310,20,21,0,4),(320,26,27,0,3),(334,73,42,0,0),(360,70,44,0,0)])
for sign in (-1,1):
    gem('耳廓',skin,(89*sign,40,239),(16,17,22))
    gem('耳窝',material('耳粉','e99a80'),(101*sign,43,239),(5,10,14))
    gem('珠坠',cream,(98*sign,45,257),(5,5,6))
    lathe('手臂与手掌',skin,[(365,21,22,76*sign,0),(411,18,19,87*sign,2),(449,16,17,103*sign,4),(468,17,17,115*sign,7),(497,14,14,136*sign,11),(524,10,11,156*sign,16),(537,14,11,170*sign,22),(546,12,10,183*sign,23),(551,5,7,188*sign,22)])
    for finger, (tip, level) in enumerate(((207,563),(213,561),(210,557),(202,552))):
        front = 31-finger*5.7
        spread = (1.5-finger)*1.7
        lock('指尖',skin,[(sign*178,front,544,4.6),(sign*189,front,546,3.8),
                         (sign*(tip-6),front+spread,level-7,3.3),(sign*tip,front+spread,level-2,2.7),
                         (sign*(tip+1),front+spread,level,.2)],.94)
    lock('拇指',skin,[(sign*166,25,536,6),(sign*171,32,545,5.4),(sign*178,39,552,4.2),(sign*185,40,552,3),(sign*187,40,551,.3)],1)
    lathe('腿',skin,[(592,34,37,40*sign,0),(706,32,33,40*sign,0),(748,27,29,41*sign,5),(793,29,31,43*sign,-2),(832,26,26,43*sign,-3),(887,20,21,43*sign,0),(940,19,19,43*sign,0)])


section('05 · 泡袖与胸衣')
lathe('公主线胸衣',silk,[(324,28,27,0,0,0),(337,71,42,0,0,0),(355,81,54,0,0,1.5),(390,74,56,0,0,2.4),(411,69,52,0,0,3),(423,66,49,0,0,1),(459,71,54,0,0,1)],16,128)
for sign in (-1,1):
    lathe('灯笼袖',silk,[(331,2,2,72*sign,0,0),(342,21,27,77*sign,0,1),(371,34,40,86*sign,0,3),(388,33,36,89*sign,0,4),(403,23,26,89*sign,0,2),(408,21,22,89*sign,0,0)],9,90)
    lathe('袖口',cream,[(404,21,23,89*sign,0,1),(410,22,24,90*sign,0,2),(423,29,30,93*sign,0,4),(425,28,29,93*sign,0,4)],12,96,2.8)
    for facing in (-1,1):
        def collar(time, across):
            outer = spline(np.array([(0,52,334),(14,60,351),(34,56,358),(51,47,348),(63,31,332),(66,0,326)],float),across)
            inner = Vector((21*sin(across*pi/2),23*cos(across*pi/2),317-5*across))
            position = inner.lerp(Vector(outer),time)
            return sign*position.x,facing*(position.y+sin(time*pi)*10*cos(across*pi/2)),position.z-6*sin(time*pi)
        sheet('花瓣翻领',cream,20,48,collar,False,1.4)
        stroke('领缘',thread,[collar(.94,index/64) for index in range(65)],.85)
        flower((sign*30,facing*59,343),10,lining,0 if facing==1 else pi,.33)
        for direction in (-1,1):
            stroke('领口金绣',thread,[(sign*(30+direction*(9+8*time)),facing*(59-3*direction*time),343-6*time**2, sin(pi*time)**.6) for time in np.linspace(0,1,12)],1.5)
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
    folds = 24 if tier == 0 else 28
    fabric = cream if tier == 0 else ivory
    def petticoat(time, around):
        angle = tau*(around+.5*tier/folds)
        phase = tau*folds*around
        pleat = cos(phase+.5*sin(time*6))+.21*cos(2*phase)
        radius = 67+(153-13*tier)*time**.78+time**3*(9*pleat+3*sin(5*angle))
        scallop = 5*cos(phase)+2*cos(3*phase)+3*sin(5*angle+.8*tier)
        return radius*sin(angle),radius*cos(angle)*.89,452+(242+44*tier)*time+time**5*scallop
    sheet('绣花衬裙',fabric,38,folds*20,petticoat,True,1.3)
    for line in (.954,1):
        stroke('绣边',lining if line<1 else cream,[petticoat(line,index/640) for index in range(640)],1.4,True)
    for index in range(folds):
        around=index/folds
        point=Vector(petticoat(.91,around))
        flower(point, 12 if not tier else 7, lining if not tier else cream, (around+.5*tier/folds)*tau,.4)
        if tier:
            for offset in range(7):
                gem('蕾丝珠点',cream,petticoat(.974,around+offset/(7*folds)),(1.6,)*3)
        for sign in (-1,1):
            stroke('叶纹',thread,[(*petticoat(.91-.028*time,around+sign*.012*time),sin(time*pi)) for time in np.linspace(0,1,12)],2.1)
for index in range(10):
    middle=(index+.5)*tau/10
    length = 202+12*cos(2*middle)+7*sin(3*middle+.4)
    def panel_angle(time, offset):
        return middle+offset*(.316+.035*time**4)+time*.035
    def panel(time, fraction):
        offset = 2*fraction-1
        angle = panel_angle(time, offset)
        fold = 5*cos(offset*pi)+3*cos(offset*2*pi+.6*sin(middle))
        radius=68+157*time**.78+(5+fold)*sin(time*pi)+time**4*(5*cos(offset*pi/2)+4*offset-15*offset**4)
        down=450+time*length-time**4*(21*offset**2+20*offset**6+6*offset)
        return radius*sin(angle), .89*radius*cos(angle),down
    sheet('樱瓣裙片',silk,42,42,panel,False,2.2)
    def embroidery(time, fraction, lift=2):
        point=Vector(panel(time,fraction))
        angle=panel_angle(time, 2*fraction-1)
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
    lathe('袜口荷叶边',cream,[(866,24,24,center,0,1),(872,25,25,center,0,2),(889,32,33,center,0,4),(892,31,32,center,0,4)],14,98,3.4)
    upper = lathe('漆皮鞋',shoe,[(949,26,40,center,8),(955,29,51,center,13),(964,32,62,center,21),(978,33,65,center,23),(987,31,62,center,22),(990,24,50,center,20)])
    lathe('鞋口内衬',cream,[(916,22,24,center,0),(927,23,28,center,3),(938,25,36,center,7),(953,26,42,center,11),(966,28,53,center,17)])
    outsole = lathe('鞋底',sole,[(984,31,62,center,22),(987,32,64,center,22),(993,31,63,center,22),(996,28,60,center,22),(996,.1,.1,center,22)])
    for piece in (upper, outsole):
        for vertex in piece.data.vertices:
            arch = min(1,max(0,(vertex.co.y+.16)/.22))
            vertex.co.z += .084*arch**2*(3-2*arch)*max(0,1-vertex.co.z/.235)
    lathe('小方跟',shoe,[(973,24,20,center,-19),(980,23,20,center,-19),(993,21,18,center,-19)])
    lathe('跟底',sole,[(992,21,18,center,-19),(996,21,18,center,-19),(996,.1,.1,center,-19)])
    def strap(time, around):
        angle=tau*around
        instep = max(0,cos(angle))
        depth = 29+3*time+(3+6*time)*instep
        return center+28*sin(angle),6+depth*cos(angle),940+time*12-10*instep+5*max(0,-cos(angle))
    sheet('鞋带',shoe,6,64,strap,True,2)
    stroke('搭扣',gold,[(center+sign*29,12+11*cos(angle),944+11*sin(angle)) for angle in np.linspace(0,tau,5)[:-1]],2.4,True)


bpy.context.view_layer.update()
for obj in scene.objects:
    origin = sum((Vector(corner) for corner in obj.bound_box),Vector())/8
    obj.data.transform(Matrix.Translation(-origin))
    obj.location = origin


section('09 · 摄影棚')
for name, location, power, width, tint in [
    ('主光',(-520,750,-230),480,4,(1,.91,.82)),('柔光',(470,600,300),235,4,(1,.86,.91)),
    ('轮廓',(470,-350,-80),400,2,(1,.76,.52)),('发光',(-500,-310,195),350,2,(1,.78,.66)),
    ('裙下补光',(0,490,950),86,3,(1,.91,.85)),('背面柔光',(0,-620,680),120,4,(1,.94,.87)),
    ('发缘暖光',(-395,-75,60),42,.85,(1,.77,.56)),
    ('发梢逆光',(475,-180,35),18,1.15,(1,.82,.68))]:
    lamp = place(name,bpy.data.lights.new(name,'AREA'))
    lamp.location = space(location)
    target = 185 if name in ('发缘暖光','发梢逆光') else 440
    lamp.rotation_euler = (space((0,0,target))-lamp.location).to_track_quat('-Z','Y').to_euler()
    if name=='发缘暖光':
        lamp.data.spread = 1.1
    if name=='发梢逆光':
        lamp.data.spread = 1.45
        lamp.light_linking.receiver_collection = bpy.data.collections['02 · 发型 | 分缝与卷束']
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
if preview or '--study' in sys.argv:
    for name, depth, angle in [('rear-quarter',-1344,3*pi/4),('front-quarter',1344,pi/4)]:
        camera = place(name,bpy.data.cameras.new(name))
        camera.data.type = 'ORTHO'
        camera.data.ortho_scale = 2.95
        camera.location = space((1344,depth,265))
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
    if name in ('face','rear-quarter','front-quarter'):
        scene.render.resolution_x = scene.render.resolution_y = 1500
    scene.render.filepath = str(output/f'{name}.png')
    bpy.ops.render.render(write_still=True)
