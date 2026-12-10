# 06_presentation_motion.py
# Simple non-blocking Z-axis reciprocating motion of PistonShaft_Assembly in FreeCAD GUI.
# Leaves 04_full_assembly.py and all geometry dimensions untouched.
import os, sys, math
sys.path.insert(0, r"C:/CLERE Cad")
os.chdir(r"C:/CLERE Cad")

import FreeCAD as App
import Part
from params import PARAMS

# Parameters
stroke_length = PARAMS.get("stroke_length", 60.0)
half_stroke = stroke_length / 2.0   # 30.0 mm
amplitude     = stroke_length / 2.0            # 30.0 mm (requested)
stroke_offset = PARAMS.get("stroke_offset", 0.0)

# Geometry references (always defined, even when reusing an existing doc)
cylinder_A_inner_z = PARAMS.get("cylinder_A_inner_z", -142.5)
cylinder_B_inner_z = PARAMS.get("cylinder_B_inner_z", 142.5)
liner_length       = PARAMS.get("liner_length", 160.0)

# Motion timing defaults
step_rad = 0.10
interval_ms = 30
ignition_lead_mm = PARAMS.get("ignition_lead_mm", 3.0)

# Document setup
DOC_NAME = "CLERE_Full_Assembly"

if DOC_NAME in App.listDocuments():
    doc = App.getDocument(DOC_NAME)
    App.setActiveDocument(DOC_NAME)
    print(f"Reusing existing document: {DOC_NAME}")
    # Set cylinder transparency for interior visibility
    if App.GuiUp:
        import FreeCADGui as Gui
        for obj_name in ("Cylinder_A", "Cylinder_B"):
            gobj = Gui.ActiveDocument.getObject(obj_name) if Gui.ActiveDocument else None
            if gobj:
                gobj.Transparency = 70
        Gui.SendMsgToActiveView("ViewFit")
else:
    # Build assembly by running 04_full_assembly.py logic inline
    import Import
    doc = App.newDocument(DOC_NAME)
    App.setActiveDocument(DOC_NAME)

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
            shapes = [obj.Shape for obj in temp_doc.Objects
                      if hasattr(obj, "Shape") and obj.Shape and not obj.Shape.isNull()]
            if not shapes:
                raise RuntimeError(f"No valid shapes found in STEP file: {step_path}")
            return Part.makeCompound(shapes) if len(shapes) > 1 else shapes[0]
        finally:
            App.closeDocument(temp_name)
            App.setActiveDocument(doc.Name)

    def add_part(name, shape, target_doc=doc):
        obj = target_doc.addObject("Part::Feature", name)
        obj.Shape = shape
        return obj

    cylinder_A = add_part("Cylinder_A", load_step(r"C:/CLERE Cad/exports/01_finned_cylinder.step"))
    cylinder_B = add_part("Cylinder_B", load_step(r"C:/CLERE Cad/exports/01_finned_cylinder.step"))
    piston_shaft_asm = add_part("PistonShaft_Assembly", load_step(r"C:/CLERE Cad/exports/02_piston_shaft.step"))
    stator_asm = add_part("StatorCoils_Assembly", load_step(r"C:/CLERE Cad/exports/03_stator_coils.step"))
    casing_asm = add_part("CasingExhaust", load_step(r"C:/CLERE Cad/exports/05_casing_exhaust.step"))

    # Position cylinders
    cylinder_A_inner_z = PARAMS.get("cylinder_A_inner_z", -142.5)
    cylinder_B_inner_z = PARAMS.get("cylinder_B_inner_z", 142.5)
    liner_length = PARAMS.get("liner_length", 160.0)

    cylinder_A.Placement.Base = App.Vector(0.0, 0.0, cylinder_A_inner_z)
    cylinder_A.Placement.Rotation = App.Rotation(App.Vector(0, 1, 0), 180.0)
    cylinder_B.Placement.Base = App.Vector(0.0, 0.0, cylinder_B_inner_z)

    piston_shaft_asm.Placement.Base = App.Vector(0.0, 0.0, stroke_offset)

    doc.recompute()
    
    # Set cylinder transparency for interior visibility
    if App.GuiUp:
        import FreeCADGui as Gui
        for obj_name in ("Cylinder_A", "Cylinder_B"):
            obj = doc.getObject(obj_name)
            if obj:
                Gui.ActiveDocument.getObject(obj_name).ShapeColor = (0.6, 0.6, 0.6, 0.3)
                Gui.ActiveDocument.getObject(obj_name).Transparency = 70
        Gui.SendMsgToActiveView("ViewFit")
    
    print(f"Built new document: {DOC_NAME}")

