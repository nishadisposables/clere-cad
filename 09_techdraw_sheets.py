import os
import re
import sys
import datetime
from pathlib import Path
import FreeCAD as App
import Part
import TechDraw
import xml.sax.saxutils as saxutils
import xml.etree.ElementTree as ET

sys.path.insert(0, r"C:\CLERE Cad")
from params import PARAMS

# --- XML escaping helper ---
def escape_xml(s):
    return saxutils.escape(str(s), {'"': '&quot;', "'": '&apos;'})

# --- SVG fragment normalization ---
def normalize_svg_fragment(fragment):
    if not fragment:
        return ""
    fragment = re.sub(r"^\s*<\?xml[^>]*>\s*", "", fragment, flags=re.S)
    fragment = re.sub(r"^\s*<!DOCTYPE[^>]*>\s*", "", fragment, flags=re.S)
    return fragment.strip()

# --- Validate SVG with ElementTree ---
def validate_svg(svg_text):
    try:
        ET.fromstring(svg_text)
        return True, None
    except ET.ParseError as e:
        return False, str(e)

# --- A3 Landscape page geometry (mm) ---
A3_W = 420.0
A3_H = 297.0

# Sheet border / drawing frame in SVG coords
BORDER_RECT = {"x": 10.0, "y": 10.0, "w": 400.0, "h": 277.0}
FRAME_RECT  = {"x": 15.0,  "y": 15.0,  "w": 390.0,  "h": 267.0}

# --- Viewport / zone safe boxes for A3 landscape (non-overlapping) ---
VIEWPORT_ZONES = {
    "SideView":   {"x": 22.0, "y": 24.0,   "w": 233.0, "h": 151.0},   # Zone A — main elevation, center (138.5, 99.5)
    "EndView":    {"x": 270.0, "y": 24.0,   "w": 128.0, "h": 91.0},    # Zone B — upper-right, center (334, 69.5)
    "IsoView":    {"x": 270.0, "y": 122.0,  "w": 128.0, "h": 76.0},    # Zone C — mid-right, center (334, 160)
    "SpecBlock":  {"x": 18.0, "y": 205.0,  "w": 237.0, "h": 73.0},    # Zone D — bottom-left specs table
    "TitleBlock": {"x": 262.0, "y": 205.0,  "w": 140.0, "h": 73.0},    # Zone E — bottom-right title block
}

