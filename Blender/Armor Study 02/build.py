"""Zoth's fitting-stance blockout. Dimensions in mm, +Y posterior."""
import bpy, bmesh, math, hashlib, json, sys
import numpy as np
from math import sin,cos,pi
from mathutils import Vector
from pathlib import Path
D=Path(__file__).resolve().parent
parent=D.parent/'Texture Study 02/Fitted/Zoth - Olive.blend'
assert hashlib.sha256(parent.read_bytes()).hexdigest()=='d19f375b83fa338119802be4af29afca8ef832aa19e32a26f14221d2f0aedfad'
baseline='--default' in sys.argv
bpy.ops.wm.open_mainfile(filepath=str(D.parent/'Armor Study 01/Default armor.blend' if baseline else parent),load_ui=False,use_scripts=False)
s=bpy.context.scene
rig=s.objects['MPFB pose rig']
body=s.objects['Body-first MPFB base']
def points(state):
    rig.data.pose_position=state
    bpy.context.view_layer.update()
    ob=body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    a=np.empty((len(ob.data.vertices),3),'f')
    ob.data.vertices.foreach_get('co',a.ravel())
    return a@np.array(ob.matrix_world)[:3,:3].T+np.array(ob.matrix_world)[:3,3]
states=['REST','POSE']
before={k:points(k) for k in states}
def collection(name,parent):
    c=bpy.data.collections.new(name)
    parent.children.link(c)
    return c
root=collection('02   /   House Trueblood',s.collection)
def item(name,bone):
    global group
    group=collection(name,root)
    group['suggested anchor']=bone
    group['status']='Static fitting pose'
def clay(name,v):
    m=bpy.data.materials.new('Study • '+name)
    m.diffuse_color=(v*.96,v*.98,v,1)
    m.roughness=.59
    m.use_nodes=True
    shader=m.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=m.diffuse_color
    shader.inputs['Roughness'].default_value=.63
    return m
plate=clay('Plate',.33)
edge=clay('Rolled edge',.57)
under=clay('Underlayer',.085)
cloth=clay('Drape',.155)
hide=clay('Leather',.115)
def mesh(name,v,f,m,th=0,bevel=0,smooth=True):
    data=bpy.data.meshes.new(name)
    center=np.mean(v,axis=0)
    data.from_pydata((np.array(v)-center)*.001,[],f)
    data.update()
    bm=bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(data)
    bm.free()
    o=bpy.data.objects.new(name,data)
    o.location=center*.001
    group.objects.link(o)
    data.materials.append(m)
    for p in data.polygons:p.use_smooth=smooth
    if th:
        mod=o.modifiers.new('Gauge','SOLIDIFY')
        mod.thickness=th*.001
        mod.offset=0
    if bevel:
        mod=o.modifiers.new('Edge radius','BEVEL')
        mod.width=bevel*.001
        mod.segments=3
        mod.harden_normals=True
        o.modifiers.new('Panel normals','WEIGHTED_NORMAL')
    return o
def grid(name,rows,m,th=5,b=2,loop=False):
    n=len(rows[0])
    f=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j)
       for i in range(len(rows)-1) for j in range(n if loop else n-1)]
    return mesh(name,sum(rows,[]),f,m,th,b)
def tube(name,path,m=edge,r=4,loop=False):
    c=bpy.data.curves.new(name,'CURVE')
    c.dimensions='3D'
    c.bevel_depth=r*.001
    c.bevel_resolution=2
    sp=c.splines.new('POLY')
    sp.points.add(len(path)-1)
    mid=np.mean(path,0)
    for p,q in zip(sp.points,path):p.co=(*((q-mid)*.001),1)
    sp.use_cyclic_u=loop
    c.use_fill_caps=True
    c.materials.append(m)
    o=bpy.data.objects.new(name,c)
    o.location=mid*.001
    group.objects.link(o)
def loft(name,sections,m=plate,rims=(),wave=lambda a,t:0,th=7,arc=None):
    rows=[]
    for i,(z,x,y,w,d) in enumerate(sections):
        rows.append([(x+w*sin(a),y-d*cos(a),z+wave(a,i/(len(sections)-1)))
                     for a in np.linspace(*(arc or (0,2*pi)),48,endpoint=bool(arc))])
    grid(name,rows,m,th,2,not arc)
    for j in rims:tube(name+' • lip',rows[j],loop=not arc)
    return rows
def box(name,center,dims,m,b=4,angle=0):
    v=[(i*dims[0]/2,j*dims[1]/2,k*dims[2]/2) for i in (-1,1) for j in (-1,1) for k in (-1,1)]
    o=mesh(name,v,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],m,0,b,False)
    o.location=Vector(center)*.001
    o.rotation_euler.z=angle
