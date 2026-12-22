"""Build the PICO Dev Board in Blender from build/render/board.json + textures, and render it.

    blender -b --factory-startup -P tools/render/build_board.py -- \
        --data build/render --out docs/images/renders --views hero,top,bottom --res 3840 --samples 256

Board geometry, hole and part positions, footprint extents and part heights come from the EasyEDA
PCB (via make_textures.py). Part bodies are simple parametric models sized from the EasyEDA 3D
model names (e.g. "C0805_L2.0-W1.3-H1.3"); markings on chips are not drawn because they are not
in the design files. Assumptions are listed in ASSUMED below and printed in the render log.
"""
import argparse
import json
import math
import os
import re
import sys

import bmesh
import bpy
from mathutils import Vector

ASSUMED = {
    "board_thickness_mm": "1.6 (not in PCB file)",
    "usb_c_height_mm": "3.2 (model height not in PCB file)",
    "header_body_mm": "2.54 x 2.5 plastic, pins 0.64 sq, 6 mm below body (standard 2.54 mm male header)",
    "tact_switch": "6x6 mm base 3.5 mm, plunger to 5.0 mm (from model name H5.0)",
}

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--data", default="build/render")
ap.add_argument("--out", default="docs/images/renders")
ap.add_argument("--views", default="hero")
ap.add_argument("--res", type=int, default=960)
ap.add_argument("--samples", type=int, default=32)
ap.add_argument("--suffix", default="")
ap.add_argument("--save-blend", default="")
A = ap.parse_args(argv)

DATA = os.path.abspath(A.data)
B = json.load(open(os.path.join(DATA, "board.json"), encoding="utf-8"))
W, H = B["size_mm"]
T = B["thickness_mm"]
MM = 0.001


def P(x, y, z=0.0):
    """board mm (x right, y down, z up from board bottom) -> Blender metres."""
    return Vector((x * MM, -y * MM, z * MM))


# ---------------------------------------------------------------------------- scene
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system = "METRIC"
sc.render.engine = "CYCLES"
sc.cycles.samples = A.samples
sc.cycles.use_denoising = True
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "HIP", "ONEAPI"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
            if any(d.type == kind for d in prefs.devices):
                for d in prefs.devices:
                    d.use = d.type == kind
                sc.cycles.device = "GPU"
                print("GPU:", kind)
                break
        except TypeError:
            continue
except Exception as e:  # noqa: BLE001
    print("GPU setup failed, using CPU:", e)

coll = sc.collection


def link(obj):
    coll.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------- materials
def mat_principled(name, color, metallic=0.0, rough=0.5, coat=0.0, transmission=0.0, ior=1.45):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    if coat:
        b.inputs["Coat Weight"].default_value = coat
    if transmission:
        b.inputs["Transmission Weight"].default_value = transmission
        b.inputs["IOR"].default_value = ior
    return m


def srgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c)


def mat_board(side):
    m = bpy.data.materials.new(f"pcb_{side}")
    m.use_nodes = True
    nt = m.node_tree
    N, Lk = nt.nodes, nt.links
    bsdf = N["Principled BSDF"]

    def tex(name, noncolor):
        n = N.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(os.path.join(DATA, f"{side}_{name}.png"))
        n.interpolation = "Cubic"
        if noncolor:
            n.image.colorspace_settings.name = "Non-Color"
        return n

    col, met, silk = tex("color", False), tex("metal", True), tex("silk", True)
    Lk.new(col.outputs["Color"], bsdf.inputs["Base Color"])
    Lk.new(met.outputs["Color"], bsdf.inputs["Metallic"])
    # roughness: mask 0.45 (satin LPI, keeps black reading black), metal 0.22, silk 0.75
    r1 = N.new("ShaderNodeMix"); r1.data_type = "FLOAT"
    r1.inputs["A"].default_value = 0.45; r1.inputs["B"].default_value = 0.22
    Lk.new(met.outputs["Color"], r1.inputs["Factor"])
    r2 = N.new("ShaderNodeMix"); r2.data_type = "FLOAT"
    Lk.new(r1.outputs["Result"], r2.inputs["A"]); r2.inputs["B"].default_value = 0.75
    Lk.new(silk.outputs["Color"], r2.inputs["Factor"])
    Lk.new(r2.outputs["Result"], bsdf.inputs["Roughness"])
    # lower dielectric reflectance on the mask so it does not mirror the lit backdrop (reads black, not grey-green)
    bsdf.inputs["Specular IOR Level"].default_value = 0.22
    bsdf.inputs["Coat Weight"].default_value = 0.08
    bsdf.inputs["Coat Roughness"].default_value = 0.3
    # silk and pads stand slightly proud of the mask
    add = N.new("ShaderNodeMath"); add.operation = "ADD"
    Lk.new(silk.outputs["Color"], add.inputs[0]); Lk.new(met.outputs["Color"], add.inputs[1])
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.35
    bump.inputs["Distance"].default_value = 0.00003
    Lk.new(add.outputs["Value"], bump.inputs["Height"])
    Lk.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