SHEETS = [
    {
        "id": "Sheet-01",
        "doc_name": "Sheet_01_Full_Assembly",
        "drawing_no": "CLERE-DWG-01",
        "title": "CLERE 3 kW Coupled Linear Engine — General Assembly",
        "sheet_label": "1 / 4",
        "step_file": "04_full_assembly.step",
        "scale": 0.25,
        "scale_text": "1:4",
        "views": [
            {"name": "SideView", "direction": (0.0, -1.0, 0.0), "x": 138.5, "y": 99.5},
            {"name": "EndView", "direction": (0.0, 0.0, 1.0), "x": 334.0, "y": 69.5},
            {"name": "IsoView", "direction": (0.577, -0.577, 0.577), "x": 334.0, "y": 160.0},
        ],
        "specs": [
            ("Overall Length (End Plates)",
             f"{2.0 * (abs(PARAMS['cylinder_A_inner_z']) + PARAMS['liner_length'] + PARAMS['end_plate_thickness']):.1f} mm"),
            ("Cylinder Inner / Outer Z",
             f"±{abs(PARAMS['cylinder_A_inner_z']):.1f} / ±{abs(PARAMS['cylinder_A_inner_z']) + PARAMS['liner_length']:.1f} mm"),
            ("Stroke / Half-Stroke",
             f"{PARAMS['stroke_length']:.1f} mm (±{0.5 * PARAMS['stroke_length']:.1f} mm)"),
            ("Stator Length / Air Gap",
             f"{PARAMS['stator_total_length']:.1f} mm / {PARAMS['stator_air_gap']:.2f} mm"),
            ("Tie-Rod PCD (Ø / R)",
             f"Ø{2.0 * PARAMS['tie_rod_pcd_radius']:.1f} mm (R{PARAMS['tie_rod_pcd_radius']:.1f} mm)"),
            ("Spark Plug Station Z",
             f"±{abs(PARAMS['cylinder_A_inner_z']) + PARAMS['liner_length'] - PARAMS['spark_plug_z_offset_from_outer']:.1f} mm"),
        ],
    },
    {
        "id": "Sheet-02",
        "doc_name": "Sheet_02_Finned_Cylinder",
        "drawing_no": "CLERE-DWG-02",
        "title": "CLERE 3 kW Coupled Linear Engine — Finned Cylinder & Liner",
        "sheet_label": "2 / 4",
        "step_file": "01_finned_cylinder.step",
        "scale": 0.5,
        "scale_text": "1:2",
        "views": [
            {"name": "SideView", "direction": (0.0, -1.0, 0.0), "x": 138.5, "y": 99.5},
            {"name": "EndView", "direction": (0.0, 0.0, 1.0), "x": 334.0, "y": 69.5},
            {"name": "IsoView", "direction": (0.577, -0.577, 0.577), "x": 334.0, "y": 160.0},
        ],
        "specs": [
            ("Bore / Liner Wall / Length",
             f"Ø{PARAMS['bore_diameter']:.1f} / {PARAMS['liner_wall']:.1f} / {PARAMS['liner_length']:.1f} mm"),
            ("Fin Tip Ø / Thickness / Pitch",
             f"Ø{PARAMS['fin_tip_diameter']:.1f} / {PARAMS['fin_thickness']:.1f} / {PARAMS['fin_pitch']:.1f} mm"),
            ("Fin Zone / Outward Shift",
             f"{PARAMS['fin_zone_length']:.1f} / {PARAMS['fin_outward_shift_mm']:.1f} mm"),
            ("Spark Plug Bore Ø / Offset",
             f"Ø{PARAMS['spark_plug_thread_diameter'] + 2.0 * PARAMS['spark_plug_bore_clearance']:.2f} / {PARAMS['spark_plug_z_offset_from_outer']:.1f} mm"),
        ],
    },
    {
        "id": "Sheet-03",
        "doc_name": "Sheet_03_Piston_Shaft_Translator",
        "drawing_no": "CLERE-DWG-03",
        "title": "CLERE 3 kW Coupled Linear Engine — Piston, Shaft & Translator",
        "sheet_label": "3 / 4",
        "step_file": "02_piston_shaft.step",
        "scale": 0.35,
        "scale_text": "1:2.86",
        "views": [
            {"name": "SideView", "direction": (0.0, -1.0, 0.0), "x": 138.5, "y": 99.5},
            {"name": "EndView", "direction": (0.0, 0.0, 1.0), "x": 334.0, "y": 69.5},
            {"name": "IsoView", "direction": (0.577, -0.577, 0.577), "x": 334.0, "y": 160.0},
        ],
        "specs": [
            ("Piston Ø / Length / Clearance",
             f"Ø{PARAMS['bore_diameter'] - 2.0 * PARAMS['piston_clearance_diametral']:.2f} / {PARAMS['piston_length']:.1f} / {PARAMS['piston_clearance_diametral']:.2f} mm"),
            ("Coupling Shaft Ø × Length",
             f"Ø{PARAMS['shaft_diameter']:.1f} × {PARAMS['shaft_length']:.1f} mm"),
            ("Translator Core W × L",
             f"{PARAMS['translator_core_width']:.1f}² × {PARAMS['translator_length']:.1f} mm"),
            ("Ceramic Barrier Ø × L",
             f"Ø{PARAMS['ceramic_barrier_od']:.1f} × {PARAMS['ceramic_barrier_length']:.1f} mm"),
            ("Magnet Stack",
             f"{PARAMS['magnet_layers']} layers × {PARAMS['magnet_layer_thickness']:.1f} mm ({PARAMS['magnet_pole_segments']} poles)"),
        ],
    },
    {
        "id": "Sheet-04",
        "doc_name": "Sheet_04_Stator_Casing_Exhaust",
        "drawing_no": "CLERE-DWG-04",
        "title": "CLERE 3 kW Coupled Linear Engine — Stator, Casing & Exhaust",
        "sheet_label": "4 / 4",
        "step_file": "05_casing_exhaust.step",
        "scale": 0.35,
        "scale_text": "1:2.86",
        "views": [
            {"name": "SideView", "direction": (0.0, -1.0, 0.0), "x": 138.5, "y": 99.5},
            {"name": "EndView", "direction": (0.0, 0.0, 1.0), "x": 334.0, "y": 69.5},
            {"name": "IsoView", "direction": (0.577, -0.577, 0.577), "x": 334.0, "y": 160.0},
        ],
        "specs": [
            ("Stator Length / Segments",
             f"{PARAMS['stator_total_length']:.1f} mm / {PARAMS['coil_axial_segments']} seg"),
            ("Coil Radial × Width / Back Iron",
             f"{PARAMS['coil_radial_thickness']:.1f} × {PARAMS['coil_width']:.1f} / {PARAMS['back_iron_thickness']:.1f} mm"),
            ("Casing Wall / End Plate",
             f"{PARAMS['casing_wall_thickness']:.1f} / {PARAMS['end_plate_thickness']:.1f} mm"),
            ("Tie Rods / PCD Radius",
             f"4× Ø{2.0 * PARAMS['tie_rod_radius']:.1f} mm @ R{PARAMS['tie_rod_pcd_radius']:.1f} mm"),
            ("Exhaust BDC Clearance",
             f"{PARAMS['exhaust_port_bdc_clearance']:.1f} mm (BDC mode: {PARAMS['exhaust_port_bdc_mode']})"),
        ],
    },
]

