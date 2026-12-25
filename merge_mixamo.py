import bpy
import os
import math

bpy.ops.wm.read_factory_settings(use_empty=True)

base_fbx = r"c:\Users\juanc\Downloads\Punching.fbx"
extra_fbxs = [
    ("BodyBlock", r"c:\Users\juanc\Downloads\Body Block.fbx"),
    ("PunchingBag", r"c:\Users\juanc\Downloads\Punching Bag.fbx"),
    ("Boxing", r"c:\Users\juanc\Downloads\Boxing.fbx"),
    ("PistolWalk", r"c:\Users\juanc\Downloads\Pistol Walk.fbx"),
    ("HitUppercut", r"c:\Users\juanc\Downloads\Receive Uppercut To The Face.fbx"),
    ("HurricaneKick", r"c:\Users\juanc\Downloads\Hurricane Kick.fbx"),
    ("Entry", r"c:\Users\juanc\Downloads\Entry.fbx"),
    ("Kicking", r"c:\Users\juanc\Downloads\Kicking.fbx"),
    ("KickingAlt", r"c:\Users\juanc\Downloads\Kicking (1).fbx"),
    ("RoundhouseKick", r"c:\Users\juanc\Downloads\Roundhouse Kick.fbx"),
    ("FlyingKick", r"c:\Users\juanc\Downloads\Flying Kick.fbx"),
    ("FightingIdle", r"c:\Users\juanc\Downloads\Fighting Idle.fbx"),
    ("Kicking3", r"c:\Users\juanc\Downloads\Kicking (2).fbx"),
    ("JumpOver", r"c:\Users\juanc\Downloads\Jump Over.fbx"),
    ("Backflip", r"c:\Users\juanc\Downloads\Backflip.fbx"),
    ("ForwardFlip", r"c:\Users\juanc\Downloads\Running Forward Flip.fbx"),
    ("PatadaNormal", r"c:\Users\juanc\Downloads\Patada normal.fbx"),
    ("Caida", r"c:\Users\juanc\Downloads\Caida .fbx"),
    ("PatadaBaja", r"c:\Users\juanc\Downloads\patada baja.fbx"),
    ("BarridoBajo", r"c:\Users\juanc\Downloads\Leg Sweep.fbx"),
    ("Agacharse", r"c:\Users\juanc\Downloads\agacharse.fbx"),
    ("BloqueoSuperior", r"c:\Users\juanc\Downloads\Body Block (1).fbx"),
    ("Fireball", r"c:\Users\juanc\Downloads\Fireball.fbx"),
    ("RibHit", r"c:\Users\juanc\Downloads\Rib Hit.fbx"),
    ("SweepFall", r"c:\Users\juanc\Downloads\Sweep Fall.fbx"),
    ("Shoryuken", r"c:\Users\juanc\Downloads\Surprise Uppercut.fbx"),
    ("MmaKick1", r"c:\Users\juanc\Downloads\Mma Kick.fbx"),
    ("MmaKick2", r"c:\Users\juanc\Downloads\Mma Kick (1).fbx"),
    ("DashForward", r"c:\Users\juanc\Downloads\Short Step Forward.fbx"),
    ("DashBack", r"c:\Users\juanc\Downloads\Step Backward.fbx"),
    ("WalkBack", r"c:\Users\juanc\Downloads\Jog Backward Diagonal.fbx"),
    ("FemaleActionPose", r"c:\Users\juanc\Downloads\Female Action Pose.fbx"),
    ("FallingBackDeath", r"c:\Users\juanc\Downloads\Falling Back Death.fbx"),
]

# 1. Import base character + Punching animation
bpy.ops.import_scene.fbx(filepath=base_fbx)
main_arm = bpy.data.objects.get("Armature")
if not main_arm:
    raise RuntimeError("No Armature found in base FBX")

if not main_arm.animation_data:
    main_arm.animation_data_create()

actions_by_name = {}
base_action = main_arm.animation_data.action
if base_action:
    base_action.name = "Punching"
    actions_by_name["Punching"] = base_action
    main_arm.animation_data.action = None

# 2. Import extra animations
for anim_name, fbx_path in extra_fbxs:
    if not os.path.exists(fbx_path):
        print(f"MISSING: {fbx_path}")
        continue
    before_objs = set(bpy.data.objects.keys())
    before_actions = set(bpy.data.actions.keys())

    bpy.ops.import_scene.fbx(filepath=fbx_path)

    new_objs = [bpy.data.objects[k] for k in bpy.data.objects.keys() if k not in before_objs]
    new_actions = [bpy.data.actions[k] for k in bpy.data.actions.keys() if k not in before_actions]

    if new_actions:
        act = new_actions[0]
        act.name = anim_name
        actions_by_name[anim_name] = act
        print(f"LOADED ACTION: {anim_name} frames={act.frame_range[:]}")
    else:
        print(f"NO ACTION IN: {fbx_path}")

    for obj in new_objs:
        bpy.data.objects.remove(obj, do_unlink=True)

