import bpy
import math
import mathutils

def clean_materials():
    for mat in bpy.data.materials:
        if not mat.use_nodes or not mat.node_tree:
            continue
        imgs = [n.image for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image]
        color_img = None
        bad_keys = ("normal", "rough", "bump", "height", "ao", "ambient", "metallic", "opacity", "specular", "edge", "scatter", "alpha")
        for prio in (("base_color", "basecolor", "albedo", "diffuse"), ("base", "col", "diff")):
            for im in imgs:
                n_low = im.name.lower()
                if any(k in n_low for k in prio) and not any(b in n_low for b in bad_keys):
                    color_img = im
                    break
            if color_img:
                break
        if not color_img and imgs:
            for im in imgs:
                if not any(b in im.name.lower() for b in bad_keys):
                    color_img = im
                    break
        mat.node_tree.nodes.clear()
        out = mat.node_tree.nodes.new("ShaderNodeOutputMaterial")
        bsdf = mat.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Roughness"].default_value = 0.55
        mat.node_tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        if color_img:
            if color_img.size[0] > 512 or color_img.size[1] > 512:
                color_img.scale(min(512, color_img.size[0]), min(512, color_img.size[1]))
            tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
            tex.image = color_img
            mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

def import_ch44_armature():
    before_objs = set(bpy.data.objects.keys())
    bpy.ops.import_scene.gltf(filepath=r"c:\Users\juanc\Comunicaciones\fighter-ring\p1_fighter.glb")
    new_objs = [bpy.data.objects[k] for k in bpy.data.objects.keys() if k not in before_objs]
    arm = next((o for o in new_objs if o.type == 'ARMATURE'), None)
    ch44_meshes = [o for o in new_objs if o.type == 'MESH']
    if arm.animation_data:
        arm.animation_data.use_nla = False
        arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()
    return arm, ch44_meshes

def rig_ninja_with_posed_ch44(blend_path, out_glb):
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    clean_materials()

    for o in list(bpy.data.objects):
        if o.type == 'ARMATURE' or o.name.startswith("Icosphere"):
            bpy.data.objects.remove(o, do_unlink=True)

    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    for m in meshes:
        m.modifiers.clear()
        m.vertex_groups.clear()

    bpy.ops.object.select_all(action='DESELECT')
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    target_obj = bpy.context.view_layer.objects.active
    target_obj.name = "Fighter_Mesh"
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    arm, ch44_meshes = import_ch44_armature()

    # Pose Ch44 arms down ~28 deg so Ch44 hands match Ninja01's A-pose arms (z~1.12, x~+-0.78)
    for bname, angle_deg in (("mixamorig:LeftArm", 28.0), ("mixamorig:RightArm", -28.0)):
        pb = arm.pose.bones.get(bname)
        if pb:
            pb.rotation_mode = 'XYZ'
            # Rotate in local bone space; check world direction by rotating around world Y
            mat_world = arm.matrix_world @ pb.matrix
            rot_world = mathutils.Matrix.Rotation(math.radians(angle_deg), 4, 'Y')
            new_world = rot_world @ mat_world
            pb.matrix = arm.matrix_world.inverted() @ new_world
    bpy.context.view_layer.update()

    # Apply Armature modifier on Ch44 meshes while posed, then join as weight source
    for cm in ch44_meshes:
        bpy.ops.object.select_all(action='DESELECT')
        cm.select_set(True)
        bpy.context.view_layer.objects.active = cm
        for mod in list(cm.modifiers):
            if mod.type == 'ARMATURE':
                bpy.ops.object.modifier_apply(modifier=mod.name)

    bpy.ops.object.select_all(action='DESELECT')
    for cm in ch44_meshes:
        cm.select_set(True)
    bpy.context.view_layer.objects.active = ch44_meshes[0]
    if len(ch44_meshes) > 1:
        bpy.ops.object.join()
    src_obj = bpy.context.view_layer.objects.active

    # Transfer vertex groups from posed Ch44 -> Ninja01
    dt = target_obj.modifiers.new(name="WeightTransfer", type='DATA_TRANSFER')
    dt.object = src_obj
    dt.use_vert_data = True
    dt.data_types_verts = {'VGROUP_WEIGHTS'}
    dt.vert_mapping = 'POLYINTERP_NEAREST'
    bpy.ops.object.select_all(action='DESELECT')
    target_obj.select_set(True)
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.datalayout_transfer(modifier="WeightTransfer")
    bpy.ops.object.modifier_apply(modifier="WeightTransfer")

    # Reset Ch44 Armature back to rest pose for export
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()

    bpy.data.objects.remove(src_obj, do_unlink=True)

    # Clean up weights (limit 4 bones/vert, normalize)
    bpy.ops.object.mode_set(mode='WEIGHT_PAINT')
    bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)
    bpy.ops.object.mode_set(mode='OBJECT')

    target_obj.parent = arm
    target_obj.matrix_parent_inverse = arm.matrix_world.inverted()
    arm_mod = target_obj.modifiers.new(name="Armature", type='ARMATURE')
    arm_mod.object = arm

    if arm.animation_data:
        arm.animation_data.use_nla = True

    bpy.ops.export_scene.gltf(
        filepath=out_glb,
        export_format='GLB',
        export_animations=True,
        export_nla_strips=True,
    )
    print("EXPORTED NINJA GLB:", out_glb, "vgroups:", len(target_obj.vertex_groups))

