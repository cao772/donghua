"""Build the bedside speech aid, its switch and the rainy hospital window in Blender.

Run Blender in background with --factory-startup --python window.py. Dimensions are
in set units. GLB uses Y up, with the front of the aid facing the positive Z axis.
"""
from collections import defaultdict
from math import pi, sin, cos, radians
from pathlib import Path
from random import Random

import bpy
import numpy as np
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parent
TAU = pi * 2
rng = Random(72)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
parts = defaultdict(lambda: [[], [], []])


def rgb(value):
    return tuple(((n / 255 + .055) / 1.055) ** 2.4 if n > 10 else n / 3294.6
                 for n in bytes.fromhex(value))


def surface(name, color, metal=0, rough=.45, emission=0, opacity=1):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    mat.diffuse_color = (*rgb(color), opacity)
    bsdf.inputs['Base Color'].default_value = mat.diffuse_color
    bsdf.inputs['Metallic'].default_value = metal
    bsdf.inputs['Roughness'].default_value = rough
    if emission:
        bsdf.inputs['Emission Color'].default_value = (*rgb(color), 1)
        bsdf.inputs['Emission Strength'].default_value = emission
    if opacity < 1:
        bsdf.inputs['Alpha'].default_value = opacity
        mat.surface_render_method = 'BLENDED'
    return mat


ivory = surface('Warm vitreous enamel', 'e1d5bd', .12, .34)
light = surface('Polished ivory edge', 'f6eacf', .08, .28)
rubber = surface('Vulcanized rubber', '252526', .04, .68)
slate = surface('Blue graphite', '344145', .40, .41)
grille = surface('Anodised speaker grille', '435052', .55, .38)
hole = surface('Recess', '0c1315', 0, .84)
brass = surface('Worn brass', 'd3a45b', .69, .30)
bronze = surface('Oxidized brass', '88653f', .61, .38)
steel = surface('Machined nickel', 'afb3ac', .72, .33)
signal = surface('SignalLight', 'ffb550', .12, .29, 1.8)
key = surface('Cinnabar lacquer', 'd9441b', .15, .33)
lip = surface('Oxide red', '8c2816', .16, .39)
paint = surface('Cream inlay', 'fff2d2', .12, .38)
wire = surface('Woven sheath', '394343', .02, .80)
wood = surface('Oiled chestnut', '87563b', .03, .55)
grain = surface('Chestnut grain', 'ffffff', 0, .60)
wall = surface('Window paint', '727873', .24, .43)
trim = surface('Muted trim', 'b2b19f', .05, .52)
vase = surface('Blue-green stoneware', '38666a', .10, .32)
glaze = surface('Oxide glaze', '72a4a2', .13, .21)
leaf = surface('Eucalyptus', '507861', 0, .69)
stem = surface('Willow', '667b4b', 0, .61)
petal = surface('Porcelain daisy petals', 'fff4d9', 0, .57)
ochre = surface('Pollen', 'dda736', .03, .62)
glass = surface('Sea glass', '98c3c5', .04, .13, 0, .19)
rim = surface('Glass edges', 'c8e2dd', .16, .15, 0, .42)
water = surface('Rainwater', '60949b', 0, .17, 0, .29)
paper = surface('Cotton paper', 'ddd0ab', 0, .9)
binding = surface('Canvas cover', '545f59', .02, .75)
ink = surface('Pencil', '56666c', 0, .77)
curtain = surface('Linen', 'aaa998', 0, .87)


def rings(group, mat, rows, capped=True, smooth=True):
    verts, faces, flags = parts[group, mat]
    base, n = len(verts), len(rows[0])
    for row in rows:
        verts.extend(row)
    for j in range(len(rows)-1):
        off = base + n*j
        for i in range(n):
            a, b = off+i, off+(i+1) % n
            faces.append((a, b, b+n, a+n))
            flags.append(smooth)
    if capped:
        faces.extend([tuple(range(base+n-1, base-1, -1)), tuple(range(len(verts)-n, len(verts)))])
        flags.extend([False, False])