# 3. Create BoxingWalk = lower body from PistolWalk + upper body from Boxing
def get_fcurves(action):
    layer = action.layers[0]
    strip = layer.strips[0]
    slot = action.slots[0]
    return strip.channelbag(slot).fcurves

def is_upper_body(data_path):
    upper_tokens = (
        "Spine", "Neck", "Head",
        "LeftShoulder", "LeftArm", "LeftForeArm", "LeftHand",
        "RightShoulder", "RightArm", "RightForeArm", "RightHand",
    )
    return any(tok in data_path for tok in upper_tokens)

if "PistolWalk" in actions_by_name and "FightingIdle" in actions_by_name:
    walk_act = actions_by_name["PistolWalk"]
    box_act = actions_by_name["FightingIdle"]

    bw_act = walk_act.copy()
    bw_act.name = "BoxingWalk"

    bw_fcurves = get_fcurves(bw_act)
    box_fcurves = get_fcurves(box_act)

    # Remove upper-body curves from PistolWalk copy
    to_remove = [fc for fc in bw_fcurves if is_upper_body(fc.data_path)]
    for fc in to_remove:
        bw_fcurves.remove(fc)

    # Sample upper-body curves from FightingIdle smoothly (ping-pong over frames 1..20 so loop is 100% seamless)
    w_start, w_end = int(walk_act.frame_range[0]), int(walk_act.frame_range[1])
    b_start = box_act.frame_range[0]

    for src_fc in box_fcurves:
        if not is_upper_body(src_fc.data_path):
            continue
        dst_fc = bw_fcurves.new(data_path=src_fc.data_path, index=src_fc.array_index)
        for frame in range(w_start, w_end + 1):
            t = (frame - w_start) / max(1, (w_end - w_start))
            b_frame = b_start + math.sin(t * math.pi) * 18.0
            val = src_fc.evaluate(b_frame)
            dst_fc.keyframe_points.insert(frame, val, options={'FAST'})
        dst_fc.update()

    actions_by_name["BoxingWalk"] = bw_act
    print(f"CREATED COMBINED ACTION: BoxingWalk frames={bw_act.frame_range[:]}")

# 3a-bis. Keep upper-body guard on WalkBack (Jog Backward Diagonal)
if "WalkBack" in actions_by_name and "FightingIdle" in actions_by_name:
    wb_act = actions_by_name["WalkBack"]
    box_act = actions_by_name["FightingIdle"]
    wb_fcurves = get_fcurves(wb_act)
    box_fcurves = get_fcurves(box_act)
    for fc in [f for f in wb_fcurves if is_upper_body(f.data_path)]:
        wb_fcurves.remove(fc)
    w_s, w_e = int(wb_act.frame_range[0]), int(wb_act.frame_range[1])
    b_s = box_act.frame_range[0]
    for src_fc in box_fcurves:
        if not is_upper_body(src_fc.data_path):
            continue
        dst_fc = wb_fcurves.new(data_path=src_fc.data_path, index=src_fc.array_index)
        for frame in range(w_s, w_e + 1):
            t = (frame - w_s) / max(1, (w_e - w_s))
            dst_fc.keyframe_points.insert(frame, src_fc.evaluate(b_s + math.sin(t * math.pi) * 18.0), options={'FAST'})
        dst_fc.update()
    print(f"UPDATED WalkBack with FightingIdle guard frames={wb_act.frame_range[:]}")