# ==============================================================================
# Helper functions
# ==============================================================================
def _populate_template_texts(template, sheet_cfg, today_str):
    """Populate ISO-A3 title-block editable fields (headless-safe)."""
    editable = getattr(template, "EditableTexts", None)
    if not isinstance(editable, dict):
        return
    updated = dict(editable)
    mapping = {
        "title": sheet_cfg["title"],
        "author": "Chandan Kumar",
        "drawn_by": "Chandan Kumar",
        "company": "CLERE R&D",
        "number": sheet_cfg["drawing_no"],
        "drawing_number": sheet_cfg["drawing_no"],
        "rev": "Rev A",
        "revision": "Rev A",
        "date": today_str,
        "scale": sheet_cfg["scale_text"],
        "sheet": sheet_cfg["sheet_label"],
        "units": "mm (ISO)",
    }
    for key in list(updated.keys()):
        low = key.lower()
        for token, val in mapping.items():
            if token in low:
                updated[key] = str(val)
                break
    template.EditableTexts = updated


# -----------------------------------------------------------------------------
# SVG measurement layer helpers
# -----------------------------------------------------------------------------
def _svg_dim_horizontal(cx, cy, length_px, label, color="#b00020", font_size=9):
    half = length_px / 2.0
    x1 = cx - half
    x2 = cx + half
    arrow = 7
    pts_l = f"{x1:.2f},{cy:.2f} {x1+arrow:.2f},{cy-3:.2f} {x1+arrow:.2f},{cy+3:.2f}"
    pts_r = f"{x2:.2f},{cy:.2f} {x2-arrow:.2f},{cy-3:.2f} {x2-arrow:.2f},{cy+3:.2f}"
    return [
        f'<line x1="{x1:.2f}" y1="{cy:.2f}" x2="{x2:.2f}" y2="{cy:.2f}" stroke="{color}" stroke-width="0.7"/>',
        f'<polygon points="{pts_l}" fill="{color}"/>',
        f'<polygon points="{pts_r}" fill="{color}"/>',
        f'<text x="{cx:.2f}" y="{cy-font_size:.2f}" text-anchor="middle" font-size="{font_size}" fill="{color}" font-family="monospace">{label}</text>',
    ]

def _svg_dim_vertical(cx, cy, height_px, label, color="#b00020", font_size=9):
    half = height_px / 2.0
    y1 = cy - half
    y2 = cy + half
    arrow = 7
    pts_t = f"{cx:.2f},{y1:.2f} {cx-3:.2f},{y1+arrow:.2f} {cx+3:.2f},{y1+arrow:.2f}"
    pts_b = f"{cx:.2f},{y2:.2f} {cx-3:.2f},{y2-arrow:.2f} {cx+3:.2f},{y2-arrow:.2f}"
    return [
        f'<line x1="{cx:.2f}" y1="{y1:.2f}" x2="{cx:.2f}" y2="{y2:.2f}" stroke="{color}" stroke-width="0.7"/>',
        f'<polygon points="{pts_t}" fill="{color}"/>',
        f'<polygon points="{pts_b}" fill="{color}"/>',
        f'<text x="{cx+5:.2f}" y="{cy:.2f}" font-size="{font_size}" fill="{color}" font-family="monospace">{label}</text>',
    ]


def _project_bbox(bbox, view_cfg, scale):
    d = App.Vector(*view_cfg["direction"]).normalize()
    if abs(d.dot(App.Vector(0,0,1))) > 0.9:
        vx = App.Vector(1,0,0)
    else:
        vx = d.cross(App.Vector(0,0,1)).normalize()
    vy = d.cross(vx).normalize()
    cx3 = (bbox.XMin + bbox.XMax) / 2.0
    cy3 = (bbox.YMin + bbox.YMax) / 2.0
    cz3 = (bbox.ZMin + bbox.ZMax) / 2.0
    corners = []
    for dx in (bbox.XMin - cx3, bbox.XMax - cx3):
        for dy in (bbox.YMin - cy3, bbox.YMax - cy3):
            for dz in (bbox.ZMin - cz3, bbox.ZMax - cz3):
                p = App.Vector(dx, dy, dz)
                corners.append((p.dot(vx) * scale, p.dot(vy) * scale))
    xs = [c[0] for c in corners]
    ys = [c[1] for c in corners]
    return {
        "x_min": min(xs), "x_max": max(xs),
        "y_min": min(ys), "y_max": max(ys),
        "width": max(xs) - min(xs),
        "height": max(ys) - min(ys),
    }