def basis(normal):
    return Vector((0, 0, 1)).rotation_difference(Vector(normal).normalized()).to_matrix()


def lathe(group, mat, pos, profile, n=48, normal=(0, 0, 1), closed=False):
    p = Vector(pos)
    rotate = basis(normal)
    unit = [(cos(i*TAU/n), sin(i*TAU/n)) for i in range(n)]
    rows = [[p+rotate @ Vector((r*x, r*y, h)) for x, y in unit] for r, h in profile]
    rings(group, mat, rows + rows[:1] if closed else rows, not closed)


def disc(group, mat, pos, radius, height, edge=0, n=48, normal=(0, 0, 1)):
    h = height*.5
    e = min(edge, radius*.48, h*.99)
    profile = [(radius, -h), (radius, h)]
    if e:
        profile = [(radius-e, -h), (radius-.3*e, -h+.3*e), (radius, -h+e),
                   (radius, h-e), (radius-.3*e, h-.3*e), (radius-e, h)]
    lathe(group, mat, pos, profile, n, normal)


def hoop(group, mat, pos, radius, thickness, normal=(0,0,1), n=64):
    profile = [(radius+thickness*cos(i*TAU/8), thickness*sin(i*TAU/8)) for i in range(8)]
    lathe(group, mat, pos, profile, n, normal, True)


def rect(group, mat, pos, dims, radius, edge=.002, turn=0, steps=7, tilt=None):
    w, d, h = (dim*.5 for dim in dims)
    radius = min(radius, w*.999, d*.999)
    e = min(edge, radius*.96, h*.98)
    levels = [(0, -h), (0, h)] if e < .0001 else [
        (e, -h), (.293*e, -h+.293*e), (0, -h+e),
        (0, h-e), (.293*e, h-.293*e), (e, h)]
    rows = []
    transform = tilt if tilt is not None else Matrix.Rotation(turn, 3, 'Z')
    for inset, z in levels:
        row = []
        for quadrant, (sx, sy) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
            for i in range(steps+1):
                a = (quadrant + i/steps)*pi*.5
                row.append(Vector(pos)+transform @ Vector((sx*(w-radius) + (radius-inset)*cos(a),
                                                           sy*(d-radius) + (radius-inset)*sin(a), z)))
        rows.append(row)
    rings(group, mat, rows)


def tube(group, mat, path, radius, n=8):
    samples = [Vector(p) for p in path]
    rows = []
    last = None
    for i, p in enumerate(samples):
        along = (samples[min(i+1, len(samples)-1)] - samples[max(i-1, 0)]).normalized()
        if last is None:
            last = along.orthogonal().normalized()
        v = along.cross(last).normalized()
        last = v.cross(along)
        rows.append([p + radius*(cos(TAU*k/n)*last + sin(TAU*k/n)*v) for k in range(n)])
    rings(group, mat, rows)


def cable(group, mat, knots, radius, n=10):
    p = [Vector(k) for k in knots]
    p = [p[0]] + p + [p[-1]]
    pts = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for j in range(10):
            u = j*.1
            pts.append(b+.5*u*((c-a)+u*((2*a-5*b+4*c-d)+u*(3*b-3*c+d-a))))
    tube(group, mat, pts+[p[-1]], radius, n)


def screw(x, y, z, r=.024):
    disc('Housing', bronze, (x,y,z),r*1.27,.003,.001,20)
    disc('Housing', steel, (x,y,z+.003),r,.007,.002,20)
    rect('Housing', hole, (x,y,z+.007),(r*1.5,r*.22,.001),.002,0,rng.random()*pi,2)


