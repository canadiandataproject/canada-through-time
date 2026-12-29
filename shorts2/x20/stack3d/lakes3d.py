import bpy,json,math,sys,time,numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
from shapely.geometry import shape,Point,Polygon
from shapely.ops import transform,unary_union
from pyproj import Transformer
L=json.load(open('lakes.json'))
G=json.load(open('/home/claude/canada-through-time/data/raw/naturalearth/ne_50m_admin_0_countries.geojson'))['features']
lo0,la0=-88,52
T=Transformer.from_crs(4326,f"+proj=laea +lat_0={la0} +lon_0={lo0} +units=km",always_xy=True)
AL={'Czechia':'Czech Republic'}
bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene
def mat(n,c,r=.5,em=0,tr=0,metal=0):
    M=bpy.data.materials.new(n);M.use_nodes=True;b=M.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=r;b.inputs['Metallic'].default_value=metal
    b.inputs['Transmission Weight'].default_value=tr;b.inputs['IOR'].default_value=1.2
    if em:b.inputs['Emission Color'].default_value=(*c,1);b.inputs['Emission Strength'].default_value=em
    return M
top=mat('top',(.07,.15,.12),.9);side=mat('side',(.01,.13,.34),.22,.02);cs=mat('cs',(.0,.17,.50),.15,.06);red=mat('red',(.75,.02,.05),.45);white=mat('white',(.72,.02,.04),.55);sea=mat('sea',(.006,.02,.055),.35)
from math import radians
def clip(g):
    pp=[]
    for p in getattr(g,'geoms',[g]):
        c=p.representative_point()
        a=radians(la0);b=radians(c.y);d=math.acos(max(-1,min(1,math.sin(a)*math.sin(b)+math.cos(a)*math.cos(b)*math.cos(radians(c.x-lo0)))))
        if d<radians(98):pp.append(p)
    return pp
K=1/1000
tot=0
for f in G:
    n=f['properties']['NAME_LONG'];nm=f['properties']['ADMIN'];v=L.get(AL.get(nm,nm),L.get(n,0));h=.05+v/879800*7.5
    vs=[];fs=[];ms=[]
    can=nm=='Canada'
    for p in clip(shape(f['geometry'])):
        q=transform(T.transform,p).simplify(9 if can else 14)
        if q.is_empty or q.geom_type!='Polygon' or q.area<(250 if can else 900):continue
        q=q.buffer(0)
        for w in getattr(q,'geoms',[q]):
            rings=[list(w.exterior.coords)[:-1]]+[list(r.coords)[:-1] for r in w.interiors if Polygon(r).area>3000]
            tri=tessellate_polygon([[Vector((x*K,y*K,0)) for x,y in r] for r in rings]);flat=[c for r in rings for c in r];b0=len(vs)
            vs+=[(x*K,y*K,h) for x,y in flat]+[(x*K,y*K,0) for x,y in flat];m=len(flat)
            for t in tri:fs.append([b0+i for i in t]);ms.append(0)
            o=0
            for r in rings:
                for i in range(len(r)):
                    j=(i+1)%len(r);fs.append((b0+o+i,b0+o+j,b0+m+o+j,b0+m+o+i));ms.append(1)
                o+=len(r)
    if not vs:continue
    me=bpy.data.meshes.new(nm);me.from_pydata(vs,[],fs);ob=bpy.data.objects.new(nm,me);S.collection.objects.link(ob)
    me.materials.append(white if can else top);me.materials.append(cs if can else side)
    if can:me.materials.append(red)
    xs=[x[0] for x in vs]
    for p,k in zip(me.polygons,ms):p.material_index=k
    bpy.context.view_layer.objects.active=ob;ob.select_set(True);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.normals_make_consistent(inside=False);bpy.ops.object.mode_set(mode='OBJECT');ob.select_set(False)
bpy.ops.mesh.primitive_plane_add(size=80);bpy.context.object.data.materials.append(sea)
W=bpy.data.worlds.new('w');S.world=W;W.use_nodes=True;W.node_tree.nodes['Background'].inputs[0].default_value=(.10,.20,.42,1);W.node_tree.nodes['Background'].inputs[1].default_value=.55
bpy.ops.object.light_add(type='SUN',rotation=(radians(48),radians(-22),radians(20)));bpy.context.object.data.energy=3.0;bpy.context.object.data.angle=.03
bpy.ops.object.light_add(type='AREA',location=(-9,-11,7));a=bpy.context.object;a.data.energy=520;a.data.size=7;a.data.color=(.55,.8,1);a.rotation_euler=(Vector((0,0,3))-a.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(1.6,-17.8,12.6));c=bpy.context.object;c.rotation_euler=(Vector((.15,0,3.0))-c.location).to_track_quat('-Z','Y').to_euler();c.data.lens=40;S.camera=c
S.render.engine='CYCLES';S.cycles.samples=int(sys.argv[1]);S.cycles.use_denoising=True;S.render.resolution_x=1080;S.render.resolution_y=1920;S.render.resolution_percentage=int(sys.argv[2]);S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast';S.render.filepath='/home/claude/look/lakes.png'
t=time.time();bpy.ops.render.render(write_still=True);print('SECS',time.time()-t)
from bpy_extras.object_utils import world_to_camera_view as wc
for nme,(lo,la,v) in {'Canada':(-96,60,879800),'Russia':(100,62,L.get('Russia',0)),'USA':(-98,39,L.get('United States',0))}.items():
    x,y=T.transform(lo,la);u=wc(S,c,Vector((x*K,y*K,.05+v/879800*7.5)));print(nme,round(u.x*1080),round((1-u.y)*1920),v)