def _build_schedule_box_svg(cfg, x=285.0, y=218.0, col_w=130.0):
    specs = cfg["specs"]
    row_h = 4.8
    header_h = 7.0
    pad = 4.0
    n_rows = len(specs) + 1
    box_h = header_h + n_rows * row_h + pad * 2
    lines = []
    lines.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{col_w:.2f}" height="{box_h:.2f}" fill="white" fill-opacity="0.85" stroke="black" stroke-width="0.8"/>')
    ty = y + pad + 5
    lines.append(f'<text x="{x+pad:.2f}" y="{ty:.2f}" font-size="9" font-weight="bold" font-family="sans-serif">PARAMETRIC DIMENSION SCHEDULE</text>')
    ty += row_h + 1.5
    lines.append(f'<line x1="{x:.2f}" y1="{ty:.2f}" x2="{x+col_w:.2f}" y2="{ty:.2f}" stroke="black" stroke-width="0.5"/>')
    ty += row_h
    for label, val in specs:
        lines.append(f'<text x="{x+pad:.2f}" y="{ty:.2f}" font-size="7.5" font-family="monospace">{escape_xml(label)}:</text>')
        lines.append(f'<text x="{x+pad+70:.2f}" y="{ty:.2f}" font-size="7.5" font-family="monospace">{escape_xml(val)}</text>')
        ty += row_h
    return lines

