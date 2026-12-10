# 07_natural_materials.py
# Applies realistic natural engineering material colors and surface finishes
# to CLERE_Full_Assembly in FreeCAD GUI without modifying geometry or motion logic.
#
# Rules compliance:
#   - All FreeCADGui calls guarded by `if App.GuiUp:`
#   - No `if __name__ == "__main__":` (targets FreeCADCmd.exe)
import sys, os
sys.path.insert(0, r"C:/CLERE Cad")
os.chdir(r"C:/CLERE Cad")
import FreeCAD as App
from params import PARAMS

# ─────────────────────────────────────────────────────────────────────────────
# Derived key Z positions / dimensions from params (single source of truth)
# ─────────────────────────────────────────────────────────────────────────────

_stroke_length  = PARAMS.get("stroke_length", 60.0)
_half_stroke    = _stroke_length / 2.0
_cyl_A_inner    = PARAMS.get("cylinder_A_inner_z", -142.5)
_cyl_B_inner    = PARAMS.get("cylinder_B_inner_z", 142.5)
_liner_len      = PARAMS.get("liner_length", 160.0)
_z_A_outer      = _cyl_A_inner - _liner_len   # -302.5
_z_B_outer      = _cyl_B_inner + _liner_len   # +302.5
_z_A_mid_crown  = (_z_A_outer + _cyl_A_inner) / 2.0 - 24.0   # -246.5
_z_B_mid_crown  = (_cyl_B_inner + _z_B_outer) / 2.0 + 24.0   # +246.5

_trans_len      = PARAMS.get("translator_length", 64.0)
_trans_half     = _trans_len / 2.0   # 32.0
_ceramic_len    = PARAMS.get("ceramic_barrier_length", 18.0)
_ceramic_outer  = _trans_half + _ceramic_len   # 32 + 18 = 50.0
_magnet_layers  = PARAMS.get("magnet_layers", 3)
_magnet_thk     = PARAMS.get("magnet_layer_thickness", 2.5)
_magnet_gap     = PARAMS.get("magnet_air_gap", 1.2)
_magnet_stack_r = PARAMS.get("translator_core_width", 28.0) / 2.0 + _magnet_layers * (_magnet_thk + _magnet_gap)  # ~25.1
_coil_radial_thk = PARAMS.get("coil_radial_thickness", 14.0)
_back_iron_thk   = PARAMS.get("back_iron_thickness", 6.0)

# ─────────────────────────────────────────────────────────────────────────────
# MATERIAL_PALETTE — Natural engineering material colors & finishes
# Shininess kept in 0.25–0.75 range to avoid Coin3D highlight blowout.
# Z-band boundaries derived from params.py values.
# ─────────────────────────────────────────────────────────────────────────────