# 3a. Make Agacharse an athletic fighting crouch (lower body from Agacharse frames 5..20 + upper body guard from FightingIdle)
if "Agacharse" in actions_by_name and "FightingIdle" in actions_by_name:
    crouch_act = actions_by_name["Agacharse"]
    idle_act = actions_by_name["FightingIdle"]
    c_fcurves = get_fcurves(crouch_act)
    i_fcurves = get_fcurves(idle_act)

    # Trim frames 1..4 (too low / hands on floor) -> shift 5..20 to 1..16
    for fc in c_fcurves:
        kept = [(kp.co[0] - 4.0, kp.co[1]) for kp in fc.keyframe_points if kp.co[0] >= 5.0]
        fc.keyframe_points.clear()
        for fr, val in kept:
            fc.keyframe_points.insert(fr, val, options={'FAST'})
        fc.update()

    # Replace upper body with FightingIdle guard (pose at frame 1) so fists stay up protecting face
    for fc in [f for f in c_fcurves if is_upper_body(f.data_path)]:
        c_fcurves.remove(fc)

    i_start = idle_act.frame_range[0]
    for src_fc in i_fcurves:
        if not is_upper_body(src_fc.data_path):
            continue
        dst_fc = c_fcurves.new(data_path=src_fc.data_path, index=src_fc.array_index)
        val = src_fc.evaluate(i_start)
        for frame in range(1, 17):
            dst_fc.keyframe_points.insert(frame, val, options={'FAST'})
        dst_fc.update()
    print("UPDATED Agacharse: athletic crouch + upper guard")

# 3c. Create BloqueoInferior = crouched legs from Agacharse (frame 1) + blocking upper body from BloqueoSuperior (frame 18)
if "Agacharse" in actions_by_name and "BloqueoSuperior" in actions_by_name:
    crouch_act = actions_by_name["Agacharse"]
    blk_act = actions_by_name["BloqueoSuperior"]
    low_blk = crouch_act.copy()
    low_blk.name = "BloqueoInferior"
    lb_fcurves = get_fcurves(low_blk)
    c_fcurves = get_fcurves(crouch_act)
    b_fcurves = get_fcurves(blk_act)

    # Freeze lower body at frame 1 of trimmed Agacharse (full athletic crouch)
    for fc in lb_fcurves:
        if not is_upper_body(fc.data_path):
            val = fc.evaluate(1.0)
            fc.keyframe_points.clear()
            for fr in range(1, 17):
                fc.keyframe_points.insert(fr, val, options={'FAST'})
            fc.update()

    # Replace upper body with BloqueoSuperior's active block pose (around frame 18)
    for fc in [f for f in lb_fcurves if is_upper_body(f.data_path)]:
        lb_fcurves.remove(fc)

    for src_fc in b_fcurves:
        if not is_upper_body(src_fc.data_path):
            continue
        dst_fc = lb_fcurves.new(data_path=src_fc.data_path, index=src_fc.array_index)
        val = src_fc.evaluate(18.0)
        for frame in range(1, 17):
            dst_fc.keyframe_points.insert(frame, val, options={'FAST'})
        dst_fc.update()

    actions_by_name["BloqueoInferior"] = low_blk
    print("CREATED BloqueoInferior: crouch legs + upper block")