M = {
    "top": mat_board("top"), "bottom": mat_board("bottom"),
    "edge": mat_principled("fr4_edge", srgb("#3B3626"), rough=0.8),
    "epoxy": mat_principled("epoxy", srgb("#151515"), rough=0.45),
    "epoxy_matte": mat_principled("epoxy_matte", srgb("#1A1A1A"), rough=0.7),
    "tin": mat_principled("tin", srgb("#D7D9DB"), metallic=1.0, rough=0.25),
    "steel": mat_principled("steel", srgb("#C9CCD0"), metallic=1.0, rough=0.3),
    "gold": mat_principled("gold", srgb("#E2B85C"), metallic=1.0, rough=0.2),
    "ceramic": mat_principled("ceramic", srgb("#9C7B55"), rough=0.6),
    "res_top": mat_principled("res_top", srgb("#121212"), rough=0.6),
    "led_body": mat_principled("led_body", srgb("#F1F0EA"), rough=0.5),
    "led_lens": mat_principled("led_lens", srgb("#F6EFD2"), rough=0.05, transmission=0.9, ior=1.5),
    "die": mat_principled("die", srgb("#555A66"), metallic=0.6, rough=0.3),
    "plastic_black": mat_principled("plastic_black", srgb("#141414"), rough=0.55),
    "white_mark": mat_principled("white_mark", srgb("#CFCFCF"), rough=0.6),
    "floor": mat_principled("floor", srgb("#ECECEC"), rough=0.6),
}


# ---------------------------------------------------------------------------- geometry helpers
def box(name, x, y, z, sx, sy, sz, mat, bevel=0.0):
    """Axis-aligned box: centre (x, y) in board mm, bottom at z mm, size in mm."""
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.active_object
    o.name = name
    o.scale = (sx * MM, sy * MM, sz * MM)
    o.location = P(x, y, z + sz / 2)
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(M[mat])
    if bevel:
        mod = o.modifiers.new("bevel", "BEVEL")
        mod.width = bevel * MM
        mod.segments = 3
        mod.limit_method = "ANGLE"
    return o


def cyl(name, x, y, z, r, h, mat, verts=48):
    bpy.ops.mesh.primitive_cylinder_add(radius=r * MM, depth=h * MM, vertices=verts)
    o = bpy.context.active_object
    o.name = name
    o.location = P(x, y, z + h / 2)
    o.data.materials.append(M[mat])
    return o


def cone(name, x, y, z, r1, r2, h, mat):
    bpy.ops.mesh.primitive_cone_add(radius1=r1 * MM, radius2=r2 * MM, depth=h * MM, vertices=32)
    o = bpy.context.active_object
    o.name = name
    o.location = P(x, y, z + h / 2)
    o.data.materials.append(M[mat])
    bpy.ops.object.shade_smooth()
    return o


# ---------------------------------------------------------------------------- board
def build_board():
    me = bpy.data.meshes.new("pcb")
    bm = bmesh.new()
    pts = B["outline_mm"]
    if math.dist(pts[0], pts[-1]) < 1e-3:
        pts = pts[:-1]
    vs = [bm.verts.new(P(x, y, 0)) for x, y in pts]
    f = bm.faces.new(vs)
    bmesh.ops.recalc_face_normals(bm, faces=[f])
    if f.normal.z > 0:
        f.normal_flip()
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    top_verts = [e for e in ext["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=top_verts, vec=Vector((0, 0, T * MM)))
    bm.to_mesh(me)
    bm.free()
    o = link(bpy.data.objects.new("PCB", me))
    for k in ("top", "bottom", "edge"):
        me.materials.append(M[k])
    # mounting holes and through-hole pad holes
    cutters = []
    for h in B["holes_mm"]:
        cutters.append(cyl("hole", h["x"], h["y"], -1, h["r"], T + 2, "edge"))
    for p in B["parts"]:
        for pad in p["pads"]:
            if pad["hole_r"] > 0:
                cutters.append(cyl("phole", pad["x"], pad["y"], -1, pad["hole_r"], T + 2, "edge", 24))
    for c in cutters:
        mod = o.modifiers.new("hole", "BOOLEAN")
        mod.object = c
        mod.operation = "DIFFERENCE"
        mod.solver = "EXACT"
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(c)
    # materials + UVs by face orientation
    me = o.data
    while me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])
    uv = me.uv_layers.new(name="UV")
    uv.active = True
    uv.active_render = True
    for poly in me.polygons:
        nz = poly.normal.z
        poly.material_index = 0 if nz > 0.9 else 1 if nz < -0.9 else 2
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = ((v.x / MM) / W, 1 - (-v.y / MM) / H)
    return o


# ---------------------------------------------------------------------------- parts
def dims(model):
    g = lambda k: (float(m.group(1)) if (m := re.search(rf"[-_]{k}(\d+(?:\.\d+)?)", model)) else None)
    return g("L"), g("W"), g("H")


def part_frame(p):
    x0, y0, x1, y1 = p["bbox_mm"]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    along_x = (x1 - x0) >= (y1 - y0)
    return cx, cy, along_x, (x0, y0, x1, y1)


def zbase(p):
    """z of the board surface the part sits on, and the direction of 'up' for that side."""
    return (T, 1) if p["side"] == "top" else (0, -1)


def place(o, p):
    """Mirror bottom-side parts through the board."""
    if p["side"] == "bottom":
        o.scale.z *= -1
        o.location.z = -o.location.z
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.transform_apply(scale=True, location=False)
        o.location.z += 0  # already mirrored about z=0 (board bottom)
    return o


def side_box(p, name, x, y, z, sx, sy, sz, mat, bevel=0.0):
    """Box placed relative to the part's board side; z measured away from the board surface."""
    zs, d = zbase(p)
    if d > 0:
        return box(name, x, y, zs + z, sx, sy, sz, mat, bevel)
    return box(name, x, y, -(z + sz), sx, sy, sz, mat, bevel)


