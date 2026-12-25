import bpy

bpy.ops.wm.open_mainfile(filepath=r"c:\Users\juanc\Comunicaciones\fighter-ring\assets\ninja01\Ninja01.blend")

# Clean every material to a fast Principled BSDF using only its main color image (avoids glTF exporter hang)
for mat in bpy.data.materials:
    if not mat.use_nodes or not mat.node_tree:
        continue
    imgs = [n.image for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image]
    # Prefer diffuse / color / albedo / basecolor image
    color_img = None
    for im in imgs:
        n_low = im.name.lower()
        if any(k in n_low for k in ("col", "diff", "albedo", "base")) and "normal" not in n_low and "rough" not in n_low:
            color_img = im
            break
    if not color_img and imgs:
        color_img = imgs[0]

    mat.node_tree.nodes.clear()
    out = mat.node_tree.nodes.new("ShaderNodeOutputMaterial")
    bsdf = mat.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.65
    mat.node_tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    if color_img:
        if color_img.size[0] > 512 or color_img.size[1] > 512:
            color_img.scale(min(512, color_img.size[0]), min(512, color_img.size[1]))
        tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = color_img
        mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

ninja_meshes = [o for o in bpy.data.objects if o.type == 'MESH']
bpy.ops.object.select_all(action='DESELECT')
for m in ninja_meshes:
    m.select_set(True)
bpy.context.view_layer.objects.active = ninja_meshes[0]
bpy.ops.object.join()
ninja_obj = bpy.context.view_layer.objects.active
ninja_obj.name = "Ninja01_Mesh"
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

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
ninja_obj.select_set(True)
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.parent_set(type='ARMATURE_AUTO')

if arm.animation_data:
    arm.animation_data.use_nla = True

out_glb = r"c:\Users\juanc\Comunicaciones\fighter-ring\ninja_fighter.glb"
print("STARTING FAST GLTF EXPORT...")
bpy.ops.export_scene.gltf(
    filepath=out_glb,
    export_format='GLB',
    export_animations=True,
    export_nla_strips=True,
)
print("EXPORTED NINJA:", out_glb)