# 3d. Build Shoryuken: deep crouch coil (Agacharse) + smooth upward sweep into rising uppercut (Surprise Uppercut 40..60)
if "Shoryuken" in actions_by_name and "Agacharse" in actions_by_name and "FightingIdle" in actions_by_name:
    shoryu = actions_by_name["Shoryuken"]
    crouch_act = actions_by_name["Agacharse"]
    idle_act = actions_by_name["FightingIdle"]
    s_fcurves = get_fcurves(shoryu)
    c_fcurves = get_fcurves(crouch_act)
    i_fcurves = get_fcurves(idle_act)

    crouch_map = {(fc.data_path, fc.array_index): fc for fc in c_fcurves}
    idle_map = {(fc.data_path, fc.array_index): fc for fc in i_fcurves}

    # Snapshot original Surprise Uppercut curves so we can sample them cleanly
    orig_s = {}
    for fc in s_fcurves:
        orig_s[(fc.data_path, fc.array_index)] = [(kp.co[0], kp.co[1]) for kp in fc.keyframe_points]

    def sample_pts(pts, frame):
        if not pts:
            return 0.0
        if frame <= pts[0][0]:
            return pts[0][1]
        if frame >= pts[-1][0]:
            return pts[-1][1]
        for k in range(len(pts) - 1):
            f0, v0 = pts[k]
            f1, v1 = pts[k + 1]
            if f0 <= frame <= f1:
                t = (frame - f0) / max(1e-6, f1 - f0)
                return v0 + (v1 - v0) * t
        return pts[-1][1]

    def smoothstep(t):
        t = max(0.0, min(1.0, t))
        return t * t * (3.0 - 2.0 * t)

    def blend_quat(q0, q1, t):
        if sum(a * b for a, b in zip(q0, q1)) < 0.0:
            q1 = [-b for b in q1]
        q = [a + (b - a) * t for a, b in zip(q0, q1)]
        n = math.sqrt(sum(c * c for c in q)) or 1.0
        return [c / n for c in q]

    # Timeline (36 frames @ 30fps):
    #  1..8:  Sink from standing into deep crouch (Agacharse 16 -> 1) while coiling fist low (Surprise Uppercut 40)
    #  8..10: Hold deep coiled crouch on the ground
    # 10..16: Smoothly explode from deep crouch into rising uppercut (Surprise Uppercut 40..46)
    # 16..31: Rising uppercut & air apex (Surprise Uppercut 46..60)
    # 31..36: Smooth recovery back toward FightingIdle landing pose
    total_frames = 36
    i_start = idle_act.frame_range[0]

    # Group fcurves by data_path so rotation_quaternion is blended as a 4D unit quaternion
    by_dp = {}
    for fc in s_fcurves:
        by_dp.setdefault(fc.data_path, {})[fc.array_index] = fc

    for dp, comps in by_dp.items():
        upper = is_upper_body(dp)
        is_quat = dp.endswith("rotation_quaternion") and len(comps) == 4
        indices = sorted(comps.keys())

        def eval_map(fmap, fr):
            return [fmap[(dp, idx)].evaluate(fr) if (dp, idx) in fmap else None for idx in indices]

        def eval_orig(fr):
            return [sample_pts(orig_s.get((dp, idx), []), fr) for idx in indices]

        idle_vec = [i_fc.evaluate(i_start) if i_fc else o for i_fc, o in zip(
            [idle_map.get((dp, idx)) for idx in indices], eval_orig(60.0)
        )]
        coil_upper_vec = eval_orig(41.0)
        crouch_deep_vec = [c_fc.evaluate(1.0) if c_fc else o for c_fc, o in zip(
            [crouch_map.get((dp, idx)) for idx in indices], coil_upper_vec
        )]
        is_hips_loc = ("Hips" in dp and dp.endswith("location"))
        is_punch_arm = any(tok in dp for tok in ("RightArm", "RightForeArm", "RightHand"))
        if is_hips_loc and len(crouch_deep_vec) >= 2:
            crouch_deep_vec = [crouch_deep_vec[0], crouch_deep_vec[1] * 1.28, crouch_deep_vec[2]]

        def interp(v0, v1, t):
            if is_quat:
                return blend_quat(v0, v1, t)
            return [a + (b - a) * t for a, b in zip(v0, v1)]

        frames_vecs = []
        if is_quat and "RightArm" in dp and "RightForeArm" not in dp:
            peak_arm_vec = [0.508, -0.5576, 0.499, -0.4266]
        elif is_quat and "RightForeArm" in dp:
            peak_arm_vec = [0.985, 0.17, 0.0, 0.0]
        else:
            peak_arm_vec = eval_orig(49.0)
        for fr in range(1, total_frames + 1):
            if is_punch_arm:
                if fr <= 8:
                    vec = interp(idle_vec, coil_upper_vec, smoothstep((fr - 1) / 7.0))
                elif fr <= 10:
                    vec = coil_upper_vec
                elif fr <= 22:
                    vec = interp(coil_upper_vec, peak_arm_vec, smoothstep((fr - 10) / 12.0))
                elif fr <= 30:
                    vec = peak_arm_vec
                else:
                    vec = interp(peak_arm_vec, idle_vec, smoothstep((fr - 30) / 6.0))
            elif fr <= 8:
                t = smoothstep((fr - 1) / 7.0)
                if not upper and all(crouch_map.get((dp, idx)) for idx in indices):
                    c_fr = 16.0 - t * 15.0
                    vec = [crouch_map[(dp, idx)].evaluate(c_fr) for idx in indices]
                    if is_hips_loc and len(vec) >= 2:
                        vec[1] = vec[1] * (1.0 + 0.28 * t)
                else:
                    vec = interp(idle_vec, coil_upper_vec, t)
            elif fr <= 10:
                vec = crouch_deep_vec if (not upper and all(crouch_map.get((dp, idx)) for idx in indices)) else coil_upper_vec
            elif fr <= 17:
                # Smoothly sweep from deep crouch coil (frame 41) into rising uppercut (41..45)
                t = smoothstep((fr - 10) / 7.0)
                s_vec = eval_orig(41.0 + (fr - 10) * (4.0 / 7.0))
                base_vec = crouch_deep_vec if (not upper and all(crouch_map.get((dp, idx)) for idx in indices)) else coil_upper_vec
                vec = interp(base_vec, s_vec, t)
            elif fr <= 25:
                # Continue sweeping upward to full skyward uppercut peak (45..49)
                s_fr = 45.0 + (fr - 17) * (4.0 / 8.0)
                vec = eval_orig(s_fr)
            elif fr <= 30:
                # Hold uppercut apex while airborne (49..52)
                s_fr = 49.0 + (fr - 25) * (3.0 / 5.0)
                vec = eval_orig(s_fr)
            else:
                t = smoothstep((fr - 30) / 6.0)
                vec = interp(eval_orig(52.0 + (fr - 30) * (8.0 / 6.0)), idle_vec, t)
            frames_vecs.append((fr, vec))

        # Ensure continuous quaternion sign across all 36 frames
        if is_quat:
            for k in range(1, len(frames_vecs)):
                prev_q = frames_vecs[k - 1][1]
                curr_q = frames_vecs[k][1]
                if sum(a * b for a, b in zip(prev_q, curr_q)) < 0.0:
                    frames_vecs[k] = (frames_vecs[k][0], [-b for b in curr_q])

        for pos_i, idx in enumerate(indices):
            fc = comps[idx]
            fc.keyframe_points.clear()
            for fr, vec in frames_vecs:
                fc.keyframe_points.insert(fr, vec[pos_i], options={'FAST'})
            fc.update()

    print("CREATED Shoryuken: deep crouch coil + smooth rising uppercut")