def speech_aid():
    group = 'Housing'
    for x in (-.81, .81):
        for y in (-.49, .49):
            disc(group,rubber,(x,y,.047),.094,.094,.016,28)
            disc(group,bronze,(x,y,.082),.10,.022,.003,28)
    rect(group,rubber,(0,0,.121),(1.95,1.328,.11),.21,.035)
    rect(group,ivory,(0,0,.207),(2.115,1.475,.207),.252,.06)
    rect(group,bronze,(0,0,.299),(2.121,1.478,.025),.255,.006)
    rect(group,rubber,(0,0,.318),(2.099,1.46,.04),.25,.005)
    rect(group,ivory,(0,0,.434),(2.14,1.49,.224),.26,.074,steps=12)
    rect(group,light,(0,0,.541),(1.992,1.344,.017),.192,.008)
    # Recessed, individually bevelled speaker perforations in a staggered lattice.
    cx, cy = -.54, .055
    for m,w,d,z,r in [(rubber,.73,1.016,.55,.169),(brass,.712,.998,.557,.165),
                      (grille,.68,.965,.567,.152)]:
        rect(group,m,(cx,cy,z),(w,d,.017),r,.006,steps=11)
    for j in range(-8,9):
        for i in range(-5,6):
            dx, dy = (i+.5*(j%2))*.055, j*.0485
            if max(0.,abs(dx)-.181)**2 + max(0.,abs(dy)-.295)**2 < .116**2:
                x,y = cx+dx, cy+dy
                lathe(group,slate,(x,y,.5755),[(.0205,.0001),(.0176,.002),(.014,.0006)],10,closed=True)
                disc(group,hole,(x,y,.5760),.0148,.0009,0,10)
    for x in (-.87,.87):
        for y in (-.568,.568):
            screw(x,y,.551)
    # The travel of the large switch is independent of its brass bezel and seal.
    bx, by = .43,-.04
    for m,r,h,z in [(rubber,.505,.017,.552),(bronze,.49,.028,.563),
                    (brass,.474,.030,.573),(rubber,.443,.024,.587),(hole,.411,.015,.594)]:
        disc(group,m,(bx,by,z),r,h,.006,84)
    hoop(group,light,(bx,by,.587),.458,.0038,n=90)
    for i in range(27):
        a = radians(30 + 120*i/26)
        p = (bx+.46*cos(a),by+.46*sin(a),.5895)
        rect(group,bronze,p,(.019 if i%5==3 else .011,.003,.0015),.001,0,a,1)
    lathe('SpeakKey',lip,(bx,by,0),[(.355,.519),(.38,.547),(.389,.634),(.386,.65),(.365,.666)],84)
    lathe('SpeakKey',key,(bx,by,0),[(.39,.628),(.398,.639),(.398,.662),(.393,.679),
          (.376,.694),(.34,.702),(.25,.708),(.125,.713),(.03,.714)],96)
    # Inlaid waveform marking. The convex shell calls for different baselines.
    for i, height in enumerate([.045,.098,.179,.11,.24,.146,.075]):
        delta = (i-3)*.041
        z = .715 - .085*delta**2
        rect('SpeakKey',paint,(bx+delta,by,z),(.018,height,.004),.009,.001,steps=4)
    # Frequency readout, fluted gain control, and a series of slit vents.
    rect(group,rubber,(.361,.527,.555),(.58,.083,.016),.041,.005)
    for i in range(12):
        mat = signal if i < 7 else slate
        rect(group,mat,(.138+i*.041,.527,.566),(.024,.043,.007),.007,.003,steps=3)
    for i in range(7):
        rect(group,bronze,(-.64 + i*.044,-.538,.55),(.023,.043 if i!=3 else .077,.003),.01,.001,steps=3)
    face = Matrix.Rotation(pi/2, 3, 'X')
    rect(group,bronze,(-.525,-.744,.415),(.51,.113,.012),.04,.005,tilt=face)
    rect(group,slate,(-.525,-.751,.415),(.483,.088,.011),.03,.004,tilt=face)
    for i in range(9):
        rect(group,signal if i<4 else hole,(-.694+.042*i,-.758,.415),(.022,.031,.004),
             .006,.001,steps=2,tilt=face)
    for j in range(14):
        rect(group,rubber,(-.13+.043*j,-.741,.195),(.024,.072,.006),.012,.002,steps=3,tilt=face)
    forward = (0,-1,0)
    for m,r,y,d in [(rubber,.101,-.743,.019),(brass,.087,-.779,.068),(slate,.072,-.817,.012)]:
        disc(group,m,(.677,y,.412),r,d,.004,40,forward)
    for i in range(26):
        a = TAU*i/26
        disc(group,bronze,(.677+.086*cos(a),-.781,.412+.086*sin(a)),.0042,.05,0,6,forward)
    rect(group,ivory,(.686,-.824,.451),(.009,.045,.004),.003,.001,tilt=face)
    for i in range(8):
        rect(group,hole,(1.07,-.346+i*.081,.425),(.003,.034,.085),.001,.001,steps=2)
    # Detachable DIN lead and its flexible anti-kink boot.
    for m,y,r,d in [(rubber,.741,.128,.026),(steel,.79,.088,.095),(bronze,.88,.1,.095),
                    (wire,.989,.085,.135)]:
        disc('Plug',m,(-.55,y,.341),r,d,.008,32,(0,1,0))
    for j in range(6):
        disc('Plug',rubber,(-.55,1.06+.025*j,.341),.077-.006*j,.016,.004,20,(0,1,0))
    cable('Lead',wire,[(-.55,1.19,.341),(-.58,1.41,.315),(-.40,1.69,.139),
         (0,1.79,.039),(.82,1.53,.035),(1.36,1.66,.035),(1.55,2.23,.035),
         (1.63,2.41,-.068),(1.73,2.48,-.89)],.036,14)