MATERIAL_PALETTE = {
    # ── Casing & Exhaust Frame — structural silver-steel ──────────────────────
    "CasingExhaust": {
        "color":      (0.72, 0.75, 0.79),
        "specular":   (0.85, 0.88, 0.92),
        "shininess":  0.65,
        "ambient":    (0.20, 0.21, 0.22),
    },

    # ── Finned Cylinder Barrels — machined / heat-treated steel ───────────────
    "Cylinder_A": {
        "color":      (0.52, 0.56, 0.62),
        "specular":   (0.65, 0.70, 0.78),
        "shininess":  0.50,
        "ambient":    (0.14, 0.15, 0.17),
    },
    "Cylinder_B": {
        "color":      (0.52, 0.56, 0.62),
        "specular":   (0.65, 0.70, 0.78),
        "shininess":  0.50,
        "ambient":    (0.14, 0.15, 0.17),
    },

    # ── Piston Shaft Assembly — per-face by Z-band + radial band ──────────────
    # Bright ground steel for pistons/shaft, dark electrical steel for translator
    # core & magnets, warm ceramic for thermal barriers.
    "PistonShaft_Assembly": {
        "shininess_default": 0.75,
        "per_face": {
            "z_bands": [
                # (z_min, z_max, material_dict)
                # Piston_A region (crowns at -246.5, piston length 48)
                (float("-inf"), -250.0,
                    {"color": (0.80, 0.83, 0.87), "specular": (0.92, 0.94, 0.96),
                     "shininess": 0.75, "ambient": (0.22, 0.23, 0.24)}),
                (-250.0, -220.0,
                    {"color": (0.80, 0.83, 0.87), "specular": (0.92, 0.94, 0.96),
                     "shininess": 0.75, "ambient": (0.22, 0.23, 0.24)}),
                # Coupling shaft mid region (ground steel)
                (-220.0, -_ceramic_outer,
                    {"color": (0.78, 0.81, 0.85), "specular": (0.90, 0.92, 0.94),
                     "shininess": 0.70, "ambient": (0.21, 0.22, 0.23)}),
                # Ceramic Barrier A
                (-_ceramic_outer, -_trans_half,
                    {"color": (0.86, 0.84, 0.78), "specular": (0.92, 0.90, 0.85),
                     "shininess": 0.25, "ambient": (0.30, 0.29, 0.27)}),
                # Translator core (electrical silicon steel)
                (-_trans_half, _trans_half,
                    {"color": (0.26, 0.28, 0.32), "specular": (0.40, 0.42, 0.46),
                     "shininess": 0.45, "ambient": (0.07, 0.08, 0.09)}),
                # Ceramic Barrier B
                (_trans_half, _ceramic_outer,
                    {"color": (0.86, 0.84, 0.78), "specular": (0.92, 0.90, 0.85),
                     "shininess": 0.25, "ambient": (0.30, 0.29, 0.27)}),
                # Coupling shaft mid region (ground steel)
                (_ceramic_outer, 220.0,
                    {"color": (0.78, 0.81, 0.85), "specular": (0.90, 0.92, 0.94),
                     "shininess": 0.70, "ambient": (0.21, 0.22, 0.23)}),
                # Piston_B region (crowns at +246.5)
                (220.0, 250.0,
                    {"color": (0.80, 0.83, 0.87), "specular": (0.92, 0.94, 0.96),
                     "shininess": 0.75, "ambient": (0.22, 0.23, 0.24)}),
                (250.0, float("inf"),
                    {"color": (0.80, 0.83, 0.87), "specular": (0.92, 0.94, 0.96),
                     "shininess": 0.75, "ambient": (0.22, 0.23, 0.24)}),
            ],
            "radial_bands": [
                # (r_min, r_max, material_dict) — applied when face center radial
                # distance falls in this range AND z-band did not match
                # Magnet stacks (outer radius ~25.1, inner ~14)
                (14.0, _magnet_stack_r + 1.0,
                    {"color": (0.26, 0.28, 0.32), "specular": (0.40, 0.42, 0.46),
                     "shininess": 0.45, "ambient": (0.07, 0.08, 0.09)}),
            ],
        },
    },

    # ── Stator Coils Assembly — per-face by radial distance ───────────────────
    # Warm copper for windings, dark silicon steel for back-iron,
    # medium steel for mounting collars.
    "StatorCoils_Assembly": {
        "shininess_default": 0.60,
        "per_face": {
            "radial_bands": [
                # (r_min, r_max, material_dict)
                # Copper windings (innermost, r ≈ 0–45)
                (0.0, 45.0,
                    {"color": (0.78, 0.43, 0.20), "specular": (0.90, 0.55, 0.30),
                     "shininess": 0.60, "ambient": (0.22, 0.12, 0.06)}),
                # Laminated back-iron (r ≈ 45–60)
                (45.0, 60.0,
                    {"color": (0.26, 0.28, 0.32), "specular": (0.40, 0.42, 0.46),
                     "shininess": 0.45, "ambient": (0.07, 0.08, 0.09)}),
                # Mounting / collar steel (r > 60)
                (60.0, float("inf"),
                    {"color": (0.52, 0.56, 0.62), "specular": (0.65, 0.70, 0.78),
                     "shininess": 0.50, "ambient": (0.14, 0.15, 0.17)}),
            ],
        },
    },
}

# Spark plug materials ──────────────────────────────────────────────────────
# Per-face by radial distance: inner electrode (r < 2 mm) = warm copper,
# insulator/body (r >= 2 mm) = ceramic tone.
MATERIAL_PALETTE["SparkPlug_A"] = {
    "shininess_default": 0.45,
    "per_face": {
        "radial_bands": [
            # Electrode tip (r < 2 mm) — warm copper
            (0.0, 2.0,
                {"color": (0.78, 0.43, 0.20), "specular": (0.90, 0.55, 0.30),
                 "shininess": 0.60, "ambient": (0.22, 0.12, 0.06)}),
            # Insulator / body (r >= 2 mm) — ceramic tone
            (2.0, float("inf"),
                {"color": (0.86, 0.84, 0.78), "specular": (0.92, 0.90, 0.85),
                 "shininess": 0.25, "ambient": (0.30, 0.29, 0.27)}),
        ],
    },
}
MATERIAL_PALETTE["SparkPlug_B"] = MATERIAL_PALETTE["SparkPlug_A"].copy()

