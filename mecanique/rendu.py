"""Images de synthèse (Blender : pip install bpy, Python 3.13).

python rendu.py dossier_maillages image.png vue echantillons largeur hauteur ['{"cou": 20}']
"""
import bpy,sys,json,math,pathlib,mathutils
M=pathlib.Path(sys.argv[1]); OUT=str(pathlib.Path(sys.argv[2]).resolve()); VUE=sys.argv[3]; N=int(sys.argv[4]); RES=(int(sys.argv[5]),int(sys.argv[6])); POSE=json.loads(sys.argv[7]) if len(sys.argv)>7 else {}
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
D=json.load(open(M/"pieces.json",encoding="utf-8")); k=.01  # 1 unité = 10 cm
def mat(n,c,rough=.5,metal=0,emit=0,alpha=1,trans=0,bump=0):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes["Principled BSDF"]; I=b.inputs
    I["Base Color"].default_value=(*c,1); I["Roughness"].default_value=rough; I["Metallic"].default_value=metal
    if emit: I["Emission Color"].default_value=(*c,1); I["Emission Strength"].default_value=emit
    if trans: I["Transmission Weight"].default_value=trans
    if bump:
        nt=m.node_tree; t=nt.nodes.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value=60; b2=nt.nodes.new("ShaderNodeBump"); b2.inputs["Strength"].default_value=bump; nt.links.new(t.outputs["Fac"],b2.inputs["Height"]); nt.links.new(b2.outputs["Normal"],I["Normal"])
    return m
def neon(n,c,force):
    """Couleur franche vue par la caméra, lumière plus forte sur ce qui l'entoure."""
    m=bpy.data.materials.new(n); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    e=nt.nodes.new("ShaderNodeEmission"); e.inputs["Color"].default_value=(*c,1); l=nt.nodes.new("ShaderNodeLightPath"); r=nt.nodes.new("ShaderNodeMapRange")
    r.inputs["To Min"].default_value=force; r.inputs["To Max"].default_value=1.0; nt.links.new(l.outputs["Is Camera Ray"],r.inputs["Value"]); nt.links.new(r.outputs["Result"],e.inputs["Strength"])
    s=nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(e.outputs[0],s.inputs["Surface"]); return m
C={"noir":mat("noir",(.012,.013,.017),.45),"graphite":mat("graphite",(.06,.065,.08),.38,.6),"acier":mat("acier",(.5,.52,.56),.25,1),"jaune":mat("jaune",(.95,.55,.015),.42,bump=.04),
"orange":mat("orange",(1,.16,.01),.33),"cyan":neon("cyan",(0,.5,1),7),"magenta":neon("magenta",(1,.005,.28),7),"violet":neon("violet",(.75,.01,1),30),"bleu":mat("bleu",(.02,.06,.25),.4),"vert":mat("vert",(.01,.16,.07),.45)}
def rot(n,a):
    (o,ax)=D["pivots"][n]; o=mathutils.Vector(o)*k
    return mathutils.Matrix.Translation(o)@mathutils.Matrix.Rotation(math.radians(a),4,mathutils.Vector(ax))@mathutils.Matrix.Translation(-o)
def pose(g):
    ch=[]
    while g!="base": ch.append(rot(g,POSE.get(g,0))); g=D["parents"][g]
    t=mathutils.Matrix.Identity(4)
    for r in reversed(ch): t=t@r
    return t
eclate=VUE=="eclate"
for p in D["pieces"]:
    if VUE in("interieur","plan_coupe") and (p["procede"] in("mousse","eva") or p["ref"] in("A18","A19","A20","A21","A14","A15","A16","I8")): continue
    bpy.ops.wm.stl_import(filepath=str(M/f"{p['i']:03d}.stl"),global_scale=k); o=bpy.context.object; o.matrix_world=pose(p["groupe"])@o.matrix_world
    o.data.materials.clear(); o.data.materials.append(C[p["couleur"]])
    if p["procede"] in("mousse","impression","laser") : 
        b=o.modifiers.new("b","BEVEL"); b.width=.006 if p["procede"]!="mousse" else .012; b.segments=2; b.limit_method="ANGLE"; b.angle_limit=math.radians(25)
    if VUE=="eclate":
        r=p["ref"]; dz={"F1":.9,"F2":1.35,"F3":1.8,"F4":2.25,"F5":2.25,"L9":2.7}.get(r,0); dy=0
        if p["groupe"]!="base": dz=2.9+(.5 if p["groupe"] in("tete","bec") else 0)
        if r in("L4","A13") or (r=="A1" and p["groupe"]=="base" and o.dimensions.z>.25): dz=2.75
        if r in("L12","L13"): dz=3.1
        if r in("F6","F7") : dy=(.55 if r=="F6" else 1.15)
        if r in("A14","A16","I8","A15"): dy=1.5
        s=1 if sum((o.matrix_world@mathutils.Vector(c)).y for c in o.bound_box)>0 else -1
        if r in("E4","A18","A19","A20"): dz=1.6; dy=.8
        if r=="A21": dz=1.12
        if r=="E5": dz=-1.2; dy=.5
        if r=="A22": dz=-.25
        if r in("I6",): o.location.x+=.5
        if r in("L10","L11"): dz+=.5
        if r in("E1","E2"): dz=-1.2 if r=="E1" else -.75
        if r in("L3","A4"): dz=.45 if r=="L3" else .1
        o.location.z+=dz; o.location.y+=dy*s