# 3e. Build BarridoAgachado (crouched 360 spin sweep) & PatadaAgachada (crouched kick)
def blend_quat_vec(q0, q1, t):
    if sum(a * b for a, b in zip(q0, q1)) < 0.0:
        q1 = [-b for b in q1]
    q = [a + (b - a) * t for a, b in zip(q0, q1)]
    n = math.sqrt(sum(c * c for c in q)) or 1.0
    return [c / n for c in q]

def smooth_t(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)

if "Agacharse" in actions_by_name:
    crouch_act = actions_by_name["Agacharse"]

    csweep = crouch_act.copy()
    csweep.name = "BarridoAgachado"
    cs_fcurves = get_fcurves(csweep)
    by_dp = {}
    for fc in cs_fcurves:
        by_dp.setdefault(fc.data_path, {})[fc.array_index] = fc

    sweep_body_quats = {
        "Hips": [0.934, 0.2318, 0.0582, -0.2657],
        "Spine": [0.9992, 0.0292, 0.028, -0.0022],
        "LeftArm": [0.9263, 0.2392, -0.2484, 0.1521],
        "LeftForeArm": [0.99, 0.12, 0.0, 0.0],
        "RightArm": [0.8411, 0.188, -0.144, 0.4863],
        "RightLeg": [0.996, -0.08, 0.0, 0.0],
    }
    rul_start = [0.8109, 0.5131, 0.2309, -0.1609]
    rul_mid = [0.6582, 0.7521, 0.0317, 0.0102]
    rul_end = [0.5462, 0.8061, -0.1535, 0.1684]

    # Timeline (26 frames @ 30fps):
    #  1..4:  Drop into low SF6 sweep posture (left hand down, right leg cocked wide)
    #  4..14: Slice right leg across the front (Start -> Mid -> End) while staying low
    # 14..26: Retract leg and return cleanly to Agacharse crouch guard
    for dp, comps in by_dp.items():
        is_quat = dp.endswith("rotation_quaternion") and len(comps) == 4
        indices = sorted(comps.keys())
        crouch_pose = [comps[idx].evaluate(1.0) for idx in indices]

        matched_q = None
        is_rul = False
        if is_quat:
            if ':RightUpLeg"' in dp:
                is_rul = True
            else:
                for bname, qval in sweep_body_quats.items():
                    if f':{bname}"' in dp:
                        matched_q = qval
                        break

        def mix(v0, v1, t):
            return blend_quat_vec(v0, v1, t) if is_quat else [a + (b - a) * t for a, b in zip(v0, v1)]

        frames_vecs = []
        for fr in range(1, 27):
            if is_rul:
                if fr <= 5:
                    vec = mix(crouch_pose, rul_start, smooth_t((fr - 1) / 4.0))
                elif fr <= 10:
                    vec = mix(rul_start, rul_mid, (fr - 5) / 5.0)
                elif fr <= 15:
                    vec = mix(rul_mid, rul_end, (fr - 10) / 5.0)
                else:
                    vec = mix(rul_end, crouch_pose, smooth_t((fr - 15) / 11.0))
            elif matched_q is not None:
                if fr <= 5:
                    vec = mix(crouch_pose, matched_q, smooth_t((fr - 1) / 4.0))
                elif fr <= 15:
                    vec = list(matched_q)
                else:
                    vec = mix(matched_q, crouch_pose, smooth_t((fr - 15) / 11.0))
            else:
                vec = list(crouch_pose)
            frames_vecs.append((fr, vec))

        if is_quat:
            for k in range(1, len(frames_vecs)):
                if sum(a * b for a, b in zip(frames_vecs[k - 1][1], frames_vecs[k][1])) < 0.0:
                    frames_vecs[k] = (frames_vecs[k][0], [-b for b in frames_vecs[k][1]])

        for pos_i, idx in enumerate(indices):
            fc = comps[idx]
            fc.keyframe_points.clear()
            for fr, vec in frames_vecs:
                fc.keyframe_points.insert(fr, vec[pos_i], options={'FAST'})
            fc.update()

    actions_by_name["BarridoAgachado"] = csweep
    print("CREATED BarridoAgachado: SF6 Guile low hand-planted sweep")