# ==============================================================================
# Deterministic 2D edge projection fallback (fixes blank Sheets 02-04)
# ==============================================================================
def _project_edges_2d(shape, vcfg, scale, zone, max_scale_factor=0.75):
    """
    Project shape edges onto view plane and return SVG <polyline> strings.
    Auto-scales to fit within max_scale_factor of zone box, centered at zone center.
    """
    import math
    dir_vec = App.Vector(*vcfg["direction"]).normalize()
    if vcfg["name"] == "SideView":
        x_dir = App.Vector(0, 0, 1)
    else:
        dot_z = abs(dir_vec.dot(App.Vector(0, 0, 1)))
        if dot_z > 0.9:
            fallback = App.Vector(1, 0, 0)
        else:
            fallback = dir_vec.normalize()
        x_dir = fallback.cross(App.Vector(0, 0, 1)).normalize()
    y_dir = dir_vec.cross(x_dir).normalize()
    
    uv_points = []
    for edge in shape.Edges:
        try:
            pts = edge.discretize(Deflection=0.25)
        except Exception:
            continue
        for p in pts:
            u = p.dot(x_dir)
            v = p.dot(y_dir)
            uv_points.append((u, v))
    
    if not uv_points:
        return []
    
    us = [p[0] for p in uv_points]
    vs = [p[1] for p in uv_points]
    u_min, u_max = min(us), max(us)
    v_min, v_max = min(vs), max(vs)
    u_w = u_max - u_min
    v_h = v_max - v_min
    if u_w == 0 or v_h == 0:
        return []
    
    zcx = zone["x"] + zone["w"] / 2.0
    zcy = zone["y"] + zone["h"] / 2.0
    max_u = zone["w"] * max_scale_factor
    max_v = zone["h"] * max_scale_factor
    
    fit_u = max_u / u_w
    fit_v = max_v / v_h
    fit = min(fit_u, fit_v, scale)
    
    u_mid = (u_min + u_max) / 2.0
    v_mid = (v_min + v_max) / 2.0
    
    lines = []
    for edge in shape.Edges:
        try:
            pts = edge.discretize(Deflection=0.25)
        except Exception:
            continue
        if len(pts) < 2:
            continue
        poly_pts = []
        for p in pts:
            u = p.dot(x_dir)
            v = p.dot(y_dir)
            u_svg = zcx + (u - u_mid) * fit
            v_svg = zcy + (v - v_mid) * fit * -1
            poly_pts.append(f"{u_svg:.2f},{v_svg:.2f}")
        if len(poly_pts) >= 2:
            lines.append(f'<polyline points=" {" ".join(poly_pts)} " stroke="#111111" stroke-width="0.35" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
    
    return lines


# ==============================================================================
# Compact 2-col spec block inside Zone D (SpecBlock)
# ==============================================================================
def _build_spec_block_svg(cfg, zone):
    """Build compact 2-column parametric dimension schedule."""
    specs = cfg["specs"]
    row_h = 4.8
    header_h = 7.0
    pad = 4.0
    x = zone["x"]
    y = zone["y"]
    w = zone["w"]
    h = zone["h"]
    n_rows = len(specs) + 1
    box_h = header_h + n_rows * row_h + pad * 2
    box_h = min(box_h, h - 2*pad)
    lines = []
    lines.append('<g id="spec-block">')
    lines.append(f'  <rect x="{x+pad:.2f}" y="{y+pad:.2f}" width="{w-2*pad:.2f}" height="{box_h:.2f}" fill="white" fill-opacity="0.9" stroke="#999" stroke-width="0.4"/>')
    ty = y + pad + 5
    lines.append(f'  <text x="{x+pad+2:.2f}" y="{ty:.2f}" font-size="3.5" font-weight="bold" font-family="sans-serif">{escape_xml("PARAMETRIC DIMENSION SCHEDULE")}</text>')
    ty += row_h + 1.0
    lines.append(f'  <line x1="{x+pad:.2f}" y1="{ty:.2f}" x2="{x+w-pad:.2f}" y2="{ty:.2f}" stroke="#999" stroke-width="0.3"/>')
    ty += row_h
    for label, val in specs:
        if ty > y + h - pad - 3:
            break
        lines.append(f'  <text x="{x+pad+1:.2f}" y="{ty:.2f}" font-size="3.1" font-family="monospace">{escape_xml(label)}:</text>')
        lines.append(f'  <text x="{x+pad+75:.2f}" y="{ty:.2f}" font-size="3.1" font-family="monospace">{escape_xml(val)}</text>')
        ty += row_h
    lines.append('</g>')
    return '\n'.join(lines)


# ==============================================================================
# ISO title block grid inside Zone E (TitleBlock)
# ==============================================================================
def _build_title_block_svg(cfg, zone):
    """Build ISO-A3 title block with header + 7-row grid."""
    x = zone["x"]
    y = zone["y"]
    w = zone["w"]
    h = zone["h"]
    pad = 4.0
    col1_w = w * 0.38
    col2_w = w * 0.58
    row_h = 6.2
    lines = []
    lines.append('<g id="title-block">')
    lines.append(f'  <rect x="{x+pad:.2f}" y="{y+pad:.2f}" width="{w-2*pad:.2f}" height="{h-2*pad:.2f}" fill="white" fill-opacity="0.95" stroke="#000" stroke-width="0.5"/>')
    ty = y + pad + 5.5
    lines.append(f'  <text x="{x+pad+2:.2f}" y="{ty:.2f}" font-size="4.2" font-weight="bold" font-family="sans-serif">{escape_xml("CLERE 3 kW Coupled Linear Engine")}</text>')
    ty += 5.5
    lines.append(f'  <text x="{x+pad+2:.2f}" y="{ty:.2f}" font-size="3.3" font-family="sans-serif">{escape_xml(cfg["title"])}</text>')
    ty += 6.0
    lines.append(f'  <line x1="{x+pad:.2f}" y1="{ty:.2f}" x2="{x+w-pad:.2f}" y2="{ty:.2f}" stroke="#000" stroke-width="0.4"/>')
    ty += row_h
    rows = [
        ("Drawing No.", cfg["drawing_no"]),
        ("Drawn By", "Chandan Kumar"),
        ("Org.", "CLERE R&D"),
        ("Scale", cfg["scale_text"]),
        ("Sheet", cfg["sheet_label"]),
        ("Units", "mm (ISO)"),
        ("Date", datetime.date.today().isoformat()),
    ]
    for label, val in rows:
        if ty > y + h - pad - 2:
            break
        lines.append(f'  <text x="{x+pad+1:.2f}" y="{ty:.2f}" font-size="3.1" font-family="sans-serif">{escape_xml(label)}:</text>')
        lines.append(f'  <text x="{x+pad+col1_w:.2f}" y="{ty:.2f}" font-size="3.1" font-family="monospace">{escape_xml(val)}</text>')
        ty += row_h
        lines.append(f'  <line x1="{x+pad:.2f}" y1="{ty:.2f}" x2="{x+w-pad:.2f}" y2="{ty:.2f}" stroke="#ccc" stroke-width="0.2"/>')
    lines.append('</g>')
    return '\n'.join(lines)


# ==============================================================================
# Full A3 SVG assembly: border, frame, clip defs, view groups, zones
# ==============================================================================
def _build_a3_svg(parts, cfg, shape, view_objects):
    style_block = (
        '<style type="text/css"><![CDATA['
        '@page { size: 420mm 297mm; margin: 0; }'
        'svg { width: 420mm; height: 297mm; display: block; }'
        ']]></style>'
    )
    border = f'<rect x="{BORDER_RECT["x"]:.2f}" y="{BORDER_RECT["y"]:.2f}" width="{BORDER_RECT["w"]:.2f}" height="{BORDER_RECT["h"]:.2f}" fill="none" stroke="#000" stroke-width="0.5"/>'
    frame = f'<rect x="{FRAME_RECT["x"]:.2f}" y="{FRAME_RECT["y"]:.2f}" width="{FRAME_RECT["w"]:.2f}" height="{FRAME_RECT["h"]:.2f}" fill="none" stroke="#888" stroke-width="0.3"/>'
    clip_defs = ['<defs>']
    for vname, zone in VIEWPORT_ZONES.items():
        cx, cy, cw, ch = zone["x"], zone["y"], zone["w"], zone["h"]
        clip_defs.append(f'  <clipPath id="viewport_{vname}"><rect x="{cx:.2f}" y="{cy:.2f}" width="{cw:.2f}" height="{ch:.2f}" /></clipPath>')
    clip_defs.append('</defs>')
    view_groups = []
    for vname, inner in parts:
        zone = VIEWPORT_ZONES.get(vname)
        if zone:
            view_groups.append(f'  <g id="{vname}" clip-path="url(#viewport_{vname})">\n{inner}\n  </g>')
        else:
            view_groups.append(f'  <g id="{vname}">\n{inner}\n  </g>')
    spec_zone = VIEWPORT_ZONES["SpecBlock"]
    spec_svg = _build_spec_block_svg(cfg, spec_zone)
    title_zone = VIEWPORT_ZONES["TitleBlock"]
    title_svg = _build_title_block_svg(cfg, title_zone)
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{int(A3_W)}mm" height="{int(A3_H)}mm" viewBox="0 0 {int(A3_W)} {int(A3_H)}">\n'
        f'{style_block}\n'
        f'{border}\n'
        f'{frame}\n'
        + '\n'.join(clip_defs) + '\n'
        + '\n'.join(view_groups) + '\n'
        + spec_svg + '\n'
        + title_svg + '\n'
        '</svg>\n'
    )
    return svg