def furnish():
    rect('Desk',wood,(0,.20,-.131),(8.4,4.4,.255),.113,.048)
    rect('Desk',grain,(0,.20,-.0031),(8.34,4.34,.006),.083,.002)
    for z, thickness, mat in [(-.19,.038,bronze),(-.264,.087,rubber)]:
        rect('Desk',mat,(0,.20,z),(8.33,4.34,thickness),.11,.012)
    # The centre of the window intentionally stays open for the animated weather.
    rect('Window',trim,(0,2.91,.052),(17,1.04,.154),.05,.022)
    for y,z,w,h,mat in [(2.84,.21,.19,.24,wall),(2.76,.285,.067,.13,trim),
                        (2.70,.184,.072,.041,bronze),(2.66,.147,.049,.026,ivory)]:
        rect('Window',mat,(0,y,z),(17,w,h),.014,.006)
    for x in (-6.21,-3.2,1.85,5.23):
        for mat,dx,y,w in [(wall,0,2.89,.198),(trim,-.015,2.774,.129),(bronze,.023,2.694,.021)]:
            rect('Window',mat,(x+dx,y,3.41),(w,.154,6.5),.009,.005)
    for side in (-1,1):
        for i in range(27):
            x = side*(3.14+i*.132)
            rect('Curtains',curtain,(x,2.62+.126*sin(i*1.15),3.24),(.206,.117,6.39),.057,.004,steps=4)
    p=(-1.78,.64,0)
    lathe('Vase',vase,p,[(.192,0),(.22,.026),(.255,.127),(.245,.446),(.218,.525),
             (.171,.62),(.109,.70),(.109,.841),(.12,.855),(.12,.866),(.09,.866),(.087,.779)],72)
    for z,r in [(.042,.225),(.51,.224),(.537,.209),(.862,.12)]:
        hoop('Vase',glaze,(*p[:2],z),r,.007)
    for idx,(dx,dy,z) in enumerate([(-.28,.02,1.427),(.19,-.031,1.545),(.034,.077,1.814),
                                       (.375,.156,1.291),(-.205,.194,1.669)]):
        center = Vector((p[0]+dx,p[1]+dy,z))
        a = Vector((p[0]+dx*.11,p[1]+dy*.11,.752))
        b = Vector((p[0]+dx*.15,p[1]+dy*.15,.956))
        cable('Bouquet',stem,[a,b,b.lerp(center,.65)+Vector((.036,0,.06)),center],.009)
        for sign in (-1,1):
            mid = b.lerp(center,rng.uniform(.12,.62))
            d = Vector((sign*.142,rng.uniform(-.1,.1),rng.uniform(.035,.14)))
            rows=[]
            for j in range(9):
                u = j/8
                q = mid+d*u+Vector((0,0,.034*sin(pi*u)))
                rows.append([q+Vector((0,.034*cos(k*TAU/6),.014*cos(k*TAU/6)+.006*sin(k*TAU/6)))
                             *max(.02,sin(pi*u)) for k in range(6)])
            rings('Bouquet',leaf,rows)
        normal = Vector((dx+.23,-.59,rng.uniform(.20,.83))).normalized()
        mtx = basis(normal)
        disc('Blossoms',ochre,center,.041,.056,.019,20,normal)
        for j in range(12):
            rot = mtx @ Matrix.Rotation(j*TAU/12,3,'Z')
            size = rng.uniform(.089,.14)
            rows = [[center+rot@Vector((.022+u*size,w*cos(TAU*k/6),h+.005*sin(TAU*k/6)))
                     for k in range(6)] for u,w,h in [(0,.01,0),(.55,.027,.011),(.88,.025,.026),(1,.008,.022)]]
            rings('Blossoms',petal,rows)
    # A tumbler rests on its own coaster, well clear of the equipment.
    cup=(1.82,1.02)
    disc('Tumbler',bronze,(*cup,.023),.39,.043,.016,72)
    disc('Tumbler',binding,(*cup,.043),.367,.014,.006,72)
    lathe('Tumbler',glass,(*cup,0),[(.224,.048),(.252,.069),(.259,.096),(.286,.805),
          (.28,.826),(.266,.827),(.261,.808),(.234,.157),(.213,.138)],64)
    for z,r in [(.089,.252),(.144,.253),(.825,.274)]:
        hoop('Tumbler',rim,(*cup,z),r,.009)
    lathe('Tumbler',water,(*cup,0),[(.227,.143),(.244,.486),(.245,.495),(.234,.49)],64)
    hoop('Tumbler',rim,(*cup,.493),.239,.004)
    # An old sketch of the sea and a brass-tipped drafting pencil on the notebook.
    def desk(u,v,z):
        return (1.98+u*cos(.24)-v*sin(.24),-.54+u*sin(.24)+v*cos(.24),z)
    for z,dims,m in [(.047,(1.17,1.54,.094),binding),(.122,(1.12,1.49,.125),paper),
                     (.185,(1.12,1.484,.006),paint)]:
        rect('Sketchbook',m,desk(0,0,z),dims,.026,.003,.24)
    for j in range(3):
        tube('Sketchbook',ink,[desk(-.408+k*.012,.05+.023*j+.012*sin(.48*k+j),.190) for k in range(59)],.003)
    for points in [[(-.3,.17),(.17,.17),(.075,.078),(-.184,.078),(-.3,.17)],
                   [(-.08,.17),(-.08,.55),(-.28,.22),(-.08,.22)],[(-.043,.2),(.125,.2),(-.043,.481),(-.043,.2)]]:
        tube('Sketchbook',ink,[desk(x,y,.19) for x,y in points],.005)
    direction = Vector((.88,-.475,0)).normalized()
    pos = Vector(desk(.04,-.332,.232))
    for u,l,r,mat in [(0,1.11,.043,slate),(-.556,.059,.044,brass),(.526,.038,.045,brass)]:
        disc('Pencil',mat,pos+u*direction,r,l,.003,16,direction)
    lathe('Pencil',brass,pos,[(.043,.554),(.013,.682)],16,direction)