# ── Helper functions
# ─────────────────────────────────────────────────────────────────────────────

def _get_document():
    """Locate the open CLERE_Full_Assembly document, or load from full assembly STEP."""
    if "CLERE_Full_Assembly" in App.listDocuments():
        return App.getDocument("CLERE_Full_Assembly")

    import Import
    full_step = r"C:/CLERE Cad/exports/04_full_assembly.step"
    if not os.path.exists(full_step) or os.path.getsize(full_step) == 0:
        raise FileNotFoundError(f"Missing or empty full assembly STEP: {full_step}")

    doc = App.newDocument("CLERE_Full_Assembly")
    App.setActiveDocument("CLERE_Full_Assembly")
    Import.insert(full_step, "CLERE_Full_Assembly")
    doc.recompute()
    return doc


def _apply_material_to_viewobject(gobj, material):
    """Apply base color, specular, shininess, ambient to a ViewObject with safe fallbacks."""
    color = material.get("color", (0.6, 0.6, 0.6))
    specular = material.get("specular", (0.5, 0.5, 0.5))
    shininess = material.get("shininess", 0.5)
    ambient = material.get("ambient", (0.2, 0.2, 0.2))

    try:
        gobj.ShapeColor = (color[0], color[1], color[2], 0.0)
    except Exception:
        pass
    try:
        gobj.SpecularColor = (specular[0], specular[1], specular[2])
    except Exception:
        pass
    try:
        gobj.Shininess = shininess
    except Exception:
        pass
    try:
        mat = gobj.Material
        mat.AmbientColor = (ambient[0], ambient[1], ambient[2])
        mat.DiffuseColor = (color[0], color[1], color[2])
        mat.SpecularColor = (specular[0], specular[1], specular[2])
        mat.EmissiveColor = (0.0, 0.0, 0.0)
        mat.Shininess = shininess
        gobj.Material = mat
    except Exception:
        pass


def _face_center_z(face):
    """Return the Z coordinate of the face's center of mass."""
    try:
        return face.CenterOfMass.z
    except Exception:
        try:
            return face.BoundBox.Center.z
        except Exception:
            return 0.0


def _face_radial_dist(face):
    """Return the radial distance sqrt(x^2+y^2) of the face's center of mass."""
    try:
        c = face.CenterOfMass
        return (c.x ** 2 + c.y ** 2) ** 0.5
    except Exception:
        try:
            c = face.BoundBox.Center
            return (c.x ** 2 + c.y ** 2) ** 0.5
        except Exception:
            return 0.0


def _apply_per_face_colors(gobj, shape, rules):
    """Apply per-face diffuse/specular/shininess/ambient based on Z-band and/or radial bands."""
    faces = shape.Faces
    if not faces:
        return

    z_bands = rules.get("z_bands", [])
    radial_bands = rules.get("radial_bands", [])
    shininess_default = rules.get("shininess_default", 0.5)

    # Build per-face rule data for every face
    face_data = []
    for face in faces:
        fz = _face_center_z(face)
        fr = _face_radial_dist(face)

        matched_mat = None
        for z_min, z_max, mat in z_bands:
            if z_min <= fz <= z_max:
                matched_mat = mat
                break
        if matched_mat is None:
            for r_min, r_max, mat in radial_bands:
                if r_min <= fr <= r_max:
                    matched_mat = mat
                    break
        if matched_mat is None:
            matched_mat = {
                "color": (0.6, 0.6, 0.6),
                "specular": (0.5, 0.5, 0.5),
                "shininess": shininess_default,
                "ambient": (0.2, 0.2, 0.2),
            }
        face_data.append({
            "color": matched_mat["color"],
            "specular": matched_mat.get("specular", (0.5, 0.5, 0.5)),
            "shininess": matched_mat.get("shininess", shininess_default),
            "ambient": matched_mat.get("ambient", (0.2, 0.2, 0.2)),
        })

    # Apply per-face attributes to each face
    for idx, fdata in enumerate(face_data):
        face = faces[idx]
        try:
            face.Color = fdata["color"]
        except Exception:
            pass
        try:
            gobj.SpecularColor = fdata["specular"]
        except Exception:
            pass
        try:
            gobj.Shininess = fdata["shininess"]
        except Exception:
            pass
        try:
            gobj.AmbientColor = fdata["ambient"]
        except Exception:
            pass

    # Optionally set a global DiffuseColor (first face's color)
    if face_data:
        try:
            gobj.DiffuseColor = face_data[0]["color"]
        except Exception:
            pass