def chip_2term(p, kind):
    L, Wd, Hh = dims(p["model"])
    cx, cy, ax, _ = part_frame(p)
    term = 0.45
    sx, sy = (L, Wd) if ax else (Wd, L)
    body = "res_top" if kind == "R" else "ceramic"
    if kind == "R":
        side_box(p, p["ref"], cx, cy, 0, sx - (2 * term if ax else 0), sy - (0 if ax else 2 * term), Hh * 0.9, "ceramic", 0.05)
        side_box(p, p["ref"] + "_top", cx, cy, Hh * 0.9, sx - (2 * term if ax else 0) - 0.05,
                 sy - (0 if ax else 2 * term) - 0.05, Hh * 0.1, body)
    else:
        side_box(p, p["ref"], cx, cy, 0, sx - (2 * term if ax else 0), sy - (0 if ax else 2 * term), Hh, body, 0.08)
    for s in (-1, 1):
        dx, dy = ((L / 2 - term / 2) * s, 0) if ax else (0, (L / 2 - term / 2) * s)
        side_box(p, p["ref"] + "_t", cx + dx, cy + dy, 0, term if ax else Wd, Wd if ax else term, Hh, "tin", 0.08)


def gull_leads(p, body_rect, lead_t=0.15, foot_h=0.12, rise=0.6):
    bx0, by0, bx1, by1 = body_rect
    for pad in p["pads"]:
        if pad["hole_r"] > 0:
            continue
        x, y = pad["x"], pad["y"]
        # foot on the pad, leg from pad to body edge
        fw = min(pad["w"], pad["h"]) * 0.75
        side_box(p, p["ref"] + "_foot", x, y, 0, fw if pad["w"] < pad["h"] else pad["w"] * 0.8,
                 fw if pad["h"] < pad["w"] else pad["h"] * 0.8, foot_h, "tin")
        if x < bx0 or x > bx1:
            ex = bx0 if x < bx0 else bx1
            side_box(p, p["ref"] + "_leg", (x + ex) / 2, y, foot_h, abs(ex - x) + 0.1, fw * 0.9, lead_t, "tin")
            side_box(p, p["ref"] + "_up", ex - (0.08 if x > bx1 else -0.08), y, 0, 0.16, fw * 0.9, rise, "tin")
        elif y < by0 or y > by1:
            ey = by0 if y < by0 else by1
            side_box(p, p["ref"] + "_leg", x, (y + ey) / 2, foot_h, fw * 0.9, abs(ey - y) + 0.1, lead_t, "tin")
            side_box(p, p["ref"] + "_up", x, ey - (0.08 if y > by1 else -0.08), 0, fw * 0.9, 0.16, rise, "tin")


def ic_leaded(p, standoff=0.1):
    L, Wd, Hh = dims(p["model"])
    cx, cy, ax, _ = part_frame(p)
    # body long axis follows the row of pads
    xs = [q["x"] for q in p["pads"]]; ys = [q["y"] for q in p["pads"]]
    rows_along_x = (max(xs) - min(xs)) >= (max(ys) - min(ys)) if len(p["pads"]) > 3 else ax
    if p["model"].startswith("SOT-23"):
        rows_along_x = (max(xs) - min(xs)) >= (max(ys) - min(ys))
    sx, sy = (L, Wd) if rows_along_x else (Wd, L)
    if p["model"].startswith("SOT-23"):
        sx, sy = (L, Wd) if (max(xs) - min(xs)) > (max(ys) - min(ys)) else (Wd, L)
    body_h = Hh - standoff
    side_box(p, p["ref"], cx, cy, standoff, sx, sy, body_h, "epoxy", 0.08)
    gull_leads(p, (cx - sx / 2, cy - sy / 2, cx + sx / 2, cy + sy / 2), rise=standoff + body_h * 0.45)
    if p["model"].startswith("SOT-223"):
        pass  # tab lead is drawn by gull_leads from its pad


def ic_flat(p, h, mark_pin1=True):
    L, Wd, _ = dims(p["model"])
    cx, cy, _, _ = part_frame(p)
    side_box(p, p["ref"], cx, cy, 0, L, Wd, h, "epoxy", 0.05)
    if p["model"].startswith("QFN"):
        for pad in p["pads"]:
            if pad["w"] * pad["h"] < 1.0:
                side_box(p, p["ref"] + "_l", pad["x"], pad["y"], 0, min(pad["w"], 0.3) if pad["w"] < pad["h"] else 0.35,
                         min(pad["h"], 0.3) if pad["h"] < pad["w"] else 0.35, 0.2, "tin")
    if mark_pin1:
        p1 = next((q for q in p["pads"] if q["num"] == "1"), None)
        if p1:
            dx, dy = p1["x"] - cx, p1["y"] - cy
            k = 0.62
            cyl(p["ref"] + "_pin1", cx + dx * k, cy + dy * k, T + h - 0.01 if p["side"] == "top" else -h - 0.02,
                0.25 if L < 5 else 0.4, 0.03, "epoxy_matte")