# Get PistonShaft_Assembly and neighbours
piston_shaft_asm = doc.getObject("PistonShaft_Assembly")
if piston_shaft_asm is None:
    raise RuntimeError("PistonShaft_Assembly not found in document")

# Geometric containment references
cylinder_A_outer_end = cylinder_A_inner_z - liner_length      # -302.5
cylinder_B_outer_end = cylinder_B_inner_z + liner_length      # +302.5
cylinder_A_inner_face = cylinder_A_inner_z                    # -142.5
cylinder_B_inner_face = cylinder_B_inner_z                   # +142.5
z_A_mid = (cylinder_A_outer_end + cylinder_A_inner_face) / 2.0   # -222.5
z_B_mid = (cylinder_B_inner_face + cylinder_B_outer_end) / 2.0   # +222.5

# Neutral working-crown positions (derived from params + formula, matching 02/04)
# z_A_mid / z_B_mid already equal (cylinder outer+inner)/2; crown = mid ∓ half piston length
half_piston = (PARAMS.get("piston_length", 48.0)) / 2.0
z_A_crown_0 = z_A_mid - half_piston   # -246.5
z_B_crown_0 = z_B_mid + half_piston   # +246.5

# Closed-end wall targets with touch clearance (end plates close cylinder outer ends)
touch_clearance_mm = PARAMS.get("touch_clearance_mm", 0.25)
z_A_end_target = cylinder_A_outer_end + touch_clearance_mm   # -302.25
z_B_end_target = cylinder_B_outer_end - touch_clearance_mm   # +302.25

# Crown-reach displacements to touch cylinder closed ends
disp_left_max  = z_A_end_target - z_A_crown_0    # -79.75 mm  (move toward -Z)
disp_right_max = z_B_end_target - z_B_crown_0    # +79.75 mm  (move toward +Z)

SAFETY_MARGIN = touch_clearance_mm   # 0.25 mm — crowns touch ends cleanly
piston_len = PARAMS.get("piston_length", 48.0)
shaft_len  = PARAMS["shaft_length"]

dz_upper_limits = []
dz_lower_limits = []
dz_upper_limits.append(((cylinder_A_inner_face - SAFETY_MARGIN) - (z_A_crown_0 + piston_len), "Piston_A toe vs Cylinder_A inner face"))
dz_lower_limits.append(((cylinder_B_inner_face + SAFETY_MARGIN) - (z_B_crown_0 - piston_len), "Piston_B toe vs Cylinder_B inner face"))
dz_upper_limits.append(((cylinder_B_outer_end - SAFETY_MARGIN) - (shaft_len / 2.0), "Coupling_Shaft +Z end vs Cylinder_B outer end"))
dz_lower_limits.append(((cylinder_A_outer_end + SAFETY_MARGIN) + (shaft_len / 2.0), "Coupling_Shaft -Z end vs Cylinder_A outer end"))
dz_lower_limits.append(((cylinder_A_outer_end + SAFETY_MARGIN) - z_A_crown_0, "Piston_A crown vs Cylinder_A outer end"))
dz_upper_limits.append(((cylinder_B_outer_end - SAFETY_MARGIN) - z_B_crown_0, "Piston_B crown vs Cylinder_B outer end"))

upper_lim = min(l for l, _ in dz_upper_limits)
upper_reason = next(r for l, r in dz_upper_limits if l == upper_lim)
lower_lim = max(l for l, _ in dz_lower_limits)
lower_reason = next(r for l, r in dz_lower_limits if l == lower_lim)

disp_right_effective = min(disp_right_max, upper_lim)   # +30.0 mm
disp_left_effective  = max(disp_left_max,  lower_lim)   # -30.0 mm
if disp_right_effective < disp_right_max:
    print(f"[LIMIT] +Z travel clamped {disp_right_max:+.3f} -> {disp_right_effective:+.3f} mm ({upper_reason})")
if disp_left_effective > disp_left_max:
    print(f"[LIMIT] -Z travel clamped {disp_left_max:+.3f} -> {disp_left_effective:+.3f} mm ({lower_reason})")

motion_amplitude_left  = abs(disp_left_effective)
motion_amplitude_right = abs(disp_right_effective)
safe_amplitude = min(motion_amplitude_left, motion_amplitude_right)