def bake_tabletop():
    # A unique UV veneer includes broad ambient occlusion under the immobile props.
    w,h=1536,768
    y,x=np.mgrid[-1.97:2.37:complex(h),-4.17:4.17:complex(w)]
    random=np.random.default_rng(890)
    line=y+.012*np.sin(x*2.2+y*6.)+.0034*np.cos(x*6.+y*13.)
    field=.036*np.sin(line*93.)+.034*np.sin(line*181.+np.sin(line*19.)*5)
    field+=.044*random.normal(size=(h,w))+.022*random.normal(size=(h,1))
    tone=1+field+.09*np.cos(line*9.7)
    for k in range(7):
        tone*=1-.52*np.exp(-((y+1.78-k*.693)/.005)**2)
    for cx,cy,rx,ry,power in [(0,0,1.25,.93,4),(-1.78,.64,.35,.34,2),(1.82,1.02,.49,.49,2)]:
        tone*=1-.62*np.exp(-(abs((x-cx)/rx)**power+abs((y-cy)/ry)**power))
    u=(x-1.98)*cos(.24)+(y+.54)*sin(.24)
    v=(y+.54)*cos(.24)-(x-1.98)*sin(.24)
    tone*=1-.52*np.exp(-((u/.65)**12+(v/.83)**12))
    pixels=np.ones((h,w,4),dtype=np.float32)
    pixels[:,:,:3]=np.clip(tone[:,:,None]*[.577,.36,.219],0,1)
    image=bpy.data.images.new('Baked chestnut',width=w,height=h,alpha=False)
    image.pixels.foreach_set(pixels.ravel())
    image.update()
    image.pack()
    tree=grain.node_tree
    node=tree.nodes.new('ShaderNodeTexImage')
    node.image=image
    tree.links.new(node.outputs['Color'],tree.nodes.get('Principled BSDF').inputs['Base Color'])