def led_2020(p):
    cx, cy, _, _ = part_frame(p)
    side_box(p, p["ref"], cx, cy, 0, 2.0, 2.0, 0.84, "led_body", 0.04)
    side_box(p, p["ref"] + "_lens", cx, cy, 0.5, 1.6, 1.6, 0.35, "led_lens", 0.05)
    side_box(p, p["ref"] + "_die", cx, cy, 0.5, 0.5, 0.5, 0.08, "die")
    for pad in p["pads"]:
        side_box(p, p["ref"] + "_pad", pad["x"], pad["y"], 0, 0.45, 0.45, 0.1, "tin")


def tact_switch(p):
    cx, cy, _, _ = part_frame(p)
    side_box(p, p["ref"], cx, cy, 0, 6.0, 6.0, 3.3, "plastic_black", 0.15)
    side_box(p, p["ref"] + "_plate", cx, cy, 3.3, 6.0, 6.0, 0.25, "steel", 0.1)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cyl(p["ref"] + "_dimple", cx + sx * 2.1, cy + sy * 2.1, T + 3.5, 0.35, 0.05, "plastic_black", 16)
    cyl(p["ref"] + "_plunger", cx, cy, T + 3.55, 1.75, 1.45, "plastic_black")
    for pad in p["pads"]:
        side_box(p, p["ref"] + "_leg", pad["x"], pad["y"], 0, pad["w"] * 0.8, pad["h"] * 0.8, 0.2, "steel")


def usb_c(p, height=3.2):
    x0, y0, x1, y1 = p["bbox_mm"]
    cy = (y0 + y1) / 2
    width = 8.94
    depth = min(x1 - x0, 7.35)
    front = max(x0, -1.0)
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.active_object
    o.name = "USB1_shell"
    o.scale = (depth * MM, width * MM, height * MM)
    o.location = P(front + depth / 2, cy, T + height / 2)
    bpy.ops.object.transform_apply(scale=True)
    bev = o.modifiers.new("round", "BEVEL")
    bev.width = height / 2 * 0.98 * MM
    bev.segments = 12
    bev.affect = "EDGES"
    bev.limit_method = "ANGLE"
    bev.angle_limit = math.radians(60)
    # only round the edges along X (the pill outline): bevel by weight
    bev.limit_method = "WEIGHT"
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me)
    w = bm.edges.layers.float.get("bevel_weight_edge") or bm.edges.layers.float.new("bevel_weight_edge")
    for e in bm.edges:
        d = (e.verts[0].co - e.verts[1].co).normalized()
        e[w] = 1.0 if abs(d.x) > 0.9 else 0.0
    bm.to_mesh(me); bm.free()
    o.data.materials.append(M["steel"])
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.shade_smooth()
    # opening
    op = box("USB1_opening", front - 0.01 + 0.6, cy, T + 0.35, 1.2, width - 0.7, height - 0.7, "plastic_black", 1.1)
    op.modifiers["bevel"].limit_method = "NONE"
    box("USB1_tongue", front + 0.9, cy, T + height / 2 - 0.35, 1.0, 5.6, 0.7, "plastic_black", 0.1)
    for pad in p["pads"]:
        if pad["hole_r"] > 0:
            side_box(p, "USB1_leg", pad["x"], pad["y"], 0, pad["w"] * 0.9, pad["h"] * 0.9, 0.6, "tin", 0.2)
        elif pad["w"] * pad["h"] < 1.5:
            side_box(p, "USB1_pin", pad["x"], pad["y"], 0, pad["w"] * 0.7, pad["h"] * 0.8, 0.1, "tin")


def header_bottom(p):
    pads = sorted([q for q in p["pads"] if q["hole_r"] > 0], key=lambda q: (q["x"], q["y"]))
    xs = [q["x"] for q in pads]; ys = [q["y"] for q in pads]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    along_x = (max(xs) - min(xs)) > (max(ys) - min(ys))
    n = len(pads)
    lx, ly = (n * 2.54, 2.54) if along_x else (2.54, n * 2.54)
    box(p["ref"] + "_body", cx, cy, -2.5, lx, ly, 2.5, "plastic_black", 0.15)
    for q in pads:
        box(p["ref"] + "_pin", q["x"], q["y"], -2.5 - 6.0, 0.64, 0.64, 6.0 + 2.5 + T + 1.2, "gold", 0.05)
        cone(p["ref"] + "_solder", q["x"], q["y"], T, max(q["w"], q["h"]) / 2 * 0.95, 0.42, 0.9, "tin")


# ---------------------------------------------------------------------------- EasyEDA 3D models
MODEL_DIR = os.path.join(DATA, "models3d")
_mesh_cache = {}
_mat_cache = {}


def obj_material(key, kd, ks):
    if key in _mat_cache:
        return _mat_cache[key]
    lin = tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in kd)
    mean = sum(kd) / 3
    sat = max(kd) - min(kd)
    ratio = (sum(ks) / 3) / mean if mean > 0 else 0
    gold = kd[0] > 0.8 and kd[1] > 0.6 and kd[2] < 0.3
    if gold:
        m = mat_principled(f"obj_gold_{key}", lin, metallic=1.0, rough=0.22)
    elif sat < 0.06 and 0.6 <= mean <= 0.95 and ratio >= 0.45:
        m = mat_principled(f"obj_metal_{key}", lin, metallic=1.0, rough=0.28)
    elif mean < 0.3:
        m = mat_principled(f"obj_dark_{key}", lin, rough=0.5, coat=0.1)
    else:
        m = mat_principled(f"obj_plastic_{key}", lin, rough=0.45)
    _mat_cache[key] = m
    return m