def get_containment_report():
    print("\n=== CONTAINMENT REPORT ===")
    print(f"  Neutral crown A: z={z_A_crown_0:.2f} mm | Neutral crown B: z={z_B_crown_0:.2f} mm")
    print(f"  Cylinder_A closed-end target: z={z_A_end_target:.2f} mm | disp_left_max={disp_left_max:+.2f} mm")
    print(f"  Cylinder_B closed-end target: z={z_B_end_target:.2f} mm | disp_right_max={disp_right_max:+.2f} mm")
    print(f"  disp_left_effective={disp_left_effective:+.2f} mm | disp_right_effective={disp_right_effective:+.2f} mm")
    for off in (disp_left_effective, 0.0, disp_right_effective):
        piston_shaft_asm.Placement.Base = App.Vector(0.0, 0.0, off)
        doc.recompute()
        pdb = piston_shaft_asm.Shape.BoundBox
        top_z = pdb.ZMax
        bot_z = pdb.ZMin
        ok_top = top_z <= cylinder_B_outer_end - SAFETY_MARGIN
        ok_bot = bot_z >= cylinder_A_outer_end + SAFETY_MARGIN
        crown_a = z_A_crown_0 + off
        crown_b = z_B_crown_0 + off
        crown_ok = ((cylinder_A_outer_end + SAFETY_MARGIN) <= crown_a <= (cylinder_A_inner_face - SAFETY_MARGIN)) and ((cylinder_B_inner_face + SAFETY_MARGIN) <= crown_b <= (cylinder_B_outer_end - SAFETY_MARGIN))
        status = "[OK]" if (ok_top and ok_bot and crown_ok) else "[WARN]"
        print(f"  {status} stroke={off:+.2f} assemblyZ=[{bot_z:+.2f},{top_z:+.2f}] crown_A={crown_a:+.2f} crown_B={crown_b:+.2f} crown_ok={crown_ok}")
    piston_shaft_asm.Placement.Base = App.Vector(0.0, 0.0, 0.0)
    doc.recompute()

get_containment_report()
print(f"Safe motion amplitude: left={motion_amplitude_left:.3f} mm  right={motion_amplitude_right:.3f} mm")

# --- Detailed part-level Z bounds at neutral and at +/- safe_amplitude ---
def _print_part_bounds(off):
    print(f"\n--- Part Z bounds at stroke = {off:+.3f} mm ---")
    for pname in ("Cylinder_A", "Cylinder_B", "PistonShaft_Assembly"):
        obj = doc.getObject(pname)
        if obj is None:
            print(f"  {pname}: <not in document>")
            continue
        bb = obj.Shape.BoundBox
        print(f"  {pname}: ZMin={bb.ZMin:.3f}  ZMax={bb.ZMax:.3f}")
    print(f"  Coupling_Shaft: ZMin={-shaft_len/2 + off:.3f}  ZMax={+shaft_len/2 + off:.3f}")
    print(f"  Piston_A: ZMin={z_A_crown_0 + off:.3f}  ZMax={z_A_crown_0 + piston_len + off:.3f}")
    print(f"  Piston_B: ZMin={z_B_crown_0 - piston_len + off:.3f}  ZMax={z_B_crown_0 + off:.3f}")

for _off in (disp_left_effective, 0.0, disp_right_effective):
    piston_shaft_asm.Placement.Base = App.Vector(0.0, 0.0, _off)
    doc.recompute()
    _print_part_bounds(_off)

# Motion state
phase = 0.0
timer = None
running = False

def _fetch_piston_shaft():
    """Re-fetch PistonShaft_Assembly from the active CLERE_Full_Assembly document.
    Returns (doc, obj) or (None, None) if document/object is gone."""
    if DOC_NAME not in App.listDocuments():
        return None, None
    d = App.getDocument(DOC_NAME)
    o = d.getObject("PistonShaft_Assembly")
    if o is None:
        return d, None
    return d, o


def _update_motion():
    global phase, timer, piston_shaft_asm, doc
    # Safely re-fetch document + object each tick to avoid stale C++ references
    d, obj = _fetch_piston_shaft()
    if d is None or obj is None:
        if timer is not None:
            timer.stop()
            timer = None
            App._clere_motion_timer = None
        running = False
        print("[MOTION] Document or PistonShaft_Assembly no longer exists; timer stopped.")
        return
    doc = d
    piston_shaft_asm = obj

    phase += 2*math.pi * interval_ms/1000.0
    s = math.sin(phase)
    if s < 0:
        z_pos = s * abs(disp_left_effective)    # toward -Z
    else:
        z_pos = s * abs(disp_right_effective)   # toward +Z
    piston_shaft_asm.Placement.Base = App.Vector(0.0, 0.0, z_pos)
    # Ignition cue: within ignition_lead_mm of outer end?
    # Crown position = neutral crown + stroke offset (absolute Z), then compare to outer TDC limit.
    cyl_A_outer = cylinder_A_inner_z - liner_length   # -302.5
    cyl_B_outer = cylinder_B_inner_z + liner_length   # +302.5
    crown_A = z_A_crown_0 + z_pos   # absolute crown position (e.g., -246.5 + offset)
    crown_B = z_B_crown_0 + z_pos   # absolute crown position (e.g., +246.5 + offset)
    if abs(crown_A - cyl_A_outer) <= ignition_lead_mm:
        ign_A = "IGN_A"
    else:
        ign_A = None
    if abs(crown_B - cyl_B_outer) <= ignition_lead_mm:
        ign_B = "IGN_B"
    else:
        ign_B = None
    print(f"Ignition state: A={ign_A}, B={ign_B}")
    doc.recompute()
    if App.GuiUp:
        import FreeCADGui as Gui
        Gui.updateGui()
    if timer is not None:
        timer.start(interval_ms)