if "Agacharse" in actions_by_name and "FemaleActionPose" in actions_by_name:
    crouch_act = actions_by_name["Agacharse"]
    pose_act = actions_by_name["FemaleActionPose"]
    p_map = {(fc.data_path, fc.array_index): fc for fc in get_fcurves(pose_act)}

    ckick = crouch_act.copy()
    ckick.name = "PatadaAgachada"
    ck_fcurves = get_fcurves(ckick)
    by_dp = {}
    for fc in ck_fcurves:
        by_dp.setdefault(fc.data_path, {})[fc.array_index] = fc

    p_frame = pose_act.frame_range[0]
    for dp, comps in by_dp.items():
        is_quat = dp.endswith("rotation_quaternion") and len(comps) == 4
        indices = sorted(comps.keys())
        crouch_pose = [comps[idx].evaluate(1.0) for idx in indices]
        if is_quat and ':LeftUpLeg"' in dp:
            pose_target = [0.9463, 0.1354, -0.1641, 0.2433]
        elif is_quat and ':LeftLeg"' in dp:
            pose_target = [0.998, -0.05, 0.0, 0.0]
        else:
            pose_target = [p_map[(dp, idx)].evaluate(p_frame) if (dp, idx) in p_map else crouch_pose[p] for p, idx in enumerate(indices)]

        def mix(v0, v1, t):
            return blend_quat_vec(v0, v1, t) if is_quat else [a + (b - a) * t for a, b in zip(v0, v1)]

        frames_vecs = []
        for fr in range(1, 18):
            if fr <= 5:
                vec = mix(crouch_pose, pose_target, smooth_t((fr - 1) / 4.0))
            elif fr <= 9:
                vec = list(pose_target)
            else:
                vec = mix(pose_target, crouch_pose, smooth_t((fr - 9) / 8.0))
            frames_vecs.append((fr, vec))

        if is_quat:
            for k in range(1, len(frames_vecs)):
                if sum(a * b for a, b in zip(frames_vecs[k - 1][1], frames_vecs[k][1])) < 0.0:
                    frames_vecs[k] = (frames_vecs[k][0], [-b for b in frames_vecs[k][1]])

        for pos_i, idx in enumerate(indices):
            fc = comps[idx]
            fc.keyframe_points.clear()
            for fr, vec in frames_vecs:
                fc.keyframe_points.insert(fr, vec[pos_i], options={'FAST'})
            fc.update()

    actions_by_name["PatadaAgachada"] = ckick
    print("CREATED PatadaAgachada: Agacharse <-> FemaleActionPose front kick")

