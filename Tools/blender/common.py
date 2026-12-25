"""MSRPG 건물 생성 공통 부품. 단위 m, Z가 위, 정면은 -Y."""
import bpy, math
from mathutils import Vector

def srgb(h):
    def lin(c): return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    h = h.lstrip('#')
    return tuple(lin(int(h[i:i+2], 16) / 255) for i in (0, 2, 4)) + (1.0,)

_mats = {}
def mat(name, hexcolor=None, rough=0.85, metal=0.0):
    if name not in _mats:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = srgb(hexcolor)
        b.inputs['Roughness'].default_value = rough
        b.inputs['Metallic'].default_value = metal
        m.diffuse_color = srgb(hexcolor)
        _mats[name] = m
    return _mats[name]

def obj(name, verts, faces, material, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    me.materials.append(material)
    for p in me.polygons: p.use_smooth = smooth
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return o

def box(name, center, size, material, bevel=0.0):
    x, y, z = center; a, b, c = (s / 2 for s in size)
    v = [(x-a,y-b,z-c),(x+a,y-b,z-c),(x+a,y+b,z-c),(x-a,y+b,z-c),
         (x-a,y-b,z+c),(x+a,y-b,z+c),(x+a,y+b,z+c),(x-a,y+b,z+c)]
    f = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    o = obj(name, v, f, material)
    if bevel:
        md = o.modifiers.new('bevel', 'BEVEL'); md.width = bevel; md.segments = 1
    return o

def lathe(name, center, profile, material, seg=16, smooth=True):
    """profile = [(반지름, 높이), ...] 를 Z축으로 회전."""
    x, y, z = center; v = []; f = []
    for r, h in profile:
        for i in range(seg):
            t = 2 * math.pi * i / seg
            v.append((x + r * math.cos(t), y + r * math.sin(t), z + h))
    for j in range(len(profile) - 1):
        for i in range(seg):
            a = j * seg + i; b = j * seg + (i + 1) % seg
            f.append((a, b, b + seg, a + seg))
    f.append(tuple(range(seg - 1, -1, -1)))
    f.append(tuple(range((len(profile) - 1) * seg, len(profile) * seg)))
    return obj(name, v, f, material, smooth)

def tube(name, points, radius, material, seg=6):
    """점들을 잇는 관(지붕 기와골·용마루·덩굴)."""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = radius; cu.bevel_resolution = 1; cu.use_fill_caps = True
    s = cu.splines.new('POLY'); s.points.add(len(points) - 1)
    for i, p in enumerate(points): s.points[i].co = (*p, 1)
    cu.materials.append(material)
    o = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(o)
    return o

def curved_roof(name, z, half_w, half_d, top_w, top_d, height, lift, tile, under, ridge, ribs=14):
    """처마가 오목하게 휘고 네 귀가 들리는 기와지붕."""
    NU, NV = 20, 9
    def point(side, u, v):
        k = v
        hw = half_w + (top_w - half_w) * k
        hd = half_d + (top_d - half_d) * k
        s = 2 * u - 1
        h = z + height * (v ** 1.7) + lift * (abs(s) ** 3.5) * ((1 - v) ** 2)
        flare = 1 + 0.06 * (abs(s) ** 4) * (1 - v)
        if side == 0: return (s * hw * flare, -hd * flare, h)
        if side == 1: return (hw * flare, s * hd * flare, h)
        if side == 2: return (-s * hw * flare, hd * flare, h)
        return (-hw * flare, -s * hd * flare, h)
    for side in range(4):
        v = [point(side, i / NU, j / NV) for j in range(NV + 1) for i in range(NU + 1)]
        f = []
        for j in range(NV):
            for i in range(NU):
                a = j * (NU + 1) + i
                f.append((a, a + 1, a + NU + 2, a + NU + 1))
        o = obj(f'{name}_{side}', v, f, tile)
        md = o.modifiers.new('thick', 'SOLIDIFY'); md.thickness = 0.12; md.offset = -1
        md.material_offset = 1; md.material_offset_rim = 1
        o.data.materials.append(under)
        # 기와골
        for r in range(1, ribs):
            u = r / ribs
            tube(f'{name}_rib', [Vector(point(side, u, j / NV)) + Vector((0, 0, 0.035)) for j in range(NV + 1)], 0.055, tile)
        # 처마 끝선과 귀마루
        tube(f'{name}_eave', [point(side, i / NU, 0) for i in range(NU + 1)], 0.09, ridge)
        tube(f'{name}_hip', [Vector(point(side, 0, j / NV)) + Vector((0, 0, 0.09)) for j in range(NV + 1)], 0.13, ridge)
        c = Vector(point(side, 0, 0))
        out = Vector((c.x, c.y, 0)).normalized()
        tube(f'{name}_tip', [c + Vector((0,0,0.09)), c + out * 0.3 + Vector((0,0,0.28)), c + out * 0.36 + Vector((0,0,0.55))], 0.08, ridge)
    top = [(-top_w,-top_d),(top_w,-top_d),(top_w,top_d),(-top_w,top_d),(-top_w,-top_d)]
    tube(f'{name}_ridge', [(x, y, z + height + 0.06) for x, y in top], 0.15, ridge)
    obj(f'{name}_cap', [(x, y, z + height) for x, y in top[:4]], [(0,1,2,3)], tile)


def export_and_render(model_name, fbx, shots, views, lens=55, ground='#7FA65A', night=False, after_export=None):
    """장면 전체를 하나로 합쳐 FBX로 내보내고 미리보기 PNG를 그린다. views = [(이름, 카메라 위치, 바라볼 곳)]"""
    import os
    os.makedirs(os.path.dirname(fbx), exist_ok=True); os.makedirs(shots, exist_ok=True)
    sc = bpy.context.scene
    for o in sc.objects: o.select_set(True)
    bpy.context.view_layer.objects.active = next(o for o in sc.objects if o.type == 'MESH')
    bpy.ops.object.convert(target='MESH')          # 곡선·글자·수정자를 실제 면으로
    bpy.ops.object.join()
    model = bpy.context.view_layer.objects.active; model.name = model_name
    sc.cursor.location = (0, 0, 0); bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    model.data.calc_loop_triangles()
    print('TRIANGLES', len(model.data.loop_triangles), 'SIZE', tuple(round(d, 1) for d in model.dimensions))
    bpy.ops.export_scene.fbx(filepath=fbx, use_selection=True, apply_scale_options='FBX_SCALE_ALL',
                             axis_forward='-Z', axis_up='Y', bake_space_transform=True, mesh_smooth_type='FACE')
    if after_export: after_export()                # 미리보기에만 보이는 것(FBX에는 안 들어감)
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
    sun.data.energy = 3.0; sun.data.color = (1.0, 0.95, 0.86); sun.data.angle = 0.03
    sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = srgb('#AFCFF0'); bg.inputs['Strength'].default_value = 0.85
    if night:                                     # 어두운 밤하늘 + 약한 달빛
        sun.data.energy = 0.45; sun.data.color = (0.45, 0.55, 1.0)
        bg.inputs['Color'].default_value = srgb('#0B0E22'); bg.inputs['Strength'].default_value = 0.9
    if night == 'dusk':                           # 남색 저녁 하늘: 색이 읽히는 정도의 빛
        sun.data.energy = 1.5; sun.data.color = (0.75, 0.8, 1.0)
        bg.inputs['Color'].default_value = srgb('#2C3766'); bg.inputs['Strength'].default_value = 1.0
    if night == 'storm':                          # 먹구름 낀 낮 하늘
        sun.data.energy = 2.4; sun.data.color = (0.92, 0.94, 0.97)
        bg.inputs['Color'].default_value = srgb('#6E7580'); bg.inputs['Strength'].default_value = 1.1
    if ground: box('ground', (0, 0, -0.06), (400, 400, 0.1), mat('Ground', ground))
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.lens = lens
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 20; sc.cycles.use_denoising = True
    sc.view_settings.view_transform = 'Standard'
    sc.render.resolution_x, sc.render.resolution_y = 900, 900
    if night:                                     # 네온이 번지는 효과(미리보기 전용)
        tree = bpy.data.node_groups.new('bloom', 'CompositorNodeTree'); sc.compositing_node_group = tree
        tree.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
        layers = tree.nodes.new('CompositorNodeRLayers'); glare = tree.nodes.new('CompositorNodeGlare'); out = tree.nodes.new('NodeGroupOutput')
        glare.inputs['Type'].default_value = 'Bloom'; glare.inputs['Threshold'].default_value = 0.6
        glare.inputs['Strength'].default_value = 0.8; glare.inputs['Size'].default_value = 0.5
        tree.links.new(layers.outputs['Image'], glare.inputs['Image']); tree.links.new(glare.outputs['Image'], out.inputs['Image'])
    for name, pos, look, *wide in views:           # 4번째 값을 주면 그 화면만 다른 렌즈
        cam.data.lens = wide[0] if wide else lens
        cam.location = pos
        cam.rotation_euler = (Vector(look) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(shots, name + '.png')
        bpy.ops.render.render(write_still=True)