def build():
    global group
    item('01   Mail and arming coat','spine02')
    loft('Hauberk',[(825,0,-28,227,148),(920,0,-23,213,163),(1040,0,-47,166,141),(1170,0,-31,168,153),(1310,0,-25,209,170),(1400,0,0,215,143),(1475,0,0,107,90)],under)
    item('02   Cuirass','spine02')
    loft('Breast and back',[(1040,0,-43,182,158),(1140,0,-32,178,171),(1240,0,-28,207,187),(1315,0,-22,221,186),(1405,0,0,224,158),(1460,0,0,143,118)],plate,[0,-1],lambda a,t:-24*cos(a)**8*(1-t))
    for i in range(2):
        loft('Fauld',[(1000+i*52,0,-34,199-i*4,170),(1067+i*52,0,-38,187-i*4,166)],plate,[0],lambda a,t:-16*cos(a)**6)
    item('03   Gorget','spine01')
    for i in range(3):
        loft('Collar',[(1420+32*i,0,0,187-29*i,151-20*i),(1461+32*i,0,0,150-24*i,132-16*i)],plate,[0,-1],lambda a,t:-24*cos(a))
    item('04   Belt and pouches','spine04')
    loft('Girdle',[(998,0,-34,210,186),(1074,0,-35,208,184)],hide,[0,-1])
    box('Clasp',(0,-229,1036),(102,22,74),edge,9)
    box('Inset',(0,-242,1036),(76,8,51),hide)
    box('Tongue',(13,-249,1036),(53,9,9),edge)
    for h,side in [(-1,'R'),(1,'L')]:
        group=bpy.data.collections['04   Belt and pouches']
        for a in [.44,.88,1.31]:
            x,y=h*sin(a),-cos(a)
            if a==.44:box('Keeper',(x*215,y*192-35,1037),(22,21,91),plate,4,h*a)
            else:
                box('Pouch',(x*216,y*189-32,993),(75,55,115),hide,12,h*a)
                box('Flap',(x*245,y*219-32,1019),(78,20,57),cloth,8,h*a)
                box('Catch',(x*258,y*232-32,1003),(15,10,23),edge,3,h*a)
        item('05   Sleeve '+side,'upperarm01.'+side)
        loft('Mail sleeve',[(1148,h*248,22,80,85),(1320,h*207,4,98,119),(1410,h*188,3,93,110)],under,[0])
        item('06   Pauldron '+side,'upperarm01.'+side)
        for j in range(3):
            z=1238+j*66
            loft('Shoulder lame',[(z,h*(229-j*8),6,95+j*8,124+j*8),(z+84,h*(211-j*8),3,97+j*4,120+j*8)],plate,[0],lambda a,t:16*h*sin(a))
        loft('Spaulder crown',[(1398,h*205,0,118,152),(1467,h*190,0,111,132),(1504,h*171,0,78,90),(1519,h*151,0,8,10)],plate,[0],lambda a,t:-37*h*sin(a)*(1-t))
        item('07   Vambrace '+side,'lowerarm01.'+side)
        loft('Bracer',[(908,h*310,-50,62,76),(984,h*305,-12,63,79),(1080,h*275,15,80,87),(1135,h*260,22,80,84)],plate,[0,-1],lambda a,t:18*h*sin(a))
        loft('Elbow wing',[(1072,h*277,14,91,99),(1136,h*260,23,89,91),(1166,h*254,27,81,83)],plate,[0,-1],lambda a,t:(25+60*t)*max(0,h*sin(a))**6)
        loft('Wrist flare',[(891,h*308,-59,73,85),(955,h*310,-30,69,85)],plate,[0,-1],lambda a,t:-17*h*sin(a))
        item('08   Gauntlet '+side,'wrist.'+side)
        glove(h)
        for i in range(3):
            loft('Hand lame',[(792+i*35,h*(286+9*i),-88+i*11,55,81),(837+i*35,h*(301+5*i),-78+i*11,55,81)],plate,[0],lambda a,t:-9*h*sin(a),5,(-1.14,pi+.70) if h==1 else (-pi-.70,1.14))
        item('09   Cuisses '+side,'upperleg02.'+side)
        loft('Padded chausses',[(495,h*149,-5,80,101),(592,h*137,-32,86,98),(715,h*119,-35,108,135),(822,h*111,-31,113,140),(939,h*103,-22,111,155)],under)
        item('10   Tassets '+side,'upperleg01.'+side)
        for j in range(4):
            z=699+j*75
            rows=loft('Skirt lame',[(z,h*119,-35,117-j*4,159),(z+99,h*112,-32,110-j*3,148)],plate,[0],lambda a,t:17*sin(a)**2-9*cos(a),7,(-.19,2.96) if h==1 else (-2.96,.19))
            tube('Skirt binding',[row[0 if h==1 else -1] for row in rows],r=3)
        leg(h,side)
    fabric()