def _embed_svg_measurements(svg_text, shape, cfg, view_objects):
    """
    Inject dimension callouts only (title block & spec block are drawn by _build_a3_svg).
    Dimensions are placed 10mm outside the projected view bbox (outside geometry).
    IsoView: no dimension arrows (title + scale only).
    """
    bbox = shape.BoundBox
    scale = cfg["scale"]
    extras = []
    for vcfg in cfg["views"]:
        if vcfg["name"] not in ("SideView", "EndView"):
            continue
        proj = _project_bbox(bbox, vcfg, scale)
        cx = vcfg["x"]
        cy_svg = 297.0 - vcfg["y"]
        w_mm = proj["width"] / scale if proj["width"] > 0 else 0.0
        h_mm = proj["height"] / scale if proj["height"] > 0 else 0.0
        dim_y = cy_svg + proj["height"] / 2.0 + 10.0
        extras.extend(_svg_dim_horizontal(cx, dim_y, proj["width"], escape_xml(f"{w_mm:.1f} mm")))
        dim_x = cx + proj["width"] / 2.0 + 10.0
        extras.extend(_svg_dim_vertical(dim_x, cy_svg, proj["height"], escape_xml(f"{h_mm:.1f} mm")))
        extras.append(f'<text x="{cx:.2f}" y="{dim_y + 12:.2f}" text-anchor="middle" font-size="8" font-family="monospace">Scale {escape_xml(cfg["scale_text"])}</text>')
    # No schedule box here — spec block is drawn in Zone D by _build_a3_svg
    # Normalize and validate SVG before injection
    svg_text = normalize_svg_fragment(svg_text)
    valid, err = validate_svg(svg_text)
    if not valid:
        print(f"  [WARN] SVG validation failed for {cfg['doc_name']}: {err}")
    # Inject before closing </svg>
    injection = "\n".join(extras) + "\n"
    if "</svg>" in svg_text:
        svg_text = svg_text.replace("</svg>", injection + "</svg>")
    else:
        svg_text += injection
    return svg_text


