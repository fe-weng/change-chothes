import sys
from math import cos, sin, pi, exp, sqrt, tau
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector


root = Path(__file__).resolve().parents[2]
preview = '--preview' in sys.argv
output = root / 'assets/blender'
if '--study' in sys.argv:
    output = output / 'p1.13'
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
curl_satin = material('栗色卷尾', '693a35', .55)
curl_satin.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .27
silk = material('樱粉丝绸', 'd66480', .28)
silk_shader = silk.node_tree.nodes['Principled BSDF']
silk_shader.inputs['Sheen Weight'].default_value = .19
silk_shader.inputs['Sheen Tint'].default_value = (1,.59,.48,1)
painted_materials = (skin, hair, light, roots, silk, pink, petal_white, curl_satin)
for painted in painted_materials:
    tree = painted.node_tree
    pigment = tree.nodes.new('ShaderNodeAttribute')
    pigment.attribute_name = 'SakuraTint'
    pigment.location = (-340,320)
    tree.links.new(pigment.outputs['Color'],tree.nodes['Principled BSDF'].inputs['Base Color'])


def tint_ponytail(rgb, rings):
    # Each ring follows the lock. Keep the fine grain continuous around the seam.
    centers = rings.mean(axis=1)
    length = np.linalg.norm(np.diff(centers,axis=0),axis=1)
    arc = np.r_[0,length.cumsum()][:,None]
    stride = rings.shape[1]
    phase = tau*np.arange(stride)/stride
    fiber = phase+.09*np.sin(arc/48+phase)+.035*np.cos(arc/23-2*phase)
    grain = .18*np.sin(9*fiber)+.12*np.cos(17*fiber+.6)+.085*np.sin(23*fiber)
    x, depth, down = np.moveaxis(rings,2,0)
    outer = np.clip((abs(x)-154)/62,0,1)
    # Warm broken crescents at the outer turns; cooler reflected color underneath.
    crest = down+7*np.sin(3*fiber)+3*np.cos(9*fiber)+.13*(depth+90)
    gleam = np.exp(-((crest-354)/19)**2)+.82*np.exp(-((crest-436)/15)**2)
    tips = np.clip((down-426)/85,0,1)
    shadow = np.exp(-((down-294)/37)**2)+.61*np.exp(-((down-403)/21)**2)
    threads = (.5+.5*np.cos(8*fiber+.7*np.sin(5*fiber)))**6
    sheen = gleam*(.15+.85*outer)*(.22+threads)
    rgb *= (1.07+grain-.32*shadow)[...,None]
    rgb += sheen[...,None]*[.32,.195,.14]
    rgb += tips[...,None]*[.061,.044,.057]
    rgb += (outer**3*(.15+threads))[...,None]*[.35,.19,.118]
    rgb += (threads*(.5+.5*np.sin(arc/31+4*phase))**2)[...,None]*[.095,.052,.034]