def get_ignition_state():
    """
    Return ('IGN_A', 'IGN_B') or (None, None) depending on whether the PistonShaftAssembly Z-position
    is within `ignition_lead_mm` of the outer TDC travel limit for Cylinder_A (-302.5 mm)
    and Cylinder_B (+302.5 mm).
    Uses module-level globals: cylinder_A_inner_z, cylinder_B_inner_z, liner_length,
    ignition_lead_mm.
    """
    cyl_A_outer = cylinder_A_inner_z - liner_length   # -302.5
    cyl_B_outer = cylinder_B_inner_z + liner_length   # +302.5
    d, obj = _fetch_piston_shaft()
    if d is None or obj is None:
        return None, None
    z = obj.Placement.Base.z
    crown_A = z_A_crown_0 + z
    crown_B = z_B_crown_0 + z
    ign_A = "IGN_A" if abs(crown_A - cyl_A_outer) <= ignition_lead_mm else None
    ign_B = "IGN_B" if abs(crown_B - cyl_B_outer) <= ignition_lead_mm else None
    return ign_A, ign_B


def start_motion(step_rad=0.10, interval_ms=30, requested_amplitude=None):
    global timer, running, phase, amplitude
    if requested_amplitude is None:
        requested_amplitude = stroke_length / 2.0
    amplitude = min(requested_amplitude, safe_amplitude)
    if amplitude < requested_amplitude:
        print(f"[WARN] Requested amplitude {requested_amplitude:.3f} mm clamped to safe {amplitude:.3f} mm")
    if running:
        stop_motion(reset_to_neutral=False)
    phase = 0.0  # Start at neutral (sin(0) = 0)
    if App.GuiUp:
        try:
            from PySide6.QtCore import QTimer
        except ImportError:
            try:
                from PySide2.QtCore import QTimer
            except ImportError:
                from PyQt5.QtCore import QTimer
        timer = QTimer()
        timer.timeout.connect(_update_motion)
        timer.start(interval_ms)
        App._clere_motion_timer = timer
    running = True
    print(f"Motion started: amplitude={amplitude:.1f} mm (left={motion_amplitude_left:.1f}, right={motion_amplitude_right:.1f}), step_rad={step_rad}, interval={interval_ms} ms")

def stop_motion(reset_to_neutral=True):
    global timer, running
    if timer is not None:
        timer.stop()
        timer = None
        App._clere_motion_timer = None
    if reset_to_neutral:
        d, obj = _fetch_piston_shaft()
        if d is not None and obj is not None:
            obj.Placement.Base = App.Vector(0.0, 0.0, 0.0)
            d.recompute()
            if App.GuiUp:
                import FreeCADGui as Gui
                Gui.updateGui()
    running = False
    print("Motion stopped")

def set_stroke_offset(offset):
    global amplitude
    # Clamp to asymmetric effective range
    offset = max(-disp_left_effective, min(disp_right_effective, offset))
    d, obj = _fetch_piston_shaft()
    if d is not None and obj is not None:
        obj.Placement.Base = App.Vector(0.0, 0.0, offset)
        d.recompute()
        if App.GuiUp:
            import FreeCADGui as Gui
            Gui.updateGui()
        print(f"Stroke offset set to {offset:.3f} mm")
    else:
        print("[set_stroke_offset] Document or PistonShaft_Assembly not available; offset not applied.")

# Auto-start when run in FreeCAD GUI
if App.GuiUp:
    start_motion(requested_amplitude=stroke_length / 2.0)
    print("Auto-started motion (App.GuiUp=True)")
else:
    print("App.GuiUp=False; motion not started. Call start_motion() manually in GUI.")