def build_all_sheets():
    """Create all 4 TechDraw sheets and export SVG/DXF/PDF."""
    base_dir = Path(__file__).resolve().parent
    exports_dir = base_dir / "exports"
    drawings_dir = exports_dir / "drawings"
    drawings_dir.mkdir(parents=True, exist_ok=True)

    template_path = (
        r"C:\\Program Files\\FreeCAD 1.1\\data\\Mod\\TechDraw\\Templates"
        r"\FreeCAD-Drawing-Templates-master\\ISO\\A\\ISO_A3_Landscape.svg"
    )
    today_str = datetime.date.today().isoformat()
    generated = []

    for cfg in SHEETS:
        sid = cfg["id"]
        doc_name = cfg["doc_name"]
        step_path = exports_dir / cfg["step_file"]

        if not step_path.exists():
            raise FileNotFoundError(f"Missing STEP input for {sid}: {step_path}")

        print(f"=== Building Sheet {sid}: {cfg['title']} ===")

        doc = App.newDocument(doc_name)
        shape = Part.Shape()
        if getattr(shape, "Solids", None):
            shape = Part.makeCompound(shape.Solids)
        shape.read(str(step_path))

        part_obj = doc.addObject("Part::Feature", "SourceShape")
        part_obj.Shape = shape
        doc.recompute()
        if part_obj.Shape.isNull() or not part_obj.Shape.isValid():
            raise RuntimeError(f"{doc_name}: SourceShape is null or invalid")
        bb = part_obj.Shape.BoundBox
        print(f"  [OK] {doc_name} SourceShape bound: X[{bb.XMin:.1f},{bb.XMax:.1f}] Y[{bb.YMin:.1f},{bb.YMax:.1f}] Z[{bb.ZMin:.1f},{bb.ZMax:.1f}]")

        page = doc.addObject("TechDraw::DrawPage", "Page")
        template = doc.addObject("TechDraw::DrawSVGTemplate", "Template")
        template.Template = template_path
        page.Template = template
        doc.recompute()

        _populate_template_texts(template, cfg, today_str)

        view_objects = []
        for vcfg in cfg["views"]:
            name = vcfg["name"]
            dir_vec = App.Vector(*vcfg["direction"])
            # Orthogonal X-direction: cross product with Z; fallback if nearly parallel to Z
            dot_z = abs(dir_vec.dot(App.Vector(0, 0, 1)))
            if dot_z > 0.9:
                fallback = App.Vector(1, 0, 0)
            else:
                fallback = dir_vec.normalize()
            x_dir = fallback.cross(App.Vector(0, 0, 1))
            x_dir = x_dir.normalize()
            view = doc.addObject("TechDraw::DrawViewPart", name)
            view.Source = [part_obj]
            view.Direction = dir_vec
            try:
                view.XDirection = x_dir
            except Exception:
                pass
            # Force SideView XDirection to (0,0,1) so Z-axis runs horizontally across A3 width
            if vcfg["name"] == "SideView":
                try:
                    view.XDirection = App.Vector(0, 0, 1)
                except Exception:
                    pass
            view.Scale = cfg["scale"]
            view.X = vcfg["x"]
            view.Y = vcfg["y"]
            # Hidden-line policy: clean visible contours on Side/Iso, keep hard hidden on EndView only
            if hasattr(view, "HardHidden"):
                view.HardHidden = (name == "EndView")
            if hasattr(view, "SmoothVisible"):
                try:
                    view.SmoothVisible = False
                except Exception:
                    pass
            if hasattr(view, "SeamVisible"):
                try:
                    view.SeamVisible = False
                except Exception:
                    pass
            if hasattr(view, "ShowHiddenLines"):
                try:
                    view.ShowHiddenLines = (name == "EndView")
                except Exception:
                    pass
            page.addView(view)
            view_objects.append(view)
            doc.recompute()
            # Auto-fit view scale to clip-zone dimensions (prevent overlap/clipping)
            proj = _project_bbox(shape.BoundBox, vcfg, cfg["scale"])
            zone = VIEWPORT_ZONES.get(vcfg["name"])
            if zone and proj["width"] > 0 and proj["height"] > 0:
                fit_x = zone["w"] / max(proj["width"], 1e-3)
                fit_y = zone["h"] / max(proj["height"], 1e-3)
                fit_scale = min(fit_x, fit_y)
                if fit_scale < 1.0:
                    cfg["scale"] = cfg["scale"] * fit_scale
                    view.Scale = cfg["scale"]
                    doc.recompute()
            # For Sheet-01 SideView: clip-path limits visible area; internal edges handled by HLR resolution

            # Log per-view geometry edge count
            try:
                inner = TechDraw.viewPartAsSvg(view)
            except Exception:
                inner = ""
            inner_clean = re.sub(r"^\s*<svg[^>]*>\s*", "", inner, flags=re.S)
            inner_clean = re.sub(r"\s*</svg>\s*$", "", inner_clean, flags=re.S)
            n_paths = len(re.findall(r"<path", inner_clean))
            print(f"  [OK] {doc_name} | {name}: SrcLen={len(view.Source) if view.Source else 0}, direction={tuple(vcfg['direction'])}, paths={n_paths}")

            # Best-effort native TechDraw dimensions (non-fatal headless)
            try:
                dim_types = ["DistanceX", "DistanceY", "Diameter", "Radius"]
                for dt in dim_types:
                    dim = doc.addObject("TechDraw::DrawViewDimension", f"{name}_{dt}")
                    dim.Type = dt
                    dim.References2D = [(view, ["Edge1"])]
                    dim.X = vcfg["x"] + 12.0
                    dim.Y = vcfg["y"] - 15.0
                    page.addView(dim)
                doc.recompute()
            except Exception as _de:
                print(f"  [WARN] {doc_name} | {name}: native dimensions skipped ({_de})")

        spec_lines = [f"{cfg['drawing_no']} | {cfg['title']} | Scale {cfg['scale_text']}"]
        spec_lines.extend(f"- {label}: {val}" for label, val in cfg["specs"])
        anno = doc.addObject("TechDraw::DrawRichAnno", "SpecBlock")
        text_content = "<br/>".join(spec_lines)
        if hasattr(anno, "AnnoText"):
            anno.AnnoText = text_content
        elif hasattr(anno, "Text"):
            anno.Text = text_content
        else:
            anno.Label = text_content
        anno.X = 25.0
        anno.Y = 75.0
        page.addView(anno)

        page.recompute()
        doc.recompute()
        _export_sheet_outputs(page, view_objects, drawings_dir, doc_name, shape, cfg)
        generated.append(doc_name)
        print(f"  [OK] {doc_name} exported")

    return generated


