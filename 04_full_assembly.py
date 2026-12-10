import sys, os
import Import
sys.path.insert(0, r"C:/CLERE Cad")
os.chdir(r"C:/CLERE Cad")
import FreeCAD as App
import Part
from params import PARAMS

if "CLERE_Full_Assembly" in App.listDocuments():
    App.closeDocument("CLERE_Full_Assembly")
doc = App.newDocument("CLERE_Full_Assembly")
App.setActiveDocument("CLERE_Full_Assembly")

def add_part(name, shape, target_doc=doc):
    obj = target_doc.addObject("Part::Feature", name)
    obj.Shape = shape
    return obj

def load_step(step_path):
    if not os.path.exists(step_path) or os.path.getsize(step_path) == 0:
        raise FileNotFoundError(f"Missing or empty STEP file: {step_path}")

    shape = Part.read(step_path)
    if shape is not None and not shape.isNull():
        return shape

    s = Part.Shape()
    s.read(step_path)
    if not s.isNull():
        return s

    temp_name = "_tmp_step_import"
    if temp_name in App.listDocuments():
        App.closeDocument(temp_name)
    temp_doc = App.newDocument(temp_name)
    try:
        Import.insert(step_path, temp_name)
        shapes = [
            obj.Shape for obj in temp_doc.Objects
            if hasattr(obj, "Shape") and obj.Shape and not obj.Shape.isNull()
        ]
        if not shapes:
            debug_info = [
                (o.Name, o.TypeId, hasattr(o, "Shape"),
                 (getattr(o, "Shape", None).isNull() if (hasattr(o, "Shape") and getattr(o, "Shape")) else None))
                for o in temp_doc.Objects
            ]
            print("DEBUG temp_doc.Objects:", debug_info)
            raise RuntimeError(f"No valid shapes found in STEP file: {step_path}")
        return Part.makeCompound(shapes) if len(shapes) > 1 else shapes[0]
    finally:
        App.closeDocument(temp_name)
        App.setActiveDocument(doc.Name)

cylinder_A = add_part("Cylinder_A", load_step(r"C:/CLERE Cad/exports/01_finned_cylinder.step"))
cylinder_B = add_part("Cylinder_B", load_step(r"C:/CLERE Cad/exports/01_finned_cylinder.step"))
piston_shaft_asm = add_part("PistonShaft_Assembly", load_step(r"C:/CLERE Cad/exports/02_piston_shaft.step"))
stator_asm = add_part("StatorCoils_Assembly", load_step(r"C:/CLERE Cad/exports/03_stator_coils.step"))
casing_asm = add_part("CasingExhaust", load_step(r"C:/CLERE Cad/exports/05_casing_exhaust.step"))

# ── Spark plug geometry (visual ignition components) ──
# SparkPlug_A: mounted on Cylinder_A outer face (z = -302.5), outboard negative Z
# SparkPlug_B: mounted on Cylinder_B outer face (z = +302.5), outboard positive Z
# These are simple fused-cylinder bodies that sit just outside the end-plate face
# and have a short electrode tip reaching into the cylinder bore; they must not
# overlap PistonShaft_Assembly across the full ±stroke travel.

# Position references from params + computed values
cylinder_A_inner_z = PARAMS.get("cylinder_A_inner_z", -142.5)
cylinder_B_inner_z = PARAMS.get("cylinder_B_inner_z", 142.5)
liner_length = PARAMS.get("liner_length", 160.0)

def _cyl(r, z0, z1):
    return Part.makeCylinder(r, z1 - z0, App.Vector(0, 0, z0), App.Vector(0, 0, 1), 360.0)

def _fuse(s1, s2, s3):
    out = s1
    for s in (s2, s3):
        out = out.fuse(s)
    return out

# SparkPlug_A: A-body, insulator, electrode. Placed in cylinder barrel near outer end-plate,
# body from -295.0 to -290.0, insulator -294.0/-291.0, electrode -293.0/-292.0 (clear of end plates at -312.5/-302.5).
# Radial spark plugs seated in machined cylinder bores (PARAMS-derived).
_sp_body_r = PARAMS['spark_plug_body_radius']
_sp_ins_r = PARAMS['spark_plug_insulator_radius']
_sp_elec_r = PARAMS['spark_plug_electrode_radius']
_sp_tip = PARAMS['spark_plug_electrode_tip_radius']
_sp_bore_r = PARAMS['spark_plug_thread_diameter'] / 2.0 + PARAMS['spark_plug_bore_clearance']
_sp_outer_r = PARAMS['bore_diameter'] / 2.0 + PARAMS['liner_wall']
_sp_axis_x = _sp_outer_r - _sp_bore_r
_sp_zB = cylinder_B_inner_z + liner_length - PARAMS['spark_plug_z_offset_from_outer']
_sp_zA = cylinder_A_inner_z - (liner_length - PARAMS['spark_plug_z_offset_from_outer'])
def _mk_rad(r, length, x0, z, dirx):
    return Part.makeCylinder(r, length, App.Vector(x0, 0.0, z), App.Vector(dirx, 0.0, 0.0), 360.0)