def glove(h):
    ob=body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mat=ob.matrix_world
    xyz=np.array([mat@p.co for p in ob.data.vertices])*1000
    keep=(xyz[:,0]*h>215)&(xyz[:,2]<925)&(xyz[:,2]>660)
    idx=np.cumsum(keep)-1
    faces=[tuple(idx[list(f.vertices)]) for f in ob.data.polygons if keep[f.vertices[0]] and all(keep[list(f.vertices)])]
    gridmesh=mesh('Glove lining',xyz[keep],faces,hide,6)
    gridmesh.modifiers[0].offset=1
def leg(h,side):
    item('11   Greave '+side,'lowerleg01.'+side)
    loft('Shin shell',[(99,h*166,24,63,90),(194,h*164,26,57,72),(311,h*155,23,82,96),(400,h*150,18,95,111),(496,h*149,0,87,110)],plate,[0,-1],lambda a,t:12*cos(a))
    for i in range(2):
        loft('Ankle lame',[(72+i*56,h*167,9+i*11,76,119-i*22),(137+i*56,h*165,24,65,89-i*11)],plate,[0],lambda a,t:14*cos(a))
    for j in [-1,1]:
        tube('Shin flute',[(h*x+j*w,y,z) for x,w,y,z in [(164,16,-47,190),(155,22,-72,311),(150,36,-88,400),(149,42,-99,470)]],r=3)
    item('12   Poleyn '+side,'lowerleg01.'+side)
    for j in range(2):
        rows=loft('Knee shield',[(460+60*j,h*148,-8,100,114+19*j),(522+32*j,h*145,-17,99,114+19*j),(582+13*j,h*141,-22,93,103+19*j)],plate,[0,-1],lambda a,t:(-72+112*t)*(1-abs(sin(a)))**2,8,(-1.88,1.88))
        for k in [0,-1]:tube('Wing rim',[row[k] for row in rows])
    item('13   Sabaton '+side,'foot.'+side)
    def foot(name,sections,m):
        rows=[]
        for y,w,z in sections:
            rows.append([(h*(167-.16*min(0,y)+w*cos(a)),y,10+z*sin(a)) for a in np.linspace(0,pi,33)])
        grid(name,rows,m,8,2)
        return rows
    foot('Boot',[(111,1,1),(94,54,86),(49,66,140),(-35,68,121),(-112,76,76),(-192,71,55),(-231,40,29),(-232,1,1)],hide)
    for a,b,w,d,z,q in [(-235,-192,33,80,31,60),(-202,-137,79,84,65,79),(-149,-82,85,81,84,110),(-95,-34,83,75,109,137)]:
        rows=foot('Toe plate',[(a,w,z),((a+b)/2,(w+d)/2+6,(z+q)/2+9),(b,d,q)],plate)
        tube('Toe welt',rows[-1])
    foot('Toe closure',[(-235,33,31),(-236,1,1)],plate)
    loft('Sole',[(3,h*184,-60,96,183),(23,h*184,-60,96,183)],hide,[-1])