# 3f. Build SaltoVertical: athletic takeoff coil -> airborne knee tuck -> soft landing
if "FightingIdle" in actions_by_name and "Agacharse" in actions_by_name:
    idle_act = actions_by_name["FightingIdle"]
    crouch_act = actions_by_name["Agacharse"]
    c_map = {(fc.data_path, fc.array_index): fc for fc in get_fcurves(crouch_act)}

    vjump = idle_act.copy()
    vjump.name = "SaltoVertical"
    vj_fcurves = get_fcurves(vjump)
    by_dp = {}
    for fc in vj_fcurves:
        by_dp.setdefault(fc.data_path, {})[fc.array_index] = fc

    tuck_quats = {
        "RightUpLeg": [0.8841, 0.44, 0.0448, -0.1502],
        "RightLeg": [0.5865, -0.8064, -0.0577, -0.0407],
        "LeftUpLeg": [-0.8743, -0.4046, 0.1286, -0.2343],
        "LeftLeg": [0.5954, -0.7987, 0.0776, 0.0313],
    }

    for dp, comps in by_dp.items():
        is_quat = dp.endswith("rotation_quaternion") and len(comps) == 4
        indices = sorted(comps.keys())
        idle_pose = [comps[idx].evaluate(idle_act.frame_range[0]) for idx in indices]
        crouch_pose = [c_map[(dp, idx)].evaluate(1.0) if (dp, idx) in c_map else idle_pose[p] for p, idx in enumerate(indices)]

        def mix(v0, v1, t):
            return blend_quat_vec(v0, v1, t) if is_quat else [a + (b - a) * t for a, b in zip(v0, v1)]

        # 50% crouch for takeoff/landing spring
        spring_pose = mix(idle_pose, crouch_pose, 0.45)

        tuck_pose = None
        if is_quat:
            for bname, qval in tuck_quats.items():
                if f':{bname}"' in dp:
                    tuck_pose = qval
                    break
        if tuck_pose is None:
            tuck_pose = list(idle_pose)

        frames_vecs = []
        for fr in range(1, 25):
            if fr <= 3:
                vec = mix(idle_pose, spring_pose, smooth_t((fr - 1) / 2.0))
            elif fr <= 9:
                vec = mix(spring_pose, tuck_pose, smooth_t((fr - 3) / 6.0))
            elif fr <= 15:
                vec = list(tuck_pose)
            elif fr <= 21:
                vec = mix(tuck_pose, spring_pose, smooth_t((fr - 15) / 6.0))
            else:
                vec = mix(spring_pose, idle_pose, smooth_t((fr - 21) / 3.0))
            frames_vecs.append((fr, vec))

        if is_quat:
            for k in range(1, len(frames_vecs)):
                if sum(a * b for a, b in zip(frames_vecs[k - 1][1], frames_vecs[k][1])) < 0.0:
                    frames_vecs[k] = (frames_vecs[k][0], [-b for b in frames_vecs[k][1]])

        for pos_i, idx in enumerate(indices):
            fc = comps[idx]
            fc.keyframe_points.clear()
            for fr, vec in frames_vecs:
                fc.keyframe_points.insert(fr, vec[pos_i], options={'FAST'})
            fc.update()

    actions_by_name["SaltoVertical"] = vjump
    print("CREATED SaltoVertical: takeoff spring + airborne knee tuck + landing")

# 3b. Strip horizontal root motion (X/Z on Hips) from jumps/kicks so Three.js controls ring position
def strip_hips_xz(action):
    for fc in get_fcurves(action):
        if "Hips" in fc.data_path and fc.data_path.endswith("location") and fc.array_index in (0, 2):
            for kp in fc.keyframe_points:
                kp.co[1] = 0.0
                kp.handle_left[1] = 0.0
                kp.handle_right[1] = 0.0
            fc.update()

def trim_action(action, start_frame, end_frame):
    for fc in get_fcurves(action):
        kept = [(kp.co[0] - (start_frame - 1.0), kp.co[1]) for kp in fc.keyframe_points if start_frame <= kp.co[0] <= end_frame]
        fc.keyframe_points.clear()
        for fr, val in kept:
            fc.keyframe_points.insert(fr, val, options={'FAST'})
        fc.update()

# 3g. Lower Leg Sweep (BarridoBajo) kicking leg to skim the floor (a ras del suelo) while keeping the 360 body spin
if "BarridoBajo" in actions_by_name and main_arm:
    import mathutils
    bs_act = actions_by_name["BarridoBajo"]
    main_arm.animation_data.action = bs_act
    mw = main_arm.matrix_world
    inv3 = mw.inverted().to_3x3()
    rul = main_arm.pose.bones["mixamorig:RightUpLeg"]
    rf = main_arm.pose.bones["mixamorig:RightFoot"]

    new_rul_quats = {}
    for fr in range(30, 61):
        bpy.context.scene.frame_set(fr)
        rul_w = mw @ rul.head
        rf_w = mw @ rf.head
        if rf_w.z > 0.16:
            target_w = mathutils.Vector((rf_w.x, rf_w.y, 0.04))
            t_dir = (inv3 @ (target_w - rul_w)).normalized()
            c_dir = (rf.head - rul.head).normalized()
            rot = c_dir.rotation_difference(t_dir).to_matrix().to_4x4()
            m = rul.matrix.copy()
            loc = m.to_translation()
            m.translation = (0, 0, 0)
            m = rot @ m
            m.translation = loc
            rul.matrix = m
            bpy.context.view_layer.update()
        new_rul_quats[fr] = list(rul.rotation_quaternion)

    main_arm.animation_data.action = None
    bs_fcurves = get_fcurves(bs_act)
    rul_comps = {fc.array_index: fc for fc in bs_fcurves if ':RightUpLeg"' in fc.data_path and fc.data_path.endswith("rotation_quaternion")}
    if len(rul_comps) == 4:
        for fr, q in new_rul_quats.items():
            prev_q = [rul_comps[i].evaluate(fr - 1) for i in range(4)]
            if sum(a * b for a, b in zip(prev_q, q)) < 0.0:
                q = [-c for c in q]
            for i in range(4):
                rul_comps[i].keyframe_points.insert(fr, q[i], options={'REPLACE'})
        for i in range(4):
            rul_comps[i].update()
    trim_action(bs_act, 16.0, 64.0)
    print("UPDATED BarridoBajo: Leg Sweep lowered a ras del suelo")

