import bpy

bpy.ops.wm.open_mainfile(filepath=r"c:\Users\juanc\Comunicaciones\fighter-ring\assets\mutant\source\bug.blend")

# Clean materials to fast Principled BSDF with 512px base color textures
for mat in bpy.data.materials:
    if not mat.use_nodes or not mat.node_tree:
        continue
    imgs = [n.image for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image]
    color_img = None
    for im in imgs:
        n_low = im.name.lower()
        if any(k in n_low for k in ("col", "diff", "albedo", "base")) and "normal" not in n_low and "rough" not in n_low and "bump" not in n_low:
            color_img = im
            break
    if not color_img and imgs:
        color_img = imgs[0]
    mat.node_tree.nodes.clear()
    out = mat.node_tree.nodes.new("ShaderNodeOutputMaterial")
    bsdf = mat.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.68
    mat.node_tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    if color_img:
        if color_img.size[0] > 512 or color_img.size[1] > 512:
            color_img.scale(min(512, color_img.size[0]), min(512, color_img.size[1]))
        tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = color_img
        mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

# Remove old Armature and Club, keep MAIN MESH + Apparel1
for o in list(bpy.data.objects):
    if o.type == 'ARMATURE' or o.name == 'Club':
        bpy.data.objects.remove(o, do_unlink=True)

mutant_meshes = [o for o in bpy.data.objects if o.type == 'MESH']
for m in mutant_meshes:
    m.modifiers.clear()
    m.vertex_groups.clear()

bpy.ops.object.select_all(action='DESELECT')
for m in mutant_meshes:
    m.select_set(True)
bpy.context.view_layer.objects.active = mutant_meshes[0]
bpy.ops.object.join()
mutant_obj = bpy.context.view_layer.objects.active
mutant_obj.name = "Mutant_Mesh"
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

# Scale from ~134 units to ~1.78m and put feet on Z=0
pts = [v.co for v in mutant_obj.data.vertices]
min_z = min(p.z for p in pts)
max_z = max(p.z for p in pts)
s = 1.78 / max(1e-4, (max_z - min_z))
mutant_obj.scale = (s, s, s)
mutant_obj.location = (0, 0, -min_z * s)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

# Import Mixamo Armature + 37 combat animations from p1_fighter.glb
before_objs = set(bpy.data.objects.keys())
bpy.ops.import_scene.gltf(filepath=r"c:\Users\juanc\Comunicaciones\fighter-ring\p1_fighter.glb")
new_objs = [bpy.data.objects[k] for k in bpy.data.objects.keys() if k not in before_objs]
arm = next((o for o in new_objs if o.type == 'ARMATURE'), None)
for o in new_objs:
    if o.type == 'MESH':
        bpy.data.objects.remove(o, do_unlink=True)

if arm.animation_data:
    arm.animation_data.use_nla = False
    arm.animation_data.action = None
for pb in arm.pose.bones:
    pb.location = (0, 0, 0)
    pb.rotation_quaternion = (1, 0, 0, 0)
    pb.scale = (1, 1, 1)
bpy.context.view_layer.update()

bpy.ops.object.select_all(action='DESELECT')
mutant_obj.select_set(True)
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.parent_set(type='ARMATURE_AUTO')

if arm.animation_data:
    arm.animation_data.use_nla = True

out_glb = r"c:\Users\juanc\Comunicaciones\fighter-ring\mutant_fighter.glb"
print("STARTING MUTANT GLTF EXPORT...")
bpy.ops.export_scene.gltf(
    filepath=out_glb,
    export_format='GLB',
    export_animations=True,
    export_nla_strips=True,
)
print("EXPORTED MUTANT:", out_glb)
