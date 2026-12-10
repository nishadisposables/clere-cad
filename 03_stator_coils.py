import sys, os
sys.path.insert(0, r"C:/CLERE Cad")
os.chdir(r"C:/CLERE Cad")
import FreeCAD as App
import Part
from params import PARAMS

# Parameters
translator_core_width = PARAMS.get("translator_core_width", 28.0)
magnet_layers = PARAMS.get("magnet_layers", 3)
magnet_layer_thickness = PARAMS.get("magnet_layer_thickness", 2.5)
magnet_air_gap = PARAMS.get("magnet_air_gap", 1.2)
translator_length = PARAMS.get("translator_length", 64.0)
stroke_length = PARAMS.get("stroke_length", 55.0)
magnet_outer_half = (translator_core_width / 2.0) + (magnet_layers * magnet_layer_thickness) + ((magnet_layers - 1) * magnet_air_gap)
stator_air_gap = PARAMS.get("stator_air_gap", 1.5)
coil_radial_thickness = PARAMS.get("coil_radial_thickness", 14.0)
coil_width = PARAMS.get("coil_width", 34.0)
coil_axial_segments = PARAMS.get("coil_axial_segments", 6)
stator_total_length = PARAMS.get("stator_total_length", 118.0)
back_iron_thickness = PARAMS.get("back_iron_thickness", 6.0)
coil_axial_gap = PARAMS.get("coil_axial_gap", 2.0)
r_in = magnet_outer_half + stator_air_gap
r_out = r_in + coil_radial_thickness
r_iron_in = r_out
r_iron_out = r_out + back_iron_thickness
half_length = stator_total_length / 2.0

# Document
if "StatorCoils" in App.listDocuments():
    App.closeDocument("StatorCoils")
doc = App.newDocument("StatorCoils")
App.setActiveDocument("StatorCoils")

def add_part(name, shape, target_doc=doc):
    obj = target_doc.addObject("Part::Feature", name)
    obj.Shape = shape
    bb = shape.BoundBox
    print(name + ": Volume=" + str(shape.Volume) + " BBox Z[" + str(bb.ZMin) + "," + str(bb.ZMax) + "]")
    return obj

all_objects = []

def build_coil_face(axis, sign):
    r_in_v = float(r_in)
    r_out_v = float(r_out)
    half_w = float(coil_width) / 2.0
    total_len = float(stator_total_length)
    n_seg = int(coil_axial_segments)
    gap = float(coil_axial_gap)
    if r_out_v - r_in_v <= 1e-3:
        raise ValueError(f"Invalid radial thickness: r_in={r_in_v}, r_out={r_out_v}")
    seg_len = (total_len - max(0, n_seg - 1) * gap) / max(1, n_seg)
    if seg_len <= 1e-3:
        raise ValueError(f"Invalid segment length={seg_len}")
    if axis == "X":
        x0, x1 = sorted([-r_out_v, -r_in_v]) if sign < 0 else sorted([r_in_v, r_out_v])
        y0, y1 = -half_w, half_w
    else:
        x0, x1 = -half_w, half_w
        y0, y1 = sorted([-r_out_v, -r_in_v]) if sign < 0 else sorted([r_in_v, r_out_v])
    solids = []
    z_cur = -total_len / 2.0
    for i in range(n_seg):
        z_s = z_cur
        z_e = z_s + seg_len
        dx = x1 - x0
        dy = y1 - y0
        dz = z_e - z_s
        if min(dx, dy, dz) <= 1e-6:
            raise ValueError(f"Box too small ({dx}, {dy}, {dz}) on {axis}{sign}")
        solids.append(Part.makeBox(dx, dy, dz, App.Vector(x0, y0, z_s)))
        z_cur = z_e + gap
    return Part.makeCompound(solids)

coil_posx = build_coil_face("X", +1)
coil_negx = build_coil_face("X", -1)
coil_posy = build_coil_face("Y", +1)
coil_negy = build_coil_face("Y", -1)
add_part("Stator_Coil_PosX", coil_posx)
add_part("Stator_Coil_NegX", coil_negx)
add_part("Stator_Coil_PosY", coil_posy)
add_part("Stator_Coil_NegY", coil_negy)

def build_back_iron(axis, sign):
    r_in_v = float(r_iron_in)
    r_out_v = float(r_iron_out)
    half_w = float(coil_width) / 2.0
    total_len = float(stator_total_length)
    if axis == "X":
        x0, x1 = sorted([-r_out_v, -r_in_v]) if sign < 0 else sorted([r_in_v, r_out_v])
        y0, y1 = -half_w, half_w
    else:
        x0, x1 = -half_w, half_w
        y0, y1 = sorted([-r_out_v, -r_in_v]) if sign < 0 else sorted([r_in_v, r_out_v])
    return Part.makeBox(x1 - x0, y1 - y0, total_len, App.Vector(x0, y0, -total_len / 2.0))