def tint_surface(data, mat, points, name, stride):
    points = np.asarray(points)
    horizontal, depth, down = points.T
    colors = np.tile(mat.diffuse_color,(len(points),1))
    if data.materials[0] == curl_satin:
        tint_ponytail(colors[:,:3].reshape(-1,stride,3),points.reshape(-1,stride,3))
    elif mat == petal_white:
        radius = np.linspace(0,1,len(points)//stride).repeat(stride)
        edge = np.sin(tau*(np.arange(len(points))%stride)/stride)**2
        colors[:,:3] *= 1-(1-radius[:,None])**2*[.09,.60,.58]
        colors[:,:3] *= 1-edge[:,None]*[.035,.15,.14]
    elif mat == pink:
        t = np.linspace(0,1,len(points)//stride).repeat(stride)
        v = np.tile(np.arange(stride),len(points)//stride)
        if name.startswith('缎带 · 蝶翼'):
            wrapped = name.endswith('环绕')
            if wrapped:
                t = 1-np.abs(2*t-1)
            across = np.sin(tau*v/stride)
            crease = np.exp(-((across-.09*t)/.24)**2)
            shadow = .35*np.exp(-(t/.24)**2)+.46*crease*(1-t)**1.6
            highlight = np.exp(-((np.abs(across)-.49)/.22)**2-((t-.53)/.37)**2)
            highlight += .46*np.exp(-((t-.93)/.09)**2)
            shadow += .21*np.clip((np.abs(across)-.55)/.45,0,1)
            if wrapped:
                shadow += .23*np.exp(-((across-.19*t)/.19)**2)*np.sin(pi*t)
                shadow += .18*np.maximum(0,across)
                highlight += .45*np.exp(-((across+.22-.17*t)/.14)**2)*np.sin(pi*t)
        elif name == '蝴蝶结心':
            shadow = .52*(2*t-1)**4
            highlight = np.exp(-((t-.36)/.21)**2)*np.maximum(0,np.cos(tau*v/stride))**4
        else:
            across = 2*v/(stride-1)-1
            shadow = .4*np.exp(-(t/.44)**2)+.14*np.exp(-((across+.35)/.24)**2)
            highlight = .58*np.exp(-((across-.31+.14*t)/.26)**2)
        colors[:,:3] *= 1-shadow[:,None]*[.78,1,.88]
        colors[:,:3] += highlight[:,None]*[.35,.23,.24]
    elif mat == silk:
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
        if mat == roots:
            side_lock = np.exp(-((down-164)/68)**2)*np.clip((-depth-45)/42,0,1)
            colors[:,:3] *= 1-side_lock[:,None]*[.32,.18,.12]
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
    # Retain each lock's original palette in SakuraTint under one softer shader.
    surface_mat = curl_satin if name == '卷发 · 马尾' else mat
    obj = mesh(name, surface_mat, points, faces)
    if surface_mat in painted_materials:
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


def lock(name, mat, control, ratio=.56, grooves=False, axis=(0,1,0), spiral=False):
    keys = np.array(control, float)
    if spiral:
        # Ease the control polygon before bending a broad lock around a small curl.
        keys[1:-1,:3] = (keys[:-2,:3]+8*keys[1:-1,:3]+keys[2:,:3])/10
    steps = len(keys)*7
    frames = []
    for time in np.linspace(0, 1, steps+1):
        center = spline(keys, time)
        tangent = Vector((spline(keys, min(1,time+.001))-spline(keys, max(0,time-.001)))[:3]).normalized()
        across = tangent.cross(Vector(axis)).normalized()
        normal = across.cross(tangent)
        frames.append((Vector(center[:3]), across*center[3], normal*center[3]*ratio))
    if spiral:
        # Tight turns need a narrower section than the local radius of curvature.
        centers = np.array([frame[0] for frame in frames])
        delta = np.diff(centers,axis=0)
        lengths = np.linalg.norm(delta,axis=1)
        turn = np.linalg.norm(np.diff(delta/lengths[:,None],axis=0),axis=1)
        limits = .72*(lengths[1:]+lengths[:-1])/(2*np.maximum(turn,1e-6))
        radii = np.array([across.length for _,across,_ in frames])
        factors = np.minimum(1,np.pad(limits,1,mode='edge')/radii)
        for _ in range(12):
            padded = np.pad(factors,1,mode='edge')
            factors = np.minimum(factors,(padded[:-2]+2*factors+padded[2:])/4)
        frames = [(p,w*f,n*f) for (p,w,n),f in zip(frames,factors)]
    def surface(time, around):
        center, across, normal = frames[round(time*steps)]
        angle = around*tau
        volume = 1+.017*cos(9*angle+time*4)+.009*sin(14*angle-time*5) if grooves else 1
        return center + (across*sin(angle)+normal*cos(angle))*volume
    obj = sheet(name, mat, steps, 64 if grooves else 16, surface)
    if spiral:
        obj.data.flip_normals()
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
    parting += sign*np.array([0,0,.02,.008,-.012,.018,.022,-.026,.009,.025,-.048,-.02,0])
    accents = {4:.34,6:.36 if sign>0 else .19,7:.22 if sign>0 else .6,9:.32}
    # Aim the whole left fan higher, keeping the surface ordered near its narrow tip.
    tie = Vector((.704,.438,.56) if sign>0 else (.655,.395,.675)).normalized()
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
            theta += (.022*sin(9*theta+3*t+sign)+.027*sign*sin(4*theta))*arc
            # In the back view the viewer's left lock lifts over the lower fan;
            # the right falls in a longer sweep. Keep both endpoints fixed.
            if sign>0:
                theta += (.16-.21*t)*exp(-((theta-1.55)/.55)**2)*arc
            else:
                theta += .04*exp(-((theta-1.58)/.42)**2)*arc
            # Travel over the ellipsoid to the bow. Arch at the crown, scoop under at the nape.
            root = Vector((0,sin(theta),-cos(theta)))
            x, back, z = root.slerp(tie,t*.974)
            bend = arc*(-.29*exp(-((theta-.48)/.63)**2)+.24*exp(-((theta-2.02)/.67)**2))
            back, z = back*cos(bend)-z*sin(bend), z*cos(bend)+back*sin(bend)
            ridge = sin(pi*u)**.52
            fullness = (.011+.012*arc)*(.85+.32*cos(phase))
            root_dip = exp(-(x/.06)**2)
            crown = exp(-((theta+.26)/.47)**2)*(1-t)**2
            radius = 1.015+fullness*ridge*(1+.42*(u-.5))*(1-root_dip)-.009*root_dip-.03*t**8-.07*crown
            # A few tapered subdivisions break up the large fans without detached tips.
            accent = accents.get(i,0)
            split = u-(.74-.29*sin(pi*t)+.25*cos(pi*t+phase))
            lift = accent*arc*exp(-((split-.14)/.14)**2)
            radius += .014*lift
            # Roll a narrow lip over the shadow of the broad lock, fading out at the tie.
            overlap = arc**1.4 if sign>0 and i==6 else 0
            radius += .019*overlap*ridge*exp(-((u-.81)/.2)**2)
            seam = (3.7*sin(2.1*theta-.7)+.6*sin(8*theta))*(1-t)**4
            pos = seam+sign*(138*x*radius-.38*(1-t)**6)
            depth = -10-137*back*radius
            down = 178+126*z*radius-12*exp(-(x/.14)**2-((theta-pi)/.54)**2)
            down += 3*sign*arc*exp(-((theta-2.7)/.5)**2)
            points.append((pos,depth,down))

            # Pigment follows each lock rather than a horizontal ring around the head.
            fiber = u+.033*sin(5*t+phase)*sin(pi*u)
            grain = .054*sin(19*fiber+phase)+.065*sin(41*fiber)+.044*sin(73*fiber+phase)
            value = (.43+.58*ridge+grain+.063*sin(phase))*(1-.45*exp(-(x/.043)**2))
            value *= 1-.09*exp(-((down-266)/52)**2)
            value += .14*lift-.48*accent*arc*exp(-(split/.072)**2)
            value += .19*overlap*exp(-((u-.83)/.12)**2)
            if sign>0 and i==7:
                value *= 1-.39*arc*exp(-(u/.21)**2)
            # Reserve the bright highlight for the contour and break the inner
            # glint across fibers instead of striping every lock equally.
            side = exp(-((x-.78)/.25)**2-((down-140)/84)**2)
            value *= 1-.4*side
            crest = 156-61*x+4*sin(phase)+3*sin(17*fiber)
            shine = exp(-((down-crest)/17)**2)*ridge*min(1,6*x)*(.78+.22*sin(38*fiber))
            shine *= 1-.65*side
            shine += .64*exp(-(x/.013)**2-((theta-.78)/.47)**2)
            colors.append((.107*value+.105*shine,.044*value+.058*shine,.037*value+.052*shine,1))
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
        for offset, ink, size in ((.06,strand,.53),(.34,fine,.14 if i<7 else .07),(.8,strand,.24)):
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
    curl([(52,-41,71,1),(96,-76,109,9),(114,-98,164,11),(111,-101,212,9),(96,-87,249,6),(85,-66,272,.3)],roots,.54)
    curl([(81,-40,89,1),(117,-62,129,5),(143,-52,175,5),(135,-67,216,10),(113,-83,243,10),(89,-73,266,.4)],roots,.63)
    curl([(82,-62,96,.2),(118,-75,137,1.7),(154,-55,179+6*sign,2.1),(151,-59,211,1.4),(129,-77,235,.2)],light)
    curl([(14,-37,294,.2),(32,-32,302+sign,.55),(54,-37,299+sign,.5),(75,-50,286,.2)],hair)
    if sign<0:
        curl([(75,-43,280,2),(56,-46,297,3),(49,-51,311,2),(54,-51,322,.2)],hair)
    curl([(99,-56,232,6),(104,-51,259,21),(109,-44,289,21),(120,-49,319,25),(139,-56,345,15)],roots,1.12)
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
    curl([(120,42,133,2),(145,24,153,4),(156,13,185,2.5),(148,22,204,1),(132,25,211,.15)],light)
    curl([(97,44,108,2),(137,27,157,4),(143,32,191,2),(131,43,204,.2)],light)
    curl([(86,58,182,3),(85,61,222,7),(76,63,252,5),(64,61,266,2),(53,57,263,.15)],hair)

    # Turn the spiral plane diagonally so the opening reads in profile as well as head-on.
    def ponytail(points, shade=hair, ratio=.8):
        controls = []
        for x, back, down, radius in points:
            t = max(0,(down-310)/200)
            controls.append((sign*x+6*t*sin(6*t),-back+5*sign*t,down+8*sign*t*t,radius))
        lock('卷发 · 马尾',shade,controls,ratio,True,(sign,1,0),spiral=True)

    ponytail([(112,43,277,14),(131,63,317,28),(155,88,350,34),(150,98,383,35),
              (123,76,418,31),(125,60,447,27),(153,76,465,23),(184,107,462,18),
              (199,130,442,14),(191,135,422,13),(171,119,416,11),(152,96,430,8),(139,82,451,.3)])
    ponytail([(109,26,286,9),(126,32,321,20),(146,45,360,24),(135,49,389,21),
              (111,46,428,16),(127,46,455,12),(158,66,469,6),(184,102,462,.3)],light,.64)
    ponytail([(110,63,284,10),(139,94,321,21),(163,120,357,24),(159,119,386,24),
              (134,87,416,20),(126,72,443,17),(146,95,461,11),(180,111,466,.3)])
    ponytail([(126,48,307,7),(173,74,339,19),(188,94,366,19),(176,102,393,16),
              (145,70,417,14),(138,57,438,10),(157,74,454,6),(183,111,458,.3)],light,.68)
    # A tighter undercurl drops below the broad sweep and tapers back into it.
    ponytail([(118,78,404,8),(105,65,434,13),(119,74,461,16),(154,109,473,14),
              (177,121,489,11),(170,102,506,12),(146,76,510,11),(126,64,500,8),
              (124,66,481,5),(143,91,472,.2)],hair,.9)
    ponytail([(106,62,432,5),(119,53,459,9),(155,92,474,8),(180,112,493,6),
              (176,101,507,4),(154,80,519,2),(141,77,513,.2)],light)
    ponytail([(119,68,298,3),(161,123,335,9),(179,145,365,9),(164,141,391,7),
              (130,107,416,4),(123,90,440,.2)],light)
    ponytail([(126,47,313,4),(185,96,334,7),(215,145,361,5),(213,163,389,4),
              (193,150,407,2),(170,111,406,.2)],light)
    ponytail([(145,77,326,2),(200,129,345,3),(229,164,374,2),(211,148,396,.2)],fine)
    ponytail([(161,89,377,4),(185,113,403,9),(206,128,427,9),(200,119,451,7),
              (180,100,463,4),(160,89,458,.2)],light)
    ponytail([(157,95,386,5),(176,128,409,10),(188,149,430,8),(180,141,453,5),
              (154,111,469,2),(140,94,456,.2)],hair)
    ponytail([(110,41,302,5),(142,37,330,10),(174,54,355,12),(179,72,376,9),
              (158,74,402,6),(138,61,418,.3)],hair)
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
    faces = [(0,index+1,(index+1)%10+1) for index in range(10)]
    obj = mesh('星芒',gold,points,faces if facing<0 else [f[::-1] for f in faces],False)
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
    side = 0 if long else (1 if center[0]>0 else -1)
    tilt = -.215*side
    def local(horizontal, front, down):
        x = horizontal*cos(tilt)-down*sin(tilt)
        return Vector(center)+scale*Vector((x,front*facing,
                                            down*cos(tilt)+horizontal*sin(tilt)))
    for sign in (-1,1):
        outer = sign == side
        def loop(time, around):
            angle = tau*around
            if not long:
                y = sin(angle)
                if outer:
                    # A single continuous loop from the front/back pleat to the side pinch.
                    a = time*pi/2
                    t = sin(pi*time)
                    fold = -cos(2*pi*(y-.18*t))*sin(pi*t)*4
                    r = (6+7*t+fold)*cos(angle)-3*t*y
                    return Vector((side*(111+(44+14*t*t+r)*sin(a)), -54+facing*(62+r)*cos(a),
                                   289+(9+16*t**.8)*y-(11-6*facing)*t+2*t*y*y))
                flare = sin(pi*time)**.7
                fold = -cos(2*pi*(y-.09*time))*flare*(1-time)
                return local(sign*(3+51*time+5*flare+5*cos(angle)*time-7*y*y*time**3),
                             (5+10*time+5*flare+7*fold-6*time**4)*cos(angle)-4*time**3*y,
                             (9+17*sin(time*2.18))*y-3*time+1.6*fold)
            width = 8+20*sin(time*2.13)
            fold = sin(2.25*pi*sin(angle)+.48*sign+.6*time)
            pinch = (1-time)**.7*sin(pi*time)**.55
            return local(sign*(3+48*time+4*sin(pi*time)+4*cos(angle)*time-5*time**3*sin(angle)**2),
                         (5+9*time+6*fold*pinch)*cos(angle),
                         width*sin(angle)-(6+sign)*time+2*fold*pinch)
        name = '缎带 · 蝶翼 · 环绕' if outer else '缎带 · 蝶翼'
        wing = sheet(name,pink,52 if outer else 26,48,loop,True,1.4)
        if sign*facing>0:
            wing.data.flip_normals()
        if outer:
            continue
        stroke('滚边',lining,[loop(1,index/64) for index in range(64)],.85,True)
        def tail(time, across):
            offset = across*2-1
            drape = sin(pi*time)*long
            drop = 98 if long else 49
            lift = 0 if long else 10*time**2
            return local(sign*(8+(40 if long else 21)*time+offset*(10+time*16)+5*drape),
                         -2+time*(83 if long else 4)+(4+3*drape)*sin(offset*4+time*2)-6*offset*time*long+8*drape+lift,
                         7+drop*time-(17*offset+5*long*(1-offset**2))*time**3)
        sheet('缎带 · 垂尾',pink,24,24,tail,False,1.6)
        for edge in (0,1):
            stroke('绸边',lining,[tail(index/32,edge) for index in range(33)],.9)
        stroke('绸边',lining,[tail(1,index/32) for index in range(33)],.9)
    def knot(time, around):
        x = 2*time-1
        roll = 1-.22*x**6+.06*cos(2*pi*x)
        return local(10*x,1+13*roll*cos(tau*around),-facing*13*roll*sin(tau*around))
    gem('结心内衬',rose,center,(10*scale,10*scale,10*scale))
    sheet('蝴蝶结心',pink,24,40,knot,True,1)


section('03 · 樱花冠与发带')
def crown(x):
    return Vector((x,31-.0043*x*x,53+.0037*x*x))


def crown_flower(center, radius, mat, main=False):
    # One solid blossom with a setting on either face of the hairband.
    turn = Matrix.Rotation(-center.x*.009,3,'Z')
    for index in range(5):
        angle = index*tau/5
        outward = turn @ Vector((sin(angle),0,-cos(angle)))
        across = turn @ Vector((cos(angle),0,sin(angle)))
        normal = turn @ Vector((0,1,0))
        def petal(time, around):
            a = tau*around
            width = sin(pi*time)**.61*(.26+.22*time)
            span = width*sin(a)
            length = time-.115*time**3*exp(-(span/.09)**2)
            relief = .64*width*cos(a)*(.78+.22*sin(a)**2)
            return center+radius*(outward*length-across*span+normal*relief)
        blossom = sheet('八重樱 · 花瓣',mat,20,24,petal)
        # Collapse the two pole rings after painting the regular grid.
        bm = bmesh.new()
        bm.from_mesh(blossom.data)
        bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-6)
        bm.to_mesh(blossom.data)
        bm.free()
        if main:
            edge = [petal(t,.25) for t in np.linspace(0,1,32,endpoint=False)]
            edge += [petal(t,.75) for t in np.linspace(1,0,32,endpoint=False)]
            stroke('花瓣金边',gold,edge,.74,True)
    gem('花蕊',gold,center,(radius*.21,)*3)
    if main:
        for facing in (-1,1):
            star(center+Vector((0,facing*7,0)),14,facing)


stroke('金冠',gold,[crown(x) for x in np.linspace(-90,90,90)],3.5)
crown_flower(Vector((0,31,34)),33,petal_white,True)
for sign in (-1,1):
    for facing in (-1,1):
        bow((sign*111,-54+facing*62,289),.98,facing)
    def side_knot(time, around):
        x = 2*time-1
        r = 13*(1-.22*x**6+.06*cos(2*pi*x))
        return (sign*(154+r*cos(tau*around)),-54-12*x,289-sign*r*sin(tau*around)-2*x)
    sheet('蝴蝶结心',pink,24,40,side_knot,True,1)
    def side_tail(t, across):
        u = 2*across-1
        return (sign*(154+11*t+4*sin(4*u+t)), -54+22*t+(8+9*t)*u,
                295+42*t-12*u*t**3)
    sheet('缎带 · 垂尾',pink,24,24,side_tail,False,1.6)
    stroke('绸边',lining,[side_tail(1,i/32) for i in range(33)],.85)
    lathe('束发绸带',rose,[(282,32,55,sign*120,-54),(286,36,60,sign*120,-54),
                           (292,36,60,sign*120,-54),(296,32,55,sign*120,-54)])
    for x in (22,30,41,60,78,86):
        gem('珍珠',cream,crown(sign*x),(4,4,4))
    for x, size, color in ((34,9,lining),(50,13,petal_white),(67,10,lining),(81,8,petal_white)):
        crown_flower(crown(sign*x)-Vector((0,0,size*.65)),size,color)
    for x, length in ((26,26),(53,21),(73,17)):
        base = crown(sign*x)
        lock('金叶',gold,[(*base,1),(*(base+Vector((sign*7,0,-length*.6))),6),
                          (*(base+Vector((sign*16,0,-length))),.2)],.44)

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