def load_obj(uuid):
    """EasyEDA OBJ: vertices in mm, materials inline (newmtl ... endmtl), 'd' = transparency."""
    if uuid in _mesh_cache:
        return _mesh_cache[uuid]
    path = os.path.join(MODEL_DIR, uuid + ".obj")
    verts, faces, fmat, mats, cur, cur_use, matnames = [], [], [], {}, None, None, []
    for line in open(path, encoding="utf-8", errors="replace"):
        t = line.split()
        if not t:
            continue
        k = t[0]
        if k == "v":
            verts.append(tuple(float(x) for x in t[1:4]))
        elif k == "f":
            idx = [int(x.split("/")[0]) for x in t[1:]]
            faces.append([i - 1 if i > 0 else len(verts) + i for i in idx])
            if cur_use not in matnames:
                matnames.append(cur_use)
            fmat.append(matnames.index(cur_use))
        elif k == "newmtl":
            cur = t[1]
            mats[cur] = {"Kd": (0.5, 0.5, 0.5), "Ks": (0, 0, 0)}
        elif k in ("Kd", "Ks") and cur:
            mats[cur][k] = tuple(float(x) for x in t[1:4])
        elif k == "endmtl":
            cur = None
        elif k == "usemtl":
            cur_use = t[1]
    me = bpy.data.meshes.new("m_" + uuid[:8])
    me.from_pydata([(x * MM, y * MM, z * MM) for x, y, z in verts], [], faces)
    me.validate(clean_customdata=False)
    for name in matnames:
        mm = mats.get(name, {"Kd": (0.5, 0.5, 0.5), "Ks": (0, 0, 0)})
        me.materials.append(obj_material(f"{uuid[:8]}_{name}", mm["Kd"], mm["Ks"]))
    for poly, mi in zip(me.polygons, fmat):
        poly.material_index = mi
    for poly in me.polygons:
        poly.use_smooth = False
    xs = [v[0] for v in verts]; ys = [v[1] for v in verts]; zs = [v[2] for v in verts]
    info = {"mesh": me, "xy": [(v[0], v[1]) for v in verts[::max(1, len(verts) // 3000)]],
            "zmin": min(zs), "zmax": max(zs)}
    _mesh_cache[uuid] = info
    return info


def fit_transform(p, info):
    """Pick the in-plane rotation (and mirror for bottom parts) whose projected outline best matches
    the EasyEDA 3D-outline points stored in the PCB; translation aligns bounding-box centres."""
    from mathutils import kdtree
    target = p["outline_pts_mm"]
    tx0, ty0, tx1, ty1 = p["bbox_mm"]
    tcx, tcy = (tx0 + tx1) / 2, (ty0 + ty1) / 2
    best = None
    flips = (True,) if p["side"] == "bottom" else (False,)  # bottom parts are always turned over
    for flip in flips:
        for rot in (0, 90, 180, 270):
            c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
            pts = []
            for x, y in info["xy"]:
                if flip:
                    y = -y
                # model (x right, y up) rotated, then into board coords (y down)
                X, Y = x * c - y * s, x * s + y * c
                pts.append((X, -Y))
            xs = [q[0] for q in pts]; ys = [q[1] for q in pts]
            mcx, mcy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
            dim_err = abs((max(xs) - min(xs)) - (tx1 - tx0)) + abs((max(ys) - min(ys)) - (ty1 - ty0))
            tree = kdtree.KDTree(len(pts))
            for i, (x, y) in enumerate(pts):
                tree.insert((x - mcx + tcx, y - mcy + tcy, 0), i)
            tree.balance()
            err = sum(tree.find((x, y, 0))[2] for x, y in target) / len(target)
            score = err + dim_err
            if best is None or score < best[0]:
                best = (score, flip, rot, tcx - mcx, tcy - mcy, err, dim_err)
    return best


def place_model(p):
    uuid = p.get("uuid")
    if not uuid or not os.path.exists(os.path.join(MODEL_DIR, uuid + ".obj")):
        return None
    info = load_obj(uuid)
    score, flip, rot, dx, dy, err, dim_err = fit_transform(p, info)
    o = link(bpy.data.objects.new(p["ref"], info["mesh"]))
    from mathutils import Matrix
    m = Matrix.Rotation(math.radians(rot), 4, "Z")
    if flip:  # bottom side: turn the part over (y -> -y, z -> -z)
        m = m @ Matrix.Scale(-1, 4, (0, 1, 0)) @ Matrix.Scale(-1, 4, (0, 0, 1))
    # z: lowest point of the model at the board surface + EasyEDA z offset
    lift = (p["z_mm"] - info["zmin"])
    if p["side"] == "top":
        z = T + lift
    else:
        z = -lift
    o.matrix_world = Matrix.Translation(Vector((dx * MM, -dy * MM, z * MM))) @ m
    return f"model {uuid[:8]} rot {rot}{' flip' if flip else ''} outline err {err:.3f} mm, size err {dim_err:.3f} mm"


def build_parts():
    log = []
    for p in B["parts"]:
        m, ref = p["model"], p["ref"]
        L, Wd, Hh = dims(m)
        got = place_model(p)
        if got:
            log.append(f"{ref:6} {p['side']:6} {m:45} -> EasyEDA {got}")
            continue
        if m.startswith("R0805") or m.startswith("R0603"):
            chip_2term(p, "R"); kind = "chip resistor"
        elif m.startswith("C0805") or m.startswith("C0603"):
            chip_2term(p, "C"); kind = "chip capacitor"
        elif m.startswith(("SOT-23", "SOP", "SOT-223")):
            ic_leaded(p); kind = "leaded IC"
        elif m.startswith("QFN"):
            ic_flat(p, Hh or 0.9); kind = "QFN"
        elif m.startswith("LGA-48"):
            ic_flat(p, 0.94); kind = "LGA (ESP32-PICO-D4, 0.94 mm per datasheet)"
        elif m.startswith("LED-SMD_4P-L2.0-W2.0"):
            led_2020(p); kind = "WS2812B-2020"
        elif m.startswith("KEY-SMD"):
            tact_switch(p); kind = "tact switch"
        elif m.startswith("USB-C"):
            usb_c(p); kind = "USB-C receptacle"
        elif m.startswith("HDR"):
            header_bottom(p); kind = "pin header (mounted on bottom)"
        else:
            x0, y0, x1, y1 = p["bbox_mm"]
            side_box(p, ref, (x0 + x1) / 2, (y0 + y1) / 2, 0, x1 - x0, y1 - y0, Hh or 1.0, "epoxy")
            kind = "generic box"
        log.append(f"{ref:6} {p['side']:6} {m:45} -> {kind}")
    return log


# ---------------------------------------------------------------------------- stage
GREEN = (0.16, 1.0, 0.48)
HDRI = os.path.join(os.path.dirname(bpy.app.binary_path), f"{bpy.app.version[0]}.{bpy.app.version[1]}",
                    "datafiles", "studiolights", "world", "studio.exr")
STUDIO = {
    # camera offset from board centre (m), lens mm, look-at offset (m)
    "studio_hero": ((0.15, -0.19, 0.115), 100, (0.003, 0.0, -0.002)),
    "studio_low": ((-0.22, -0.08, 0.034), 100, (0.004, 0.0, -0.001)),
    "studio_flat": ((0.03, -0.10, 0.26), 100, (0.0, 0.0, 0.0)),
}


# close-ups: refs to frame, side shown, callout refs (projected into the image for the labels)
DETAIL = {
    "detail_esp32": (["U1", "ANT2"], "top", ["U1", "ANT2"]),
    "detail_usb": (["USB1", "SW1", "SW2", "DTR1"], "top", ["USB1", "SW1", "SW2", "DTR1"]),
    "detail_imu": (["U2", "1", "2", "3", "4"], "top", ["U2", "1", "2", "3", "4"]),
    "detail_power": (["U5", "U3", "C1", "C8", "C9"], "bottom", ["U5", "U3", "C1", "C8", "C9"]),
}
PARTS = {p["ref"]: p for p in B["parts"]}


def ref_box(r):
    if r == "ANT2":  # copper antenna at the far end (no 3D model)
        return (W - 7.0, H / 2 - 8.0, W - 0.5, H / 2 + 8.0)
    return tuple(PARTS[r]["bbox_mm"])


RIG = {}


def make_rig():
    """Parent the board and parts to an empty so bottom close-ups can turn the board over."""
    e = link(bpy.data.objects.new("Rig", None))
    e.location = P(W / 2, H / 2, T / 2)
    bpy.context.view_layer.update()
    inv = e.matrix_world.inverted()
    for o in bpy.data.objects:
        if o is not e and o.parent is None and o.type in ("MESH", "CURVE", "EMPTY"):
            o.parent = e
            o.matrix_parent_inverse = inv
    RIG["o"], RIG["inv"] = e, inv


def wp(x, y, z):
    """board mm -> world point, following the rig (turned over for bottom close-ups)."""
    return RIG["o"].matrix_world @ RIG["inv"] @ P(x, y, z)


def cyclorama(c, back_dir, floor_z, mat):
    """Seamless floor-to-wall sweep behind the board (no horizon line)."""
    prof = []
    r = 0.16
    for k in range(0, 13):  # floor from front to the start of the curve
        prof.append((0.9 - k * 0.075, 0.0))
    for k in range(1, 17):  # quarter circle up
        a = math.radians(90 * k / 16)
        prof.append((-r * math.sin(a) + 0.0, r - r * math.cos(a)))
    prof.append((-r, 0.8))
    side = Vector((back_dir.y, -back_dir.x, 0))
    bm = bmesh.new()
    rows = []
    for s in (-0.8, 0.8):
        # floor runs from the camera side (d = 0.9 -> -0.6 m) to 0.30 m behind the board, then curves up into the wall
        rows.append([bm.verts.new(Vector((c.x, c.y, floor_z)) + back_dir * (0.30 - d) + side * s
                                  + Vector((0, 0, z))) for d, z in prof])
    for i in range(len(prof) - 1):
        bm.faces.new((rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i]))
    me = bpy.data.meshes.new("Backdrop")
    bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new("Backdrop", me))
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    return o


def stage(view):
    for o in list(bpy.data.objects):
        if o.name.startswith(("Cam", "Key", "Fill", "Rim", "Floor", "Top", "Glow", "Backdrop", "Kick",
                              "Soft", "Strip", "Spot", "FloorGlow")):
            bpy.data.objects.remove(o)
    world = bpy.data.worlds.get("W") or bpy.data.worlds.new("W")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes["Background"]
    for n in list(nt.nodes):
        if n.type == "TEX_ENVIRONMENT":
            nt.nodes.remove(n)
    bg.inputs["Color"].default_value = (0.9, 0.9, 0.92, 1)
    bg.inputs["Strength"].default_value = 0.25
    c = P(W / 2, H / 2, T)
    studio = view.startswith(("studio", "detail"))

    def light(name, kind, loc, power, size=0.1, color=(1, 1, 1), target=None, size_y=None, spread=None,
              spot=None):
        d = bpy.data.lights.new(name, kind)
        d.energy = power; d.color = color
        if kind == "AREA":
            d.size = size
            if size_y:
                d.shape = "RECTANGLE"; d.size_y = size_y
            if spread:
                d.spread = math.radians(spread)
        elif kind == "SPOT":
            d.spot_size = math.radians(spot or 60); d.spot_blend = 1.0
            d.shadow_soft_size = size
        o = link(bpy.data.objects.new(name, d))
        o.location = loc
        o.rotation_euler = ((target or c) - o.location).to_track_quat("-Z", "Y").to_euler()
        o.visible_camera = False
        return o

    flip = view in DETAIL and DETAIL[view][1] == "bottom"
    RIG["o"].rotation_euler = (math.pi if flip else 0.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    cam_d = bpy.data.cameras.new("Cam")
    cam = link(bpy.data.objects.new("Cam", cam_d))
    sc.camera = cam
    sc.render.film_transparent = view in ("top", "bottom")
    sc.render.resolution_percentage = 100
    # floor touches the lowest point of the board assembly (header pin tips, or the parts when turned over)
    floor_z = min((o.matrix_world @ Vector(b)).z for o in RIG["o"].children if o.type == "MESH"
                  for b in o.bound_box) - 0.05 * MM
    sc.view_settings.exposure = 0.0

    if studio:
        if view in STUDIO:
            off, lens, look = STUDIO[view]
            region = (-2, -1, W + 2, H + 1, -8.5, T + 3.5)
        else:
            refs = DETAIL[view][0]
            bx = [ref_box(r) for r in refs]
            x0, y0 = min(b[0] for b in bx), min(b[1] for b in bx)
            x1, y1 = max(b[2] for b in bx), max(b[3] for b in bx)
            region = (x0 - 1.5, y0 - 1.5, x1 + 1.5, y1 + 1.5, T - 0.5, T + 3.5)
            span = max(x1 - x0, y1 - y0) + 6.0              # mm of board across the subject
            lens = 100
            dist = span * 2.05 * lens / 36 * MM              # subject takes ~half the frame width
            d = Vector((0.42, -0.58, 0.70)).normalized()
            off = tuple(d * dist + (P((x0 + x1) / 2, (y0 + y1) / 2, T) - c))
            look = tuple(P((x0 + x1) / 2, (y0 + y1) / 2, T + 0.6) - c)
            cam_d.shift_x = 0.16                             # subject on the left, labels on the right
        back_dir = Vector((-off[0], -off[1], 0)).normalized()
        side = Vector((back_dir.y, -back_dir.x, 0))
        up = Vector((0, 0, 1))
        # world: studio HDRI at low strength, for reflections on metal only
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(HDRI)
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 0.015   # HDRI reflected at grazing angles greys the black mask
        sweep = mat_principled("studio_sweep", srgb("#0E1011"), rough=0.6)
        sweep.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.25
        cyclorama(c, back_dir, floor_z, sweep)
        # 1. large overhead softbox behind the board: its reflection paints the glossy mask
        sb = 0.7 if view == "studio_flat" else 1.4   # near-overhead camera sees the softbox in the mask
        # kept on the camera's side of the board, away from the mirror angle, so the mask stays black
        light("Softbox", "AREA", c + side * 0.22 - back_dir * 0.04 + up * 0.24, sb, 0.34, (1, 1, 1), size_y=0.22, spread=40)
        # 2. soft key, front-left, for component detail
        light("Key", "AREA", c - back_dir * 0.10 - side * 0.14 + up * 0.16, 1.5, 0.16, (1, 0.98, 0.95), spread=55)
        # 3. edge strips behind-left and behind-right (green gel)
        sp = 0.35 if view in DETAIL else 0.6  # grazing light on the mask turns it grey-green: keep the strips low
        light("StripL", "AREA", c + back_dir * 0.10 + side * 0.13 + up * 0.03, sp, 0.025, GREEN, size_y=0.30,
              target=c + up * 0.03, spread=25)
        light("StripR", "AREA", c + back_dir * 0.10 - side * 0.13 + up * 0.03, sp, 0.025, GREEN, size_y=0.30,
              target=c + up * 0.03, spread=25)
        # 4. pool of green light on the sweep behind the board
        light("Spot", "SPOT", c + back_dir * 0.05 + up * 0.06, 250.0, 0.03, GREEN,
              target=c + back_dir * 0.42 + up * 0.10, spot=45)
        # green pool on the floor behind the board: lights the set, never the board top
        light("FloorGlowL", "SPOT", c + back_dir * 0.12 + side * 0.10 + up * 0.14, 60.0, 0.02, GREEN,
              target=Vector((0, 0, floor_z)) + Vector((c.x, c.y, 0)) + back_dir * 0.16 + side * 0.12, spot=30)
        light("FloorGlowR", "SPOT", c + back_dir * 0.12 - side * 0.10 + up * 0.14, 60.0, 0.02, GREEN,
              target=Vector((0, 0, floor_z)) + Vector((c.x, c.y, 0)) + back_dir * 0.16 - side * 0.12, spot=30)
        # 5. faint neutral fill from the camera side so shadows keep detail
        light("Fill", "AREA", c - back_dir * 0.25 + side * 0.10 + up * 0.10, 0.10, 0.4, (0.95, 0.97, 1.0))
        # 6. small top kicker so chip tops and silk read clearly
        light("Kick", "AREA", c - side * 0.18 - back_dir * 0.04 + up * 0.10, 0.30, 0.08, (1, 1, 1), spread=30)
        sc.render.resolution_x, sc.render.resolution_y = A.res, int(A.res * 9 / 16)
        cam_d.lens = lens
        cam.location = c + Vector(off)
        aim = c + Vector(look)
        cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
        # focus: whole board sharp (like a focus-stacked product shot), background soft.
        # f-number from the board's depth span along the view axis: DOF ~ 2*N*c*u^2/f^2, c = 0.03 mm
        fwd = (aim - cam.location).normalized()
        rx0, ry0, rx1, ry1, rz0, rz1 = region
        corners = [P(x, y, z) for x in (rx0, rx1) for y in (ry0, ry1) for z in (rz0, rz1)]
        depths = [(q - cam.location).dot(fwd) for q in corners]
        near, far = min(depths), max(depths)
        u = 2 * near * far / (near + far)          # focus where near and far are equally sharp
        span = far - near
        f_m, coc = lens / 1000, 0.00003
        N = max(8.0, 1.25 * span * f_m ** 2 / (2 * coc * u ** 2))
        cam_d.dof.use_dof = True
        cam_d.dof.focus_distance = u
        cam_d.dof.aperture_fstop = N
        print(f"focus {view}: u={u*1000:.0f} mm, depth span {span*1000:.0f} mm, f/{N:.0f}")
        cam_d.clip_start = 0.002
        cam_d.clip_end = 5
        sc.view_settings.exposure = -1.5
        return

    zs = -1 if view == "bottom" else 1
    if view == "bottom":
        c = P(W / 2, H / 2, 0)
    light("Key", "AREA", c + Vector((-0.12, -0.16, 0.22 * zs)), 2.4, 0.18)
    light("Fill", "AREA", c + Vector((0.2, 0.05, 0.12 * zs)), 0.8, 0.25, (0.95, 0.97, 1.0))
    light("Rim", "AREA", c + Vector((0.06, 0.22, 0.08 * zs)), 1.6, 0.12)
    if view == "hero":
        light("Top", "AREA", c + Vector((0, 0, 0.35)), 1.2, 0.35)
    else:
        bg.inputs["Strength"].default_value = 0.12

    if view == "hero":
        bpy.ops.mesh.primitive_plane_add(size=2, location=(c.x, c.y, floor_z))
        fl = bpy.context.active_object; fl.name = "Floor"; fl.data.materials.append(M["floor"])
        sc.render.resolution_x, sc.render.resolution_y = A.res, int(A.res * 9 / 16)
        cam_d.lens = 85
        cam.location = c + Vector((0.155, -0.20, 0.15)) * 0.62
        cam.rotation_euler = (c + Vector((0.002, 0.0, -0.002)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam_d.dof.use_dof = True
        cam_d.dof.focus_distance = (c - cam.location).length
        cam_d.dof.aperture_fstop = 16
    else:
        cam_d.type = "ORTHO"
        # USB end at the top of the image, like the pinout card
        if view == "top":
            cam.location = c + Vector((0, 0, 0.2))
            cam.rotation_euler = (0, 0, math.radians(90))
        else:  # seen from below, board turned over left-to-right: USB still at the top
            cam.location = P(W / 2, H / 2, -0.2 / MM)
            cam.rotation_euler = (math.radians(180), 0, math.radians(-90))
        margin = 1.12
        sc.render.resolution_y = A.res
        sc.render.resolution_x = int(A.res * H / W) + 2
        cam_d.ortho_scale = (W * margin) * MM
        cam_d.clip_end = 1.0


def main():
    build_board()
    log = build_parts()
    print("\n".join(log))
    make_rig()
    print("ASSUMED:", json.dumps(ASSUMED, indent=1))
    os.makedirs(A.out, exist_ok=True)
    if A.save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(A.save_blend))
    for v in A.views.split(","):
        stage(v)
        sc.render.filepath = os.path.abspath(os.path.join(A.out, f"render_{v}{A.suffix}.png"))
        bpy.ops.render.render(write_still=True)
        print("wrote", sc.render.filepath)
        if v in DETAIL:  # where each callout part lands in the image (pixels, y down)
            from bpy_extras.object_utils import world_to_camera_view
            rx, ry = sc.render.resolution_x, sc.render.resolution_y
            pts = {}
            for r in DETAIL[v][2]:
                b = ref_box(r)
                o = bpy.data.objects.get(r)
                if o is not None and r != "ANT2":
                    ws = [o.matrix_world @ Vector(q) for q in o.bound_box]
                    ctr = sum(ws, Vector()) / 8
                    top = max(ws, key=lambda q: q.z).z
                    w = Vector((ctr.x, ctr.y, top))
                else:
                    w = wp((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, T)
                q = world_to_camera_view(sc, sc.camera, w)
                pts[r] = [round(q.x * rx, 1), round((1 - q.y) * ry, 1)]
            jp = sc.render.filepath[:-4] + ".json"
            json.dump({"size": [rx, ry], "points": pts}, open(jp, "w"), indent=1)
            print("wrote", jp)


main()