iron_posx = build_back_iron("X", +1)
iron_negx = build_back_iron("X", -1)
iron_posy = build_back_iron("Y", +1)
iron_negy = build_back_iron("Y", -1)
add_part("BackIron_PosX", iron_posx)
add_part("BackIron_NegX", iron_negx)
add_part("BackIron_PosY", iron_posy)
add_part("BackIron_NegY", iron_negy)

doc.recompute()
for obj in doc.Objects:
    assert obj.Shape.isValid() and not obj.Shape.isNull(), f"{obj.Name} invalid"

# ---- Verification: symmetry, clearance, STEP check ----
import os

solids = {obj.Name: obj.Shape for obj in doc.Objects}

def close(a, b, tol=1e-4):
    return abs(a - b) <= tol

def check_pair(name_pos, name_neg, fixed_axes, flip_axis):
    a = solids[name_pos].BoundBox
    b = solids[name_neg].BoundBox
    ok = True
    msgs = []
    for axis_name in fixed_axes:
        va = getattr(a, axis_name)
        vb = getattr(b, axis_name)
        if not close(va, vb):
            ok = False
            msgs.append(axis_name + ' ' + str(va) + ' vs ' + str(vb))
    ax_a = getattr(a, flip_axis + 'Min')
    ax_b = getattr(b, flip_axis + 'Min')
    if not close(ax_a, -ax_b):
        ok = False
        msgs.append(flip_axis + 'Min not opposite ' + str(ax_a) + ' vs ' + str(-ax_b))
    ax_a = getattr(a, flip_axis + 'Max')
    ax_b = getattr(b, flip_axis + 'Max')
    if not close(ax_a, -ax_b):
        ok = False
        msgs.append(flip_axis + 'Max not opposite ' + str(ax_a) + ' vs ' + str(-ax_b))
    status = '[OK]' if ok else '[WARN]'
    print(status + ' Symmetry ' + name_pos + ' vs ' + name_neg + ': ' + ('; '.join(msgs) if msgs else 'symmetric'))

check_pair('Stator_Coil_PosX', 'Stator_Coil_NegX', ['ZMin', 'ZMax', 'YMin', 'YMax'], 'X')
check_pair('Stator_Coil_PosY', 'Stator_Coil_NegY', ['ZMin', 'ZMax', 'XMin', 'XMax'], 'Y')
for bi, ci in [('BackIron_PosX', 'Stator_Coil_PosX'), ('BackIron_NegX', 'Stator_Coil_NegX'), ('BackIron_PosY', 'Stator_Coil_PosY'), ('BackIron_NegY', 'Stator_Coil_NegY')]:
    axis = 'X' if 'X' in bi else 'Y'
    check_pair(bi, ci, ['ZMin', 'ZMax'], axis)

names = list(solids.keys())
for i in range(len(names)):
    for j in range(i + 1, len(names)):
        na, nb = names[i], names[j]
        sa, sb = solids[na], solids[nb]
        try:
            dist = sa.distToShape(sb)
            d = float(dist[0])
        except Exception:
            d = float('nan')
        try:
            inter = sa.common(sb)
            ivol = inter.Volume if inter and not inter.isNull() else 0.0
        except Exception:
            ivol = 0.0
        ok = (d > 1e-4) or (ivol <= 1e-6)
        status = '[OK]' if ok else '[WARN]'
        print(status + ' Clearance ' + na + ' vs ' + nb + ': dist=' + str(round(d, 4)) + 'mm inter_vol=' + str(round(ivol, 4)) + 'mm3')

step_check_result = None

if App.GuiUp:
    import FreeCADGui as Gui
    Gui.SendMsgToActiveView("ViewFit")

os.makedirs("exports", exist_ok=True)
Part.export(doc.Objects, "exports/03_stator_coils.step")
print("Export done: exports/03_stator_coils.step")

step_path = 'exports/03_stator_coils.step'
step_ok = os.path.exists(step_path) and os.path.getsize(step_path) > 0
all_valid = all((not s.isNull() and s.isValid()) for s in solids.values())
status_step = '[OK]' if step_ok and all_valid else '[WARN]'
print(status_step + ' STEP export: exists=' + str(step_ok) + ' size=' + str(os.path.getsize(step_path) if step_ok else 0) + ' all_valid=' + str(all_valid))