# décor
bpy.ops.mesh.primitive_plane_add(size=80,location=(0,0,-1.25 if eclate else 0)); f=bpy.context.object
m=mat("sol",(.012,.013,.02),.16); nt=m.node_tree; t=nt.nodes.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value=2.2; r=nt.nodes.new("ShaderNodeMapRange"); r.inputs["To Min"].default_value=.04; r.inputs["To Max"].default_value=.42; nt.links.new(t.outputs["Fac"],r.inputs["Value"]); nt.links.new(r.outputs["Result"],nt.nodes["Principled BSDF"].inputs["Roughness"]); f.data.materials.append(m)
PLAN=VUE.startswith("plan_")
if PLAN: f.hide_render=True; sc.render.film_transparent=True
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(.012,.014,.035,1); w.node_tree.nodes["Background"].inputs[1].default_value=.55 if VUE in("trois_quarts","profil","salut","arriere","face") else 1.2
def lum(loc,cible,e,c,size):
    d=bpy.data.lights.new("l","AREA"); d.energy=e; d.color=c; d.size=size; o=bpy.data.objects.new("l",d); sc.collection.objects.link(o); o.location=loc; o.rotation_euler=(mathutils.Vector(cible)-mathutils.Vector(loc)).to_track_quat("-Z","Y").to_euler()
if PLAN: w.node_tree.nodes["Background"].inputs[0].default_value=(1,1,1,1); w.node_tree.nodes["Background"].inputs[1].default_value=1.1
sombre=VUE in("trois_quarts","profil","salut","arriere","face")
if not PLAN:
  lum((6,-4,7),(0,0,1.8),420 if sombre else 750,(1,.93,.85),3); lum((-5,-6,3),(0,0,1.8),330 if sombre else 300,(1,.08,.5),2); lum((-4,6,4),(0,0,1.8),420,(.05,.6,1) if sombre else (.75,.88,1),2); lum((2,7,3),(0,0,1.8),160,(.4,.6,1),3)
if sombre:  # néons du décor
    for i,(x,y,c,h) in enumerate(((-9,-5,"magenta",5),(-10,2,"cyan",7),(-9,6,"magenta",4),(-11,-1.5,"cyan",3))):
        bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,h/2+.3)); o=bpy.context.object; o.scale=(.06,.06,h); o.data.materials.append(C[c])
cam=bpy.data.cameras.new("c"); co=bpy.data.objects.new("c",cam); sc.collection.objects.link(co); sc.camera=co
V={"trois_quarts":((7.2,-5.6,3.3),(0,0,1.62),62),"interieur":((6.6,-6.2,4.1),(0,0,1.6),62),"profil":((0,-9.5,2.3),(0,0,1.7),62),"arriere":((-6.8,5.6,4.2),(0,0,1.65),62),"face":((9.5,0,2.3),(0,0,1.7),62),"salut":((6.4,6.2,3.4),(0,0,1.6),62),"plan_cote":((0,-20,1.8),(0,0,1.8),62),"plan_coupe":((0,-20,1.8),(0,0,1.8),62),"plan_face":((20,0,1.8),(0,0,1.8),62),"plan_dessus":((0,0,20),(0,0,0),62),"eclate":((13.5,-13,7.5),(0,0,2.55),62)}[VUE]
co.location=V[0]
if PLAN: cam.type="ORTHO"; cam.ortho_scale=4.0
if 1: co.rotation_euler=(mathutils.Vector(V[1])-mathutils.Vector(V[0])).to_track_quat("-Z","Y").to_euler(); cam.lens=V[2]
if VUE=="plan_dessus": co.rotation_euler=(0,0,0)
if sombre: cam.dof.use_dof=True; cam.dof.focus_distance=(mathutils.Vector(V[0])-mathutils.Vector((.5,0,2))).length; cam.dof.aperture_fstop=1.0
sc.render.engine="CYCLES"; sc.cycles.samples=N; sc.cycles.use_denoising=True; sc.cycles.max_bounces=6; sc.render.resolution_x,sc.render.resolution_y=RES; sc.view_settings.view_transform="Standard"; sc.view_settings.exposure=-.35 if sombre else -.5
if sombre:  # halo des néons, calculé sur la seule lumière émise
    sc.view_layers[0].use_pass_emit=True; ng=bpy.data.node_groups.new("halo","CompositorNodeTree"); sc.compositing_node_group=ng
    ng.interface.new_socket("Image",in_out="OUTPUT",socket_type="NodeSocketColor"); N_=ng.nodes; rl=N_.new("CompositorNodeRLayers"); fin=N_.new("NodeGroupOutput")
    img=rl.outputs["Image"]
    for taille,gain in ((.012,.5),(.045,.45)):
        f=N_.new("CompositorNodeBlur"); px=RES[0]*taille; f.inputs["Size"].default_value=(px,px); ng.links.new(rl.outputs["Emission"],f.inputs["Image"])
        a=N_.new("ShaderNodeMix"); a.data_type="RGBA"; a.blend_type="ADD"; a.inputs[0].default_value=gain; ng.links.new(img,a.inputs[6]); ng.links.new(f.outputs[0],a.inputs[7]); img=a.outputs[2]
    ng.links.new(img,fin.inputs[0])
sc.render.filepath=OUT; bpy.ops.render.render(write_still=True)