def make_scene():
    speech_aid()
    furnish()
    bake_tabletop()
    key_rig = bpy.data.objects.new('SpeakKey',None)
    scene.collection.objects.link(key_rig)
    key_rig.location = (.43,-.04,.616)
    for (group,mat),(verts,faces,smooth) in parts.items():
        mesh=bpy.data.meshes.new(group+' '+mat.name)
        if group=='SpeakKey':
            verts=[Vector(v)-key_rig.location for v in verts]
        mesh.from_pydata(verts,[],faces)
        mesh.materials.append(mat)
        mesh.polygons.foreach_set('use_smooth',smooth)
        if mat==grain:
            layer=mesh.uv_layers.new()
            for loop in mesh.loops:
                x,y,_=verts[loop.vertex_index]
                layer.data[loop.index].uv=((x+4.17)/8.34,(y+1.97)/4.34)
        mesh.update()
        obj=bpy.data.objects.new(mesh.name,mesh)
        scene.collection.objects.link(obj)
        if group=='SpeakKey':
            obj.parent=key_rig
    print('Built triangles',sum(sum(len(p.vertices)-2 for p in m.polygons) for m in bpy.data.meshes))
    # Export the playable asset before adding the Blender-only studio lighting.
    bpy.ops.export_scene.gltf(filepath=str(ROOT/'window.glb'),export_format='GLB',
                              export_yup=True,export_animations=False)
    scene.world=bpy.data.worlds.new('Ward')
    scene.world.color=(.126,.16,.18)
    for pos, tint, strength, size in [((-2,2.26,4.6),(.60,.79,1.),470,3.2),
                                      ((1.5,-2.7,3.2),(1.,.76,.52),144,3.6)]:
        bpy.ops.object.light_add(type='AREA',location=pos)
        obj=bpy.context.object
        obj.data.energy=strength
        obj.data.color=tint
        obj.data.shape='DISK'
        obj.data.size=size
        obj.rotation_euler=(Vector((0,0,.34))-obj.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add(location=(2.25,-4.2,2.48))
    cam=bpy.context.object
    cam.rotation_euler=(Vector((0,0,.40))-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=50
    scene.camera=cam
    scene.render.engine='CYCLES'
    scene.cycles.samples=16
    scene.render.resolution_x=1600
    scene.render.resolution_y=900
    scene.render.resolution_percentage=100
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'window.blend'),compress=True)


if __name__ == '__main__':
    make_scene()
