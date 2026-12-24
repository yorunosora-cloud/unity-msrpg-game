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