# ─────────────────────────────────────────────────────────────────────────────
# Public API
# ─────────────────────────────────────────────────────────────────────────────

def apply_natural_colors(doc=None):
    """
    Apply realistic natural engineering material colors to CLERE_Full_Assembly.
    Safe to call in both GUI and headless (headless is a no-op).
    """
    if not App.GuiUp:
        print("apply_natural_colors: GUI not available (headless), skipping.")
        return

    import FreeCADGui as Gui

    if doc is None:
        doc = _get_document()
    if doc is None:
        print("apply_natural_colors: No document available.")
        return

    print(f"apply_natural_colors: Processing document '{doc.Name}'...")

    for obj_name, mat_spec in MATERIAL_PALETTE.items():
        obj = doc.getObject(obj_name)
        if obj is None:
            # SparkPlug_A / SparkPlug_B are fused into Cylinder_A/Cylinder_B; skip gracefully if not separate objects.
            continue

        gobj = Gui.ActiveDocument.getObject(obj_name)
        if gobj is None:
            continue

        per_face_rules = mat_spec.get("per_face")

        if per_face_rules is not None:
            _apply_per_face_colors(gobj, obj.Shape, per_face_rules)
            default_mat = {
                "color": mat_spec.get("color", (0.6, 0.6, 0.6)),
                "specular": mat_spec.get("specular", (0.5, 0.5, 0.5)),
                "shininess": mat_spec.get("shininess_default", 0.5),
                "ambient": mat_spec.get("ambient", (0.2, 0.2, 0.2)),
            }
            _apply_material_to_viewobject(gobj, default_mat)
            print(f"  [OK] {obj_name}: per-face colors applied ({len(obj.Shape.Faces)} faces).")
        else:
            _apply_material_to_viewobject(gobj, mat_spec)
            print(f"  [OK] {obj_name}: whole-object material applied.")

    try:
        Gui.updateGui()
        Gui.SendMsgToActiveView("ViewFit")
    except Exception:
        pass

    print("apply_natural_colors: Done.")


def reset_default_colors(doc=None):
    """
    Revert all objects to standard grey (0.6, 0.6, 0.6) with default shininess.
    Safe to call in both GUI and headless (headless is a no-op).
    """
    if not App.GuiUp:
        print("reset_default_colors: GUI not available (headless), skipping.")
        return

    import FreeCADGui as Gui

    if doc is None:
        doc = App.ActiveDocument
    if doc is None:
        print("reset_default_colors: No active document.")
        return

    default_color = (0.6, 0.6, 0.6, 0.0)
    default_specular = (0.5, 0.5, 0.5)
    default_shininess = 0.5

    for obj in doc.Objects:
        if not hasattr(obj, "Shape") or obj.Shape is None:
            continue
        gobj = Gui.ActiveDocument.getObject(obj.Name)
        if gobj is None:
            continue

        try:
            gobj.ShapeColor = default_color
        except Exception:
            pass
        try:
            gobj.DiffuseColor = ()
        except Exception:
            pass
        try:
            gobj.SpecularColor = default_specular
        except Exception:
            pass
        try:
            gobj.Shininess = default_shininess
        except Exception:
            pass
        try:
            mat = gobj.Material
            mat.AmbientColor = (0.2, 0.2, 0.2)
            mat.DiffuseColor = (default_color[0], default_color[1], default_color[2])
            mat.SpecularColor = default_specular
            mat.EmissiveColor = (0.0, 0.0, 0.0)
            mat.Shininess = default_shininess
            gobj.Material = mat
        except Exception:
            pass

    try:
        Gui.updateGui()
        Gui.SendMsgToActiveView("ViewFit")
    except Exception:
        pass

    print("reset_default_colors: All objects reset to default grey.")


# ─────────────────────────────────────────────────────────────────────────────
# Top-level execution (no if __name__ == "__main__" per .clinerules)
# ─────────────────────────────────────────────────────────────────────────────
apply_natural_colors()