def fabric():
    item('14   Tabard','spine02')
    for name,sections in [('Bib',[(1067,103,-222),(1160,110,-226),(1280,120,-234),(1365,129,-218),(1420,136,-178)]),('Fall',[(999,91,-214),(923,90,-225),(797,96,-226),(650,95,-226),(522,93,-191),(452,91,-186)])]:
        rows=[[(u*w,y+u*u*19+4*cos(3*pi*u),z+(22*abs(u) if z==452 else 0)) for u in np.linspace(-1,1,41)] for z,w,y in sections]
        grid(name,rows,cloth)
        for j in [0,-1]:tube('Braid',[row[j] for row in rows],r=5)
        tube('Hem',rows[-1],r=5)
    box('Title bar',(0,-230,1357),(194,17,39),edge,6)
    item('15   Mantle and clasp','spine01')
    # Across the cape from the forward edge on the right to the far shoulder.
    levels=[
    [(1500,-124,-128),(1536,-161,-38),(1528,-110,92),(1520,0,121),(1507,106,88)],
    [(1411,-165,-188),(1504,-257,-162),(1531,-301,21),(1483,-231,157),(1462,116,150)],
    [(1350,-243,-190),(1399,-326,-138),(1437,-346,40),(1410,-269,174),(1412,141,179)],
    [(1275,-340,-73),(1320,-362,-47),(1355,-369,74),(1352,-306,187),(1340,157,185)],
    [(1130,-365,75),(1170,-384,110),(1195,-376,169),(1180,-301,223),(1170,169,199)],
    [(772,-404,86),(804,-427,121),(816,-399,221),(825,-312,279),(829,183,233)],
    [(438,-458,42),(406,-466,140),(390,-418,260),(370,-329,335),(408,194,271)],
    [(326,-459,54),(273,-455,154),(184,-423,264),(147,-334,351),(239,202,273)]]
    rows=[]
    for i,line in enumerate(levels):
        row=[]
        for u in np.linspace(0,4,121):
            j=min(3,int(u)); t=u-j
            a,b,c,d=[np.array(line[max(0,min(4,k))],float) for k in [j-1,j,j+1,j+2]]
            z,x,y=.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3)
            fold=(sin(12*u+.24*i)+.48*sin(21*u))*min(27,5+i*4)
            y+=max(0,u-3)*min(28,4*i)*sin(36*u+i*.16)
            row.append((x-fold*min(1,4-u),y+fold,z+min(1,i/6)*12*cos(12*u)))
        rows.append(row)
    cape=grid('Court mantle',rows,cloth,7,0)
    sub=cape.modifiers.new('Drape','SUBSURF')
    cape.modifiers.move(1,0)
    sub.levels=sub.render_levels=2
    for path in [[r[0] for r in rows],[r[-1] for r in rows],rows[-1]]:
        for _ in range(3):
            path=[path[0]]+[np.array(a)*t+np.array(b)*(1-t) for a,b in zip(path,path[1:]) for t in (.75,.25)]+[path[-1]]
        tube('Mantle binding',path,r=6)
    box('Clasp backing',(-162,-155,1411),(64,74,65),hide,16)
    for r,y,m in [(50,-184,edge),(41,-197,under),(24,-205,edge)]:
        path=[(-162+r*sin(a),y,1411+r*cos(a)) for a in np.linspace(0,2*pi,48,endpoint=False)]
        grid('Fibula',[path,[(-162+r*.01*sin(a),y-8,1411+r*.01*cos(a)) for a in np.linspace(0,2*pi,48,endpoint=False)]],m,12,2,True)
if not baseline:build()

s.render.resolution_x=720
s.render.resolution_y=1080
s.render.resolution_percentage=100
s.render.use_border=False
s.render.film_transparent=True
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGBA'
s.render.image_settings.color_depth='8'
s.cycles.samples=6
s.cycles.use_denoising=True
s.cycles.max_bounces=3
s.render.use_persistent_data=True
s.render.use_compositing=False
s.render.engine='CYCLES'
s.render.image_settings.color_management='FOLLOW_SCENE'
def camera(name,direction,center,height):
    data=bpy.data.cameras.new(name)
    data.type='ORTHO'
    data.ortho_scale=height
    ob=bpy.data.objects.new('Equipped • '+name,data)
    s.collection.objects.link(ob)
    ob.location=Vector(center)+Vector(direction).normalized()*5
    ob.rotation_euler=(-Vector(direction)).to_track_quat('-Z','Y').to_euler()
    return ob
views={'Front':camera('Front',(0,-1,0),(-.036,0,.833),1.815),
       'Right':camera('Right',(-1,0,0),(0,-.012,.845),1.79),
       'Back':camera('Back',(0,1,0),(-.036,0,.85),1.91),
       'Quarter':camera('Quarter',(.56,-1,.19),(-.04,0,.86),1.94)}
def studio(cam):
    s.camera=cam
    bpy.context.view_layer.update()
    center=Vector((0,0,1.06))
    for name,offset in zip(('Key','Fill','Edge'),((-2,2.3,2.3),(2,.5,1.5),(.9,1.5,-2))):
        lamp=s.objects[name]
        lamp.location=center+cam.matrix_world.to_3x3()@Vector(offset)
        lamp.rotation_euler=(center-lamp.location).to_track_quat('-Z','Y').to_euler()
studio(views['Quarter'])
if not baseline:
    bpy.ops.object.select_all(action='DESELECT')
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.overlay.show_overlays=False
            area.spaces.active.shading.color_type='MATERIAL'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(D/'House Trueblood.blend'))
    bpy.ops.wm.open_mainfile(filepath=str(D/'House Trueblood.blend'),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    body=s.objects['Body-first MPFB base']
    rig=s.objects['MPFB pose rig']
    views={k:s.objects['Equipped • '+k] for k in views}
    for k in states:
        after=points(k)
        print('CHECK',k,len(after),np.max(abs(after-before[k])),flush=True)
        np.testing.assert_allclose(after,before[k],atol=1e-6,rtol=0)
for name,cam in views.items():
    if baseline and name in ['Quarter','Back']:continue
    studio(cam)
    s.render.filepath=str(D/(('Default ' if baseline else '')+name+'.png'))
    bpy.ops.render.render(write_still=True)