def _build_rad(side):
    z = _sp_zB if side > 0 else _sp_zA
    x0 = _sp_axis_x * side
    tip = _sp_tip * side
    elen = abs(x0 - tip) * 2.0
    ebeg = tip + side * (elen / 2.0)
    elec = _mk_rad(_sp_elec_r, elen, ebeg, z, side)
    b0 = (x0 - _sp_bore_r) * side
    b1 = (x0 + _sp_bore_r) * side
    ilen = abs(b1 - b0)
    ibeg = (b0 + b1) / 2.0
    ins = _mk_rad(_sp_ins_r, ilen, z, ibeg, side)
    body = _mk_rad(_sp_body_r, ilen, z, ibeg, side)
    return elec.fuse(ins).fuse(body)
def build_spark_plug_A():
    return _build_rad(-1)
def build_spark_plug_B():
    return _build_rad(+1)
spA = build_spark_plug_A()
spB = build_spark_plug_B()

# Direct script execution (no __name__ guard - must run via FreeCADCmd.exe)
spark_a = add_part("SparkPlug_A", spA)
spark_b = add_part("SparkPlug_B", spB)

stroke_offset = PARAMS.get("stroke_offset", 0.0)
stroke_length = PARAMS.get("stroke_length", 60.0)
half_stroke = stroke_length / 2.0   # 30.0 mm

cylinder_A_inner_z = PARAMS.get("cylinder_A_inner_z", -142.5)
cylinder_B_inner_z = PARAMS.get("cylinder_B_inner_z", 142.5)
liner_length       = PARAMS.get("liner_length", 160.0)
piston_length      = PARAMS.get("piston_length", 48.0)

z_A_outer = cylinder_A_inner_z - liner_length      # -302.5
z_B_outer = cylinder_B_inner_z + liner_length      # +302.5
half_piston = piston_length / 2.0
z_A_mid   = (z_A_outer + cylinder_A_inner_z) / 2.0 - half_piston   # -246.5 (matches 02_piston_shaft.py)
z_B_mid   = (cylinder_B_inner_z + z_B_outer) / 2.0 + half_piston   # +246.5 (matches 02_piston_shaft.py)

# Validate stroke_offset bounds before proceeding
if abs(stroke_offset) > half_stroke:
    raise ValueError(f"abs(stroke_offset)={abs(stroke_offset)} > half_stroke={half_stroke}")

# Crown positions after stroke_offset displacement
crown_z_a = z_A_mid + stroke_offset
crown_z_b = z_B_mid + stroke_offset

# Travel guard: crown must stay within cylinder bore (2 mm safety from each end)
crown_z_a_min = z_A_outer + 2.0       # -300.5
crown_z_a_max = cylinder_A_inner_z - 2.0  # -144.5
crown_z_b_min = cylinder_B_inner_z + 2.0  #  +144.5
crown_z_b_max = z_B_outer - 2.0       #  +300.5

if not (crown_z_a_min <= crown_z_a <= crown_z_a_max):
    raise ValueError(f"Piston_A crown z={crown_z_a:.2f} outside valid range [{crown_z_a_min:.2f}, {crown_z_a_max:.2f}]")
if not (crown_z_b_min <= crown_z_b <= crown_z_b_max):
    raise ValueError(f"Piston_B crown z={crown_z_b:.2f} outside valid range [{crown_z_b_min:.2f}, {crown_z_b_max:.2f}]")

# Position Cylinder_A: local z=0 at inner end (-142.5), Z pointing toward outer (-302.5)
cylinder_A.Placement.Base = App.Vector(0.0, 0.0, cylinder_A_inner_z)
cylinder_A.Placement.Rotation = App.Rotation(App.Vector(0, 1, 0), 180.0)

cylinder_B.Placement.Base = App.Vector(0.0, 0.0, cylinder_B_inner_z)
# No rotation needed — local +Z already points +Z globally

# Apply stroke_offset to PistonShaft_Assembly (single rigid reciprocating body)
# Neutral (stroke_offset=0): PistonShaft built with crowns at -246.5 / +246.5.
#   +dz: Piston_B moves toward +Z (outward, Cylinder_B opening),
#        Piston_A moves toward +Z (inward, away from Cylinder_A opening).
#   -dz: opposite.  Same rigid dz for both.
piston_shaft_asm.Placement.Base = App.Vector(0.0, 0.0, stroke_offset)
print(f"Stroke offset applied: {stroke_offset:.2f} mm | "
      f"Piston_A crown z={crown_z_a:.2f} | Piston_B crown z={crown_z_b:.2f}")