def rig_mutant_with_native_weights(blend_path, out_glb):
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    clean_materials()

    # Drop Club and helper objects
    for o in list(bpy.data.objects):
        if o.name in ("Club",) or o.name.startswith("Icosphere"):
            bpy.data.objects.remove(o, do_unlink=True)

    # Clear mutant's own Armature pose so meshes sit in clean rest T-pose, then remove Armature
    old_arm = next((o for o in bpy.data.objects if o.type == 'ARMATURE'), None)
    if old_arm:
        if old_arm.animation_data:
            old_arm.animation_data.action = None
        for pb in old_arm.pose.bones:
            pb.location = (0, 0, 0)
            pb.rotation_quaternion = (1, 0, 0, 0)
            pb.rotation_euler = (0, 0, 0)
            pb.scale = (1, 1, 1)
        bpy.context.view_layer.update()

    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    for m in meshes:
        for mod in list(m.modifiers):
            if mod.type == 'ARMATURE':
                m.modifiers.remove(mod)
        m.parent = None

    if old_arm:
        bpy.data.objects.remove(old_arm, do_unlink=True)

    bpy.ops.object.select_all(action='DESELECT')
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    target_obj = bpy.context.view_layer.objects.active
    target_obj.name = "Fighter_Mesh"
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Scale Mutant to 1.78m tall, feet at Z=0
    pts = [v.co for v in target_obj.data.vertices]
    min_z = min(p.z for p in pts)
    max_z = max(p.z for p in pts)
    s = 1.78 / max(1e-4, (max_z - min_z))
    target_obj.scale = (s, s, s)
    target_obj.location = (0, 0, -min_z * s)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    target_obj.vertex_groups.clear()

    arm, ch44_meshes = import_ch44_armature()

    # Apply Armature on Ch44 weight-source and stretch X slightly (1.32x) so Ch44 hands match Mutant's wide arm-span
    for cm in ch44_meshes:
        bpy.ops.object.select_all(action='DESELECT')
        cm.select_set(True)
        bpy.context.view_layer.objects.active = cm
        for mod in list(cm.modifiers):
            if mod.type == 'ARMATURE':
                bpy.ops.object.modifier_apply(modifier=mod.name)

    bpy.ops.object.select_all(action='DESELECT')
    for cm in ch44_meshes:
        cm.select_set(True)
    bpy.context.view_layer.objects.active = ch44_meshes[0]
    if len(ch44_meshes) > 1:
        bpy.ops.object.join()
    src_obj = bpy.context.view_layer.objects.active
    src_obj.scale.x *= 1.32
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    # Transfer vertex groups from stretched Ch44 -> Mutant
    dt = target_obj.modifiers.new(name="WeightTransfer", type='DATA_TRANSFER')
    dt.object = src_obj
    dt.use_vert_data = True
    dt.data_types_verts = {'VGROUP_WEIGHTS'}
    dt.vert_mapping = 'POLYINTERP_NEAREST'
    bpy.ops.object.select_all(action='DESELECT')
    target_obj.select_set(True)
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.datalayout_transfer(modifier="WeightTransfer")
    bpy.ops.object.modifier_apply(modifier="WeightTransfer")

    bpy.data.objects.remove(src_obj, do_unlink=True)

    bpy.ops.object.mode_set(mode='WEIGHT_PAINT')
    bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)
    bpy.ops.object.mode_set(mode='OBJECT')

    target_obj.parent = arm
    target_obj.matrix_parent_inverse = arm.matrix_world.inverted()
    arm_mod = target_obj.modifiers.new(name="Armature", type='ARMATURE')
    arm_mod.object = arm

    if arm.animation_data:
        arm.animation_data.use_nla = True

    bpy.ops.export_scene.gltf(
        filepath=out_glb,
        export_format='GLB',
        export_animations=True,
        export_nla_strips=True,
    )
    print("EXPORTED MUTANT GLB:", out_glb, "vgroups:", len(target_obj.vertex_groups))

rig_ninja_with_posed_ch44(
    r"c:\Users\juanc\Comunicaciones\fighter-ring\assets\ninja01\Ninja01.blend",
    r"c:\Users\juanc\Comunicaciones\fighter-ring\ninja_fighter.glb",
)
rig_mutant_with_native_weights(
    r"c:\Users\juanc\Comunicaciones\fighter-ring\assets\mutant\source\bug.blend",
    r"c:\Users\juanc\Comunicaciones\fighter-ring\mutant_fighter.glb",
)