# Trim running approach from ForwardFlip and dead standing frames from Backflip
if "ForwardFlip" in actions_by_name:
    trim_action(actions_by_name["ForwardFlip"], 6.0, 34.0)
if "Backflip" in actions_by_name:
    trim_action(actions_by_name["Backflip"], 28.0, 88.0)

for name in ["BoxingWalk", "WalkBack", "DashForward", "DashBack", "MmaKick1", "MmaKick2", "FallingBackDeath", "JumpOver", "SaltoVertical", "Backflip", "ForwardFlip", "FlyingKick", "HurricaneKick", "Caida", "BarridoBajo", "BarridoAgachado", "Agacharse", "PatadaAgachada", "BloqueoSuperior", "Fireball", "RibHit", "SweepFall", "Shoryuken"]:
    if name in actions_by_name:
        strip_hips_xz(actions_by_name[name])

# 4. Push desired actions to NLA tracks (exclude raw PistolWalk so GLB stays clean)
export_names = ["Punching", "BodyBlock", "PunchingBag", "Boxing", "BoxingWalk", "WalkBack", "DashForward", "DashBack", "MmaKick1", "MmaKick2", "FallingBackDeath", "HitUppercut", "HurricaneKick", "Entry", "Kicking", "KickingAlt", "RoundhouseKick", "FlyingKick", "FightingIdle", "Kicking3", "JumpOver", "SaltoVertical", "Backflip", "ForwardFlip", "PatadaNormal", "Caida", "PatadaBaja", "PatadaAgachada", "BarridoBajo", "BarridoAgachado", "Agacharse", "BloqueoSuperior", "Fireball", "RibHit", "SweepFall", "BloqueoInferior", "Shoryuken"]
def export_character_glb(char_fbx, out_glb, hide_tokens=()):
    # Remove previous scene objects (keep bpy.data.actions intact)
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    bpy.ops.import_scene.fbx(filepath=char_fbx)
    arm = next((o for o in bpy.data.objects if o.type == 'ARMATURE'), None)
    if not arm:
        raise RuntimeError(f"No armature in {char_fbx}")

    # Normalize bone & vertex group names (e.g. mixamorig1: -> mixamorig:)
    for b in arm.data.bones:
        if ":" in b.name and not b.name.startswith("mixamorig:"):
            b.name = "mixamorig:" + b.name.split(":", 1)[1]

    for obj in list(bpy.data.objects):
        if obj.type == 'MESH':
            if any(tok in obj.name for tok in hide_tokens):
                bpy.data.objects.remove(obj, do_unlink=True)
                continue
            for vg in obj.vertex_groups:
                if ":" in vg.name and not vg.name.startswith("mixamorig:"):
                    vg.name = "mixamorig:" + vg.name.split(":", 1)[1]

    if not arm.animation_data:
        arm.animation_data_create()
    arm.animation_data.action = None
    for tr in list(arm.animation_data.nla_tracks):
        arm.animation_data.nla_tracks.remove(tr)

    for name in export_names:
        act = actions_by_name.get(name)
        if not act:
            continue
        track = arm.animation_data.nla_tracks.new()
        track.name = name
        track.strips.new(name, int(act.frame_range[0]), act)

    bpy.ops.export_scene.gltf(
        filepath=out_glb,
        export_format="GLB",
        export_animations=True,
        export_nla_strips=True,
    )
    print("EXPORTED CHARACTER:", out_glb)

export_character_glb(
    r"c:\Users\juanc\Downloads\Ch44_nonPBR.fbx",
    r"c:\Users\juanc\Comunicaciones\fighter-ring\p1_fighter.glb",
    hide_tokens=("Cube",),
)
export_character_glb(
    r"c:\Users\juanc\Downloads\Vanguard By T. Choonyung.fbx",
    r"c:\Users\juanc\Comunicaciones\fighter-ring\p2_fighter.glb",
)