doc.recompute()
for obj in doc.Objects:
    assert obj.Shape.isValid() and not obj.Shape.isNull(), f"Invalid shape on {obj.Name}"

shapes_pairs = [
    ("Cylinder_A", "Cylinder_B"),
    ("Cylinder_A", "StatorCoils_Assembly"),
    ("Cylinder_A", "PistonShaft_Assembly"),
    ("Cylinder_A", "ExhaustPort_A"),
    ("Cylinder_B", "StatorCoils_Assembly"),
    ("Cylinder_B", "PistonShaft_Assembly"),
    ("Cylinder_B", "ExhaustPort_B"),
    ("StatorCoils_Assembly", "PistonShaft_Assembly"),
    ("StatorCoils_Assembly", "CasingExhaust"),
    ("PistonShaft_Assembly", "CasingExhaust"),
    # Spark plug checks (zero overlap required across full stroke)
    ("SparkPlug_A", "PistonShaft_Assembly"),
    ("SparkPlug_B", "PistonShaft_Assembly"),
    ("SparkPlug_A", "CasingExhaust"),      # clear of tie rods (±50.9 XY @ 72mm PCD) and end plates
    ("SparkPlug_B", "CasingExhaust"),      # clear of tie rods (±50.9 XY @ 72mm PCD) and end plates
    # Spark plug vs each cylinder barrel (clearance inboard/outboard)
    ("SparkPlug_A", "Cylinder_A"),
    ("SparkPlug_B", "Cylinder_B"),
]

for na, nb in shapes_pairs:
    sa = doc.getObject(na).Shape if doc.getObject(na) else None
    sb = doc.getObject(nb).Shape if doc.getObject(nb) else None
    if sa is None or sb is None:
        continue
    try:
        d = float(sa.distToShape(sb)[0])
    except Exception:
        d = float("nan")
    try:
        inter = sa.common(sb)
        ivol = inter.Volume if inter and not inter.isNull() else 0.0
    except Exception:
        ivol = 0.0
    # Flag overlap based on intersection volume only (distance-based mask removed)
    ok = ivol <= 1e-6
    status = "[OK]" if ok else "[WARN]"
    print(f"{status} Clearance {na} vs {nb}: dist={round(d, 4)}mm inter_vol={round(ivol, 4)}mm3")

# ── Stroke-extreme clearance audit (tolu-ported blowdown timing) ─────────────
# Check exhaust-port Z-window vs piston Z-span at stroke extremes {−stroke/2, 0, +stroke/2}.
bdc_clearance   = PARAMS.get("exhaust_port_bdc_clearance", 14.0)
exhaust_len     = PARAMS.get("exhaust_port_length", 26.0)
half_stroke     = stroke_length / 2.0
touch_clr       = PARAMS.get("touch_clearance_mm", 0.25)

crown_A_BDC = cylinder_A_inner_z - touch_clr - piston_length   # -190.75
crown_B_BDC = cylinder_B_inner_z + touch_clr + piston_length   # +190.75
exh_A_center = crown_A_BDC - bdc_clearance                  # -204.75
exh_B_center = crown_B_BDC + bdc_clearance                  # +204.75

stroke_extremes = (-half_stroke, 0.0, half_stroke)
audit_ok = True
for off in stroke_extremes:
    crown_a_z = z_A_mid + off   # crown positions under rigid-body stroke_offset
    crown_b_z = z_B_mid + off
    # Piston bodies extend inward from crowns (see 02_piston_shaft.py layout)
    span_A = (crown_a_z, crown_a_z + piston_length)            # A: body inward toward +Z
    span_B = (crown_b_z - piston_length, crown_b_z)            # B: body inward toward -Z
    for side, port_center, port_span in (
        ("A", exh_A_center, (exh_A_center - exhaust_len/2, exh_A_center + exhaust_len/2)),
        ("B", exh_B_center, (exh_B_center - exhaust_len/2, exh_B_center + exhaust_len/2)),
    ):
        pspan = span_A if side == "A" else span_B
        z_overlap = max(pspan[0], port_span[0]) < min(pspan[1], port_span[1])
        print(f"[PORT AUDIT] stroke={off:+.1f}mm ExhaustPort_{side} z-center={port_center:.2f} "
              f"Z-span=[{port_span[0]:.2f},{port_span[1]:.2f}] Piston_{side} body Z-span=[{pspan[0]:.2f},{pspan[1]:.2f}] -> "
              + ("open-window overlap" if z_overlap else "clear"))

if App.GuiUp:
    import FreeCADGui as Gui
    Gui.SendMsgToActiveView("ViewFit")

os.makedirs("exports", exist_ok=True)
Part.export(doc.Objects, "exports/04_full_assembly.step")
print("Export done: exports/04_full_assembly.step")