# -----------------------------------------------------------------------------
# Export helper – FreeCAD 1.1 TechDraw API (headless-safe)
# -----------------------------------------------------------------------------
def _export_sheet_outputs(page, view_objects, out_dir, doc_name, shape, cfg):
    """Export a TechDraw sheet to SVG/DXF/PDF using FreeCAD 1.1 APIs."""
    import re
    import os
    import subprocess
    import shutil
    import TechDraw

    svg_path = out_dir / f"{doc_name}.svg"
    dxf_path = out_dir / f"{doc_name}.dxf"
    pdf_path = out_dir / f"{doc_name}.pdf"

    def _is_genuine_pdf(p):
        try:
            with open(p, "rb") as fh:
                return fh.read(5) == b"%PDF-"
        except Exception:
            return False

    # --- SVG: combine each view's SVG content into one document ---
    parts = []
    for v in view_objects:
        try:
            inner = TechDraw.viewPartAsSvg(v) or ""
        except Exception:
            inner = ""
        inner = normalize_svg_fragment(inner)
        vcfg = next((c for c in cfg["views"] if c["name"] == v.Name), None)
        # If TechDraw returned 0 paths (Sheets 02-04 headless), use deterministic edge projector
        n_paths = len(re.findall(r"<path", inner))
        if n_paths == 0 and vcfg is not None:
            zone = VIEWPORT_ZONES.get(v.Name)
            if zone:
                try:
                    inner = "\n".join(_project_edges_2d(shape, vcfg, cfg["scale"], zone))
                except Exception as _ex:
                    print(f"  [WARN] edge projector failed for {v.Name}: {_ex}")
                    inner = ""
        parts.append((v.Name, inner))
    
    # Build full A3 SVG with border, frame, clips, specs, title block
    combined = _build_a3_svg(parts, cfg, shape, view_objects)
    # Inject explicit measurement layer (dimension lines — now zone-aware)
    combined = _embed_svg_measurements(combined, shape, cfg, view_objects)
    svg_path.write_text(combined, encoding="utf-8")

    # --- DXF ---
    TechDraw.writeDXFPage(page, str(dxf_path))

    # --- PDF via Qt QPrinter + QSvgRenderer ---
    pdf_done = False
    try:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        qt_widgets = __import__("PySide6.QtWidgets", fromlist=["QApplication"])
        qt_gui = __import__("PySide6.QtGui", fromlist=["QPrinter", "QPainter"])
        qt_svg = __import__("PySide6.QtSvg", fromlist=["QSvgRenderer"])
        app = qt_widgets.QApplication.instance() or qt_widgets.QApplication([])
        printer = qt_gui.QPrinter(qt_gui.QPrinter.HighResolution)
        printer.setOutputFormat(qt_gui.QPrinter.PdfFormat)
        printer.setOutputFileName(str(pdf_path))
        printer.setPageSize(qt_gui.QPrinter.A3)
        painter = qt_gui.QPainter(printer)
        renderer = qt_svg.QSvgRenderer(str(svg_path))
        renderer.render(painter)
        painter.end()
        pdf_done = _is_genuine_pdf(pdf_path)
    except Exception as e:
        print(f"  [WARN] PDF export skipped for {doc_name} ({e})")

    # --- PDF via Edge headless fallback ---
    if not pdf_done:
        for edge in [
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"
        ]:
            if not os.path.exists(edge):
                continue
            for user_dir in [None, r"C:\Temp\msedgeUser"]:
                cmd = [
                    edge, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={pdf_path}",
                ]
                svg_uri = svg_path.resolve().as_uri() if hasattr(svg_path, "resolve") else f"file:///{svg_path}"
                cmd.append(svg_uri)
                if user_dir:
                    cmd.extend(["--user-data-dir", user_dir])
                try:
                    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
                    print(f"  [DEBUG] msedge stdout: {proc.stdout[-200:] if proc.stdout else ''}")
                    print(f"  [DEBUG] msedge stderr: {proc.stderr[-200:] if proc.stderr else ''}")
                    if _is_genuine_pdf(pdf_path):
                        pdf_done = True
                        break
                except Exception as e:
                    print(f"  [WARN] msedge failed: {e}")
                if user_dir and os.path.isdir(user_dir):
                    shutil.rmtree(user_dir, ignore_errors=True)
            if pdf_done:
                break

    if pdf_done:
        print(f"  [OK] {doc_name} PDF exported")
    else:
        print(f"  [WARN]  PDF export skipped for {doc_name} (no headless PDF backend)")


# ==============================================================================
# Top-level execution (FreeCADCmd runs top-level, no __name__ guard needed)
# ==============================================================================
if True:
    try:
        generated = build_all_sheets()
        print(f"\n=== TechDraw generation complete: {len(generated)} sheets ===")
        out_dir = Path(__file__).resolve().parent / "exports" / "drawings"
        for name in generated:
            for ext in (".svg", ".dxf", ".pdf"):
                p = out_dir / f"{name}{ext}"
                if p.exists():
                    print(f"  {p.name}: {p.stat().st_size} bytes")
                else:
                    print(f"  {p.name}: MISSING")
    except Exception as e:
        import traceback
        print(f"TechDraw build FAILED: {e}")
        traceback.print_exc()
        sys.exit(1)