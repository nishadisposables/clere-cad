import os
import sys
import datetime
import math
import subprocess
import re
import shutil
from pathlib import Path

import FreeCAD as App
import Part
import TechDraw
import xml.sax.saxutils as saxutils
import xml.etree.ElementTree as ET

sys.path.insert(0, r"C:\CLERE Cad")
from params import PARAMS

# ── Derived dimension constants (bound to params.py, mm) ──────────────────────
# Single source of truth is PARAMS; these are convenience values used for
# TechDraw dimension callout labels so that no pixel-span math is ever used.
_TOTAL_LEN = 2.0 * (abs(PARAMS["cylinder_A_inner_z"]) + PARAMS["liner_length"] + PARAMS["end_plate_thickness"])   # 625.0
_CYL_LEN   = PARAMS["liner_length"]                                                                                 # 160.0
_FIN_TIP_DIA = PARAMS["fin_tip_diameter"]                                                                           # 116.0
_BORE_DIA    = PARAMS["bore_diameter"]                                                                              # 56.0
_PISTON_DIA  = PARAMS["bore_diameter"] - 2.0 * PARAMS["piston_clearance_diametral"]                                       # 55.70
_PCD_DIA     = 2.0 * PARAMS["tie_rod_pcd_radius"]                                                                   # 144.0
_CASING_OD   = 2.0 * (PARAMS["fin_tip_diameter"] / 2.0 + PARAMS["casing_inner_gap"] + PARAMS["casing_wall_thickness"]) # 142.0
_ENDPLATE_OD = 2.0 * (PARAMS["tie_rod_pcd_radius"] + PARAMS["end_plate_ear_radius"])                                # 166.0
_OUTER_DIA   = max(_CASING_OD, _ENDPLATE_OD)                                                                        # ~166–170
_TRANSLATOR_TOTAL_LEN = 493.0  # side-view assembly length of Piston/Shaft/Translator sheet

def escape_xml(s):
    t = str(s)
    # LaTeX / plain-text cleanup (schedule strings came from $...$ comments)
    t = t.replace('\\emptyset', '\u00d8').replace('\\phi', '\u00d8')
    t = t.replace('\\pm', '\u00b1')
    t = t.replace('\\times', 'x')
    t = t.replace('\\theta', '')
    t = t.replace('$', '').replace('~', '')
    # Zero-prefixed diameter artefacts (e.g. 0144.0 from &#slash;&#955; mangling)
    import re as _re2
    t = _re2.sub(r'(?<![0-9.])0(\d{2,3}\.\d+)', r'\1', t)
    t = _re2.sub(r'(?<![0-9.])0(\d{1,2}\.\d+)', r'\1', t)
    return saxutils.escape(t, {'"': '&quot;', "'": '&#39;'})

def validate_svg(svg_text):
    try:
        ET.fromstring(svg_text)
        return True, None
    except ET.ParseError as e:
        return False, str(e)

CANVAS_W = 1600
CANVAS_H = 1131
A3_W_MM = 420.0
A3_H_MM = 297.0
BORDER_RECT = (24, 24, 1552, 1083)
FRAME_RECT  = (40, 40, 1520, 1051)
ZONE_SIDEVIEW   = (48, 48, 990, 745)
ZONE_ENDVIEW    = (1005, 48, 1550, 390)
ZONE_ISOVIEW    = (1005, 402, 1550, 745)
ZONE_SPEC       = (48, 762, 990, 1082)
ZONE_TITLE      = (1005, 762, 1550, 1082)
FIT_SIDEVIEW   = (100, 120, 860, 640)
FIT_ENDVIEW    = (1100, 120, 1470, 310)
FIT_ISOVIEW    = (1100, 460, 1470, 640)
VIEW_ZONE_MAP   = {"SideView": ZONE_SIDEVIEW, "EndView": ZONE_ENDVIEW, "IsoView": ZONE_ISOVIEW}
VIEW_FIT_MAP    = {"SideView": FIT_SIDEVIEW, "EndView": FIT_ENDVIEW, "IsoView": FIT_ISOVIEW}
POLY_STROKE_W   = 1.4
BORDER_STROKE_W = 2.0
DIM_STROKE_W    = 1.5
ROW_H           = 34
HEADER_H        = 38
FONT_SIZE_BODY  = 14
FONT_SIZE_HDR   = 18

# --- projectEx visible edges (V hard visible + V1 smooth visible, NO hidden) ---
def _project_ex_visible_edges(shape, direction_vec):
    try:
        if not isinstance(direction_vec, App.Vector):
            direction_vec = App.Vector(*direction_vec)
        hlr = TechDraw.projectEx(shape, direction_vec)
        visible = []
        for comp in (hlr[0], hlr[1]):
            if comp is not None and not comp.isNull():
                visible.append(comp)
        return visible
    except Exception as e:
        print(f"  [WARN] projectEx failed ({e}); returning empty")
        return []

# --- View basis vectors for projection ---
def _view_basis(vcfg):
    d = App.Vector(*vcfg["direction"]).normalize()
    name = vcfg["name"]
    if name == "SideView":
        x_dir = App.Vector(0, 0, 1)
        y_dir = d.cross(x_dir).normalize()
    else:
        dot_z = abs(d.dot(App.Vector(0, 0, 1)))
        if dot_z > 0.9:
            x_dir = App.Vector(1, 0, 0)
        else:
            x_dir = d.cross(App.Vector(0, 0, 1)).normalize()
        y_dir = d.cross(x_dir).normalize()
    return x_dir, y_dir

# --- Unified edge projection: ONE shared bbox, ONE uniform scale ---
def _build_view_polylines_unified(shape, vcfg):
    # TechDraw.projectEx() already returns 2D points (Z=0) in plate coords,
    # so use (x, y) directly; do NOT re-dot with 3D basis (would collapse).
    # For SideView, plate X = -Z, so negate to keep +Z to the right.
    flip_u = (vcfg["name"] == "SideView")
    proj_edges = _project_ex_visible_edges(shape, vcfg["direction"])
    all_u, all_v = [], []
    edge_ptss = []
    for comp in proj_edges:
        for e in comp.Edges:
            try:
                pts = e.discretize(Deflection=0.25)
            except Exception:
                continue
            uv = [((-p.x) if flip_u else p.x, p.y) for p in pts]
            if len(uv) < 2:
                continue
            edge_ptss.append(uv)
            for u, v in uv:
                all_u.append(u); all_v.append(v)
    if not all_u:
        bb = shape.BoundBox
        corners = [App.Vector(bb.XMin, bb.YMin, bb.ZMin),
                   App.Vector(bb.XMax, bb.YMin, bb.ZMin),
                   App.Vector(bb.XMin, bb.YMax, bb.ZMin),
                   App.Vector(bb.XMax, bb.YMax, bb.ZMin)]
        for c in corners:
            all_u.append(c.x); all_v.append(c.y)
        edge_ptss = []
    if all_u:
        u_min, u_max = min(all_u), max(all_u)
        v_min, v_max = min(all_v), max(all_v)
        u_w, v_h = u_max - u_min, v_max - v_min
    else:
        return "", 0, 0, 0, 0
    fit_rect = VIEW_FIT_MAP[vcfg["name"]]
    target_w = fit_rect[2] - fit_rect[0]
    target_h = fit_rect[3] - fit_rect[1]
    scale = min(target_w / u_w if u_w > 0 else 1e3,
                target_h / v_h if v_h > 0 else 1e3)
    start_x = fit_rect[0] + (target_w - scale * u_w) / 2.0
    start_y = fit_rect[1] + (target_h - scale * v_h) / 2.0
    polylines = []
    for uv in edge_ptss:
        pts_svg = []
        for u, v in uv:
            x = start_x + (u - u_min) * scale
            y = start_y + (v - v_min) * scale
            pts_svg.append(f"{x:.2f},{y:.2f}")
        if len(pts_svg) >= 2:
            # Skip tiny disconnected micro-polylines (projected arcs)
            if vcfg["name"] == "IsoView":
                xs = []
                ys = []
                for pt in pts_svg:
                    px, py = pt.split(',', 1)
                    xs.append(float(px))
                    ys.append(float(py))
                diag = ((max(xs) - min(xs))**2 + (max(ys) - min(ys))**2) ** 0.5
                if diag < 6.0:
                    continue
            poly_str = (f'<polyline points=" {" ".join(pts_svg)} " '
                        f'stroke="#111111" stroke-width="{POLY_STROKE_W}" '
                        f'fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
            polylines.append(poly_str)
    sx0 = start_x; sy0 = start_y; sx1 = start_x + scale * u_w; sy1 = start_y + scale * v_h
    inner = "\n".join(polylines)
    # Return polylines only - caller wraps in clip-path group
    return inner, sx0, sy0, sx1, sy1
# ==============================================================================
# Dimension callouts (horizontal/vertical) for SideView & EndView only
# ==============================================================================
def _add_dimension_lines(svg, view_bboxes, cfg, dim_labels=None):
    """Inject dimension polylines + labels into already-assembled SVG.

    Parameters
    ----------
    svg : str
        Already assembled A3 SVG (before adding dimensions).
    view_bboxes : dict
        Mapping of view name -> (sx0, sy0, sx1, sy1) tuples (tight projected bounds).
    cfg : dict
        Sheet configuration; must contain key "scale".
    dim_labels : dict or None
        Optional per-view callout labels, e.g. {"SideView": {"horizontal": "...", "vertical": "..."}}.
        If provided, uses those strings instead of pixel-span derived values.
    """
    extras = []
    # Track which (view, orient) combos already have a dimension text to avoid duplicates
    added = set()
    for vname, (sx0, sy0, sx1, sy1) in view_bboxes.items():
        if vname not in ("SideView", "EndView"):
            continue
        w_mm = (sx1 - sx0) / cfg["scale"]
        h_mm = (sy1 - sy0) / cfg["scale"]
        labels = dim_labels.get(vname) if dim_labels else None
        if labels is not None:
            h_label = str(labels["horizontal"]) if "horizontal" in labels else None
            v_label = str(labels["vertical"]) if "vertical" in labels else None
        else:
            h_label = f"{w_mm:.1f} mm"
            v_label = f"{h_mm:.1f} mm"
        # Horizontal dimension: below view – only add if not already added for this view
        key_h = (vname, "H")
        if key_h not in added and h_label is not None:
            dim_y = sy1 + 24.0
            cx = (sx0 + sx1) / 2.0
            extras.append(f'<line x1="{sx0:.2f}" y1="{dim_y:.2f}" x2="{sx1:.2f}" y2="{dim_y:.2f}" stroke="#111" stroke-width="{DIM_STROKE_W}" marker-start="url(#dimArrow)" marker-end="url(#dimArrow)"/>')
            extras.append(f'<text x="{cx:.2f}" y="{dim_y - 6:.2f}" text-anchor="middle" font-size="12" font-family="Arial">{escape_xml(h_label)}</text>')
            added.add(key_h)
        # Vertical dimension: left of view – only add if not already added for this view
        key_v = (vname, "V")
        if key_v not in added and v_label is not None:
            dim_x = sx0 - 24.0
            # Snap vertical arrow to projected geometry y-bounds (end-plate edges)
            vy0 = sy0; vy1 = sy1  # defaults refined below from actual polyline y-extents
            try:
                import re as _re
                _g_start = svg.find(f'<g id="{vname}"')
                _g_end = svg.find('</g>', _g_start) if _g_start >= 0 else -1
                if _g_start >= 0 and _g_end > _g_start:
                    _seg = svg[_g_start:_g_end]
                    _polys = []
                    for _p in _re.findall(r'<polyline[^>]*points="([^"]+)"', _seg):
                        _pp = [(float(_x), float(_y)) for _pt in _p.split() if ',' in _pt for _x, _y in [_pt.split(',', 1)]]
                        if _pp:
                            _polys.append(_pp)
                    _pts_all = [pt for _pp in _polys for pt in _pp]
                    _ys_all = [p[1] for p in _pts_all]
                    if vname == "SideView":
                        if cfg.get("id") == "Sheet-01":
                            # Sheet-01 end-plate filter: left x-window polylines only (end-plate flanges),
                            # exclude full-height stray mark lines
                            _keep = []
                            for _pp in _polys:
                                _xs = [p[0] for p in _pp]
                                _ysp = [p[1] for p in _pp]
                                _span = max(_ysp) - min(_ysp)
                                if min(_xs) <= sx0 + 25.0 and _span < 0.85 * (sy1 - sy0):
                                    _keep.extend(_pp)
                            if _keep:
                                _ys = [p[1] for p in _keep]
                            elif _ys_all:
                                _ys = _ys_all
                            else:
                                _ys = []
                        else:
                            # Part sheets: vertical dim spans full part diameter (all polylines)
                            _ys = _ys_all if _ys_all else []
                    else:
                        _ys = _ys_all if _ys_all else []
                    if _ys:
                        vy0 = min(_ys); vy1 = max(_ys)
            except Exception:
                pass
            cy = (vy0 + vy1) / 2.0
            # Witness lines from end-plate edge (sx0) out to dimension line
            extras.append(f'<line x1="{dim_x:.2f}" y1="{vy0:.2f}" x2="{sx0:.2f}" y2="{vy0:.2f}" stroke="#888" stroke-width="0.5" stroke-dasharray="3,2"/>')
            extras.append(f'<line x1="{dim_x:.2f}" y1="{vy1:.2f}" x2="{sx0:.2f}" y2="{vy1:.2f}" stroke="#888" stroke-width="0.5" stroke-dasharray="3,2"/>')
            extras.append(f'<line x1="{dim_x:.2f}" y1="{vy0:.2f}" x2="{dim_x:.2f}" y2="{vy1:.2f}" stroke="#111" stroke-width="{DIM_STROKE_W}" marker-start="url(#dimArrow)" marker-end="url(#dimArrow)"/>')
            # EndView label clipping guard: offset further left (only on non-EndView sheets to avoid duplicate echo labels under schedule)
            _off = 6.0
            _fs = 12
            if vname != "EndView":
                extras.append(f'<text x="{dim_x - _off:.2f}" y="{cy:.2f}" text-anchor="end" dominant-baseline="middle" font-size="{_fs}" font-family="Arial" transform="rotate(-90 {dim_x - _off:.2f} {cy:.2f})">{escape_xml(v_label)}</text>')
            added.add(key_v)
        # Scale label: sit cleanly below the horizontal dim line, offset upward a little
        if key_h in added:
            cx = (sx0 + sx1) / 2.0
            # Place scale label above the horizontal dim line to avoid clipping
            dim_y = sy1 + 24.0
            extras.append(f'<text x="{cx:.2f}" y="{dim_y + 14:.2f}" text-anchor="middle" font-size="10" font-family="Arial">Scale {escape_xml(cfg["scale_text"])}</text>')
    # Add dimension markers to defs if not present
    if extras and "<marker id=\"dimArrow\"" not in svg:
        marker_def = (
            '  <marker id="dimArrow" markerWidth="6" markerHeight="4" '
            'refX="5" refY="2" orient="auto">'
            '<path d="M0,0 L5,2 L0,4 Z" fill="#111"/></marker>\n'
        )
        svg = svg.replace("<defs>", "<defs>\n" + marker_def)
    # Inject before </svg>
    if "</svg>" in svg:
        dim_block = '<g id="dimensions">\n' + '\n'.join(extras) + '\n</g>\n'
        svg = svg.replace('</svg>', dim_block + '</svg>')
    return svg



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
            ("Overall Length (End Plates)", f"{_TOTAL_LEN:.1f} mm"),
            ("Cylinder Inner / Outer Z", f"±{abs(PARAMS['cylinder_A_inner_z']):.1f} / ±{abs(PARAMS['cylinder_A_inner_z']) + PARAMS['liner_length']:.1f} mm"),
            ("Stroke / Half-Stroke", f"{PARAMS['stroke_length']:.1f} mm (±{0.5 * PARAMS['stroke_length']:.1f} mm)"),
            ("Stator Length / Air Gap", f"{PARAMS['stator_total_length']:.1f} mm / {PARAMS['stator_air_gap']:.2f} mm"),
            ("Tie-Rod PCD (Ø / R)", f"Ø{_PCD_DIA:.1f} mm (R{PARAMS['tie_rod_pcd_radius']:.1f} mm)"),
            ("Spark Plug Station Z", f"±{abs(PARAMS['cylinder_A_inner_z']) + PARAMS['liner_length'] - PARAMS['spark_plug_z_offset_from_outer']:.1f} mm"),
        ],
        "dim_labels": {
            "SideView": {
                "horizontal": f"{_TOTAL_LEN:.1f} mm",
                "vertical": f"DIA {max(_CASING_OD, _ENDPLATE_OD):.1f} mm",
            },
            "EndView": {
                "vertical": f"PCD DIA {_PCD_DIA:.1f} mm",
            },
        },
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
        "dim_labels": {
            "SideView": {
                "horizontal": f"{_CYL_LEN:.1f} mm",
                "vertical": f"DIA {_FIN_TIP_DIA:.1f} mm",
            },
            "EndView": {
                "vertical": f"BORE DIA {_BORE_DIA:.1f} / FIN DIA {_FIN_TIP_DIA:.1f} mm",
            },
        },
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
             f"Ø{PARAMS['shaft_diameter']:.1f} x {PARAMS['shaft_length']:.1f} mm"),
            ("Translator Core W × L",
             f"{PARAMS['translator_core_width']:.1f} x {PARAMS['translator_length']:.1f} mm"),
            ("Ceramic Barrier Ø × L",
             f"Ø{PARAMS['ceramic_barrier_od']:.1f} x {PARAMS['ceramic_barrier_length']:.1f} mm"),
            ("Magnet Stack",
             f"{PARAMS['magnet_layers']} layers × {PARAMS['magnet_layer_thickness']:.1f} mm ({PARAMS['magnet_pole_segments']} poles)"),
        ],
        "dim_labels": {
            "SideView": {
                "horizontal": f"{_TRANSLATOR_TOTAL_LEN:.1f} mm",
                "vertical": f"DIA {_PISTON_DIA:.1f} mm",
            },
            "EndView": {
                "vertical": f"PISTON DIA {_PISTON_DIA:.1f} mm",
            },
        },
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
             f"{PARAMS['coil_radial_thickness']:.1f} x {PARAMS['coil_width']:.1f} / {PARAMS['back_iron_thickness']:.1f} mm"),
            ("Casing Wall / End Plate",
             f"{PARAMS['casing_wall_thickness']:.1f} / {PARAMS['end_plate_thickness']:.1f} mm"),
            ("Tie Rods / PCD Radius",
             f"4× Ø{2.0 * PARAMS['tie_rod_radius']:.1f} mm @ R{PARAMS['tie_rod_pcd_radius']:.1f} mm"),
            ("Exhaust BDC Clearance",
             f"{PARAMS['exhaust_port_bdc_clearance']:.1f} mm (BDC mode: {PARAMS['exhaust_port_bdc_mode']})"),
        ],
        "dim_labels": {
            "SideView": {
                "horizontal": f"{_TOTAL_LEN:.1f} mm",
                "vertical": f"DIA {_CASING_OD:.1f} mm",
            },
            "EndView": {
                "vertical": f"DIA {_CASING_OD:.1f} / PCD {_PCD_DIA:.1f} mm",
            },
        },
    },
]

# ==============================================================================
# Compact 2-col spec block inside Zone D (SpecBlock)
# ==============================================================================
def _sanitize_sched_text(t):
    t = str(t)
    t = t.replace('\\emptyset', '\u00d8').replace('\\phi', '\u00d8')
    t = t.replace('\\pm', '\u00b1')
    t = t.replace('\\times', 'x')
    t = t.replace('\\theta', '')
    t = t.replace('$', '').replace('~', '')
    import re as _re3
    # strip leading zero artefacts: 0144.0->144.0, 055.70->55.70, 056.0->56.0, 0116.0->116.0, 014.50->14.50
    t = _re3.sub(r'(?<![0-9.])0(\d{2,3}\.\d+)', r'\1', t)
    t = _re3.sub(r'(?<![0-9.])0(\d{1,2}\.\d+)', r'\1', t)
    # normalise trailing zero: 55.70 -> 55.7 (keep .0 as-is)
    def _fix_num(m):
        num = m.group(0)
        if '.' in num:
            ip, dp = num.split('.')
            ip = ip.lstrip('0') or '0'
            dp2 = dp.rstrip('0')
            if not dp2:
                dp2 = '0'
            return f"{ip}.{dp2}"
        return num.lstrip('0') or '0'
    t = _re3.sub(r'\d+\.\d+', _fix_num, t)
    return t


def _build_spec_block_svg(cfg, zone):
    """1600x1131: zone is (x0,y0,x1,y1) tuple; value col at +350, header +24."""
    w = zone[2] - zone[0]
    h = zone[3] - zone[1]
    pad = 4.0
    x = zone[0] + pad
    y = zone[1] + pad
    n_rows = len(cfg["specs"]) + 1
    box_h = HEADER_H + n_rows * ROW_H + pad * 2
    box_h = min(box_h, h - 2 * pad)
    lines = ['<g id="spec-block" clip-path="url(#viewport_specblock)">']
    lines.append(f'  <rect x="{x+pad:.1f}" y="{y+pad:.1f}" width="{w-2*pad:.1f}" height="{box_h:.1f}" fill="white" fill-opacity="0.9" stroke="#999" stroke-width="0.5"/>')
    ty = y + pad + 24
    lines.append(f'  <text x="{x+pad+2:.1f}" y="{ty:.1f}" font-size="{FONT_SIZE_HDR}" font-weight="bold" font-family="Arial">{escape_xml(_sanitize_sched_text("PARAMETRIC DIMENSION SCHEDULE"))}</text>')
    ty += ROW_H + 2.0
    lines.append(f'  <line x1="{x+pad:.1f}" y1="{ty:.1f}" x2="{x+w-pad:.1f}" y2="{ty:.1f}" stroke="#999" stroke-width="0.5"/>')
    ty += ROW_H
    for label, val in cfg["specs"]:
        if ty > y + h - pad - 3:
            break
        lines.append(f'  <text x="{x+pad+1:.1f}" y="{ty:.1f}" font-size="{FONT_SIZE_BODY}" font-family="Arial">{escape_xml(_sanitize_sched_text(label))}:</text>')
        lines.append(f'  <text x="{x+pad+350:.1f}" y="{ty:.1f}" font-size="{FONT_SIZE_BODY}" font-family="Arial">{escape_xml(_sanitize_sched_text(val))}</text>')
        ty += ROW_H
    lines.append('</g>')
    return "\n".join(lines)


# ==============================================================================
# ISO title block grid inside Zone E (TitleBlock)
# ==============================================================================
def _build_title_block_svg(cfg, zone):
    """1600x1131: zone is (x0,y0,x1,y1) tuple."""
    w = zone[2] - zone[0]
    h = zone[3] - zone[1]
    pad = 4.0
    x = zone[0] + pad
    y = zone[1] + pad
    col1_w = w * 0.38
    row_h = 30.0
    lines = ['<g id="title-block" clip-path="url(#viewport_titleblock)">']
    lines.append(f'  <rect x="{x+pad:.1f}" y="{y+pad:.1f}" width="{w-2*pad:.1f}" height="{h-2*pad:.1f}" fill="white" fill-opacity="0.95" stroke="#000" stroke-width="0.5"/>')
    ty = y + pad + 30   # extra space to avoid title truncation
    lines.append(f'  <text x="{x+pad+2:.1f}" y="{ty:.1f}" font-size="{FONT_SIZE_HDR-2}" font-weight="bold" font-family="Arial">{escape_xml("CLERE 3 kW Coupled Linear Engine")}</text>')
    ty += 26.0
    lines.append(f'  <text x="{x+pad+2:.1f}" y="{ty:.1f}" font-size="{FONT_SIZE_BODY}" font-family="Arial">{escape_xml(cfg["title"])}</text>')
    ty += 8.0
    lines.append(f'  <line x1="{x+pad:.1f}" y1="{ty:.1f}" x2="{x+w-pad:.1f}" y2="{ty:.1f}" stroke="#000" stroke-width="0.4"/>')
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
        lines.append(f'  <text x="{x+pad+1:.1f}" y="{ty:.1f}" font-size="{FONT_SIZE_BODY}" font-family="Arial">{escape_xml(_sanitize_sched_text(label))}:</text>')
        lines.append(f'  <text x="{x+pad+col1_w:.1f}" y="{ty:.1f}" font-size="{FONT_SIZE_BODY}" font-family="Arial">{escape_xml(_sanitize_sched_text(val))}</text>')
        ty += row_h
        lines.append(f'  <line x1="{x+pad:.1f}" y1="{ty:.1f}" x2="{x+w-pad:.1f}" y2="{ty:.1f}" stroke="#ccc" stroke-width="0.2"/>')
    lines.append('</g>')
    return "\n".join(lines)


# ==============================================================================
# Full A3 SVG assembly: border, frame, clip defs, view groups, zones
# ==============================================================================
def _build_a3_svg(view_groups_svgs, cfg):
    """Assemble final 1600x1131 A3 SVG from pre-rendered view groups."""
    style_block = (
        '<style type="text/css"><![CDATA['
        '@page { size: 420mm 297mm; margin: 0; }'
        'svg { width: 420mm; height: 297mm; display: block; }'
        ']]></style>'
    )
    # Border & frame using tuple rects (x0,y0,x1,y1)
    bx0, by0, bx1, by1 = BORDER_RECT
    fx0, fy0, fx1, fy1 = FRAME_RECT
    border = f'<rect x="{bx0:.2f}" y="{by0:.2f}" width="{bx1-bx0:.2f}" height="{by1-by0:.2f}" fill="none" stroke="#000" stroke-width="{BORDER_STROKE_W}"/>'
    frame = f'<rect x="{fx0:.2f}" y="{fy0:.2f}" width="{fx1-fx0:.2f}" height="{fy1-fy0:.2f}" fill="none" stroke="#888" stroke-width="0.3"/>'
    # Clip paths from VIEW_ZONE_MAP (tuple zones)
    clip_defs = ['<defs>']
    for vname, zone in VIEW_ZONE_MAP.items():
        cx, cy, cw, ch = zone[0], zone[1], zone[2]-zone[0], zone[3]-zone[1]
        clip_defs.append(f'  <clipPath id="viewport_{vname}"><rect x="{cx:.2f}" y="{cy:.2f}" width="{cw:.2f}" height="{ch:.2f}" /></clipPath>')
    for cid, zone in (("specblock", ZONE_SPEC), ("titleblock", ZONE_TITLE)):
        cx, cy, cw, ch = zone[0], zone[1], zone[2]-zone[0], zone[3]-zone[1]
        clip_defs.append(f'  <clipPath id="viewport_{cid}"><rect x="{cx:.2f}" y="{cy:.2f}" width="{cw:.2f}" height="{ch:.2f}" /></clipPath>')
    clip_defs.append('</defs>')
    # View groups with clip-path
    view_groups = []
    for vname, inner in view_groups_svgs:
        if inner:
            view_groups.append(f'  <g id="{vname}" clip-path="url(#viewport_{vname})">\n{inner}\n  </g>')
    # Spec & title blocks
    spec_svg = _build_spec_block_svg(cfg, ZONE_SPEC)
    title_svg = _build_title_block_svg(cfg, ZONE_TITLE)
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{int(A3_W_MM)}mm" height="{int(A3_H_MM)}mm" viewBox="0 0 {CANVAS_W} {CANVAS_H}">\n'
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





def build_all_sheets():
    """Create all 4 TechDraw sheets via deterministic projectEx HLR projection."""
    base_dir = Path(__file__).resolve().parent
    exports_dir = base_dir / "exports"
    drawings_dir = exports_dir / "drawings"
    drawings_dir.mkdir(parents=True, exist_ok=True)

    template_path = (
        r"C:\Program Files\FreeCAD 1.1\data\Mod\TechDraw\Templates"
        r"\FreeCAD-Drawing-Templates-master\ISO\A\ISO_A3_Landscape.svg"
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

        # Create doc + load STEP shape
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
        print(f"  [OK] {doc_name} bound: X[{bb.XMin:.1f},{bb.XMax:.1f}] Y[{bb.YMin:.1f},{bb.YMax:.1f}] Z[{bb.ZMin:.1f},{bb.ZMax:.1f}]")

        # Per-view deterministic projection -> polylines + bboxes
        view_groups_svgs = []
        view_bboxes = {}
        for vcfg in cfg["views"]:
            g_svg, sx0, sy0, sx1, sy1 = _build_view_polylines_unified(shape, vcfg)
            view_groups_svgs.append((vcfg["name"], g_svg))
            view_bboxes[vcfg["name"]] = (sx0, sy0, sx1, sy1)
            print(f"  [OK] {doc_name} | {vcfg['name']}: polylines={len(g_svg.splitlines())}, bbox=({sx0:.1f},{sy0:.1f})-({sx1:.1f},{sy1:.1f})")

        # Assemble A3 SVG + inject dimensions
        combined = _build_a3_svg(view_groups_svgs, cfg)
        combined = _add_dimension_lines(combined, view_bboxes, cfg, dim_labels=cfg.get("dim_labels"))

        valid, err = validate_svg(combined)
        if not valid:
            raise RuntimeError(f"SVG validation failed for {doc_name}: {err}")
        svg_path = drawings_dir / f"{doc_name}.svg"
        svg_path.write_text(combined, encoding="utf-8")
        print(f"  [OK] {doc_name}.svg written ({svg_path.stat().st_size} bytes)")

        # DXF via TechDraw page (minimal)
        page = doc.addObject("TechDraw::DrawPage", "Page")
        template = doc.addObject("TechDraw::DrawSVGTemplate", "Template")
        template.Template = template_path
        page.Template = template
        doc.recompute()
        dxf_path = drawings_dir / f"{doc_name}.dxf"
        TechDraw.writeDXFPage(page, str(dxf_path))
        print(f"  [OK] {doc_name}.dxf written ({dxf_path.stat().st_size} bytes)")

        # PDF via Edge headless (with fallback to weasyprint)
        pdf_path = drawings_dir / f"{doc_name}.pdf"
        html_wrapper = drawings_dir / f"{doc_name}.html"
        html_content = (
            '<!DOCTYPE html><html><head><meta charset="utf-8">'
            '<style>@page{size:420mm 297mm;margin:0}body{margin:0}svg{width:420mm;height:297mm;display:block}</style>'
            '</head><body>' + combined + '</body></html>'
        )
        html_wrapper.write_text(html_content, encoding="utf-8")
        pdf_done = False

        # Attempt Edge headless with robust flags
        edge_paths = [
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        ]
        tmp_user_dir = None
        try:
            import tempfile
            tmp_user_dir = tempfile.mkdtemp(prefix="msedgeUser_")
        except Exception:
            pass

        for edge in edge_paths:
            if not os.path.exists(edge):
                continue
            cmd = [
                edge,
                "--headless=new",
                "--no-sandbox",
                "--disable-gpu",
                "--disable-dev-shm-usage",
                "--no-pdf-header-footer",
                f"--user-data-dir={tmp_user_dir}" if tmp_user_dir else "--user-data-dir=None",
                "--print-to-pdf=" + str(pdf_path),
                html_wrapper.resolve().as_uri(),
            ]
            try:
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
                if proc.returncode == 0 and pdf_path.exists() and pdf_path.stat().st_size > 1000:
                    # Verify PDF starts with %PDF-
                    with open(pdf_path, "rb") as fh:
                        header = fh.read(4)
                    if header[:4] == b"%PDF":
                        pdf_done = True
                    else:
                        print(f"  [WARN] PDF header incorrect for {doc_name}")
                    break
            except Exception as e:
                print(f"  [WARN] msedge failed: {e}")
            finally:
                if tmp_user_dir and os.path.isdir(tmp_user_dir):
                    shutil.rmtree(tmp_user_dir, ignore_errors=True)

        # Fallback to weasyprint if Edge didn't succeed
        if not pdf_done:
            try:
                import weasyprint
                weasyprint.HTML(html_path=str(html_wrapper)).write_pdf(str(pdf_path))
                # Verify header
                with open(pdf_path, "rb") as fh:
                    header = fh.read(4)
                if header[:4] == b"%PDF":
                    pdf_done = True
                else:
                    print(f"  [WARN] weasyprint produced invalid PDF for {doc_name}")
            except Exception as e:
                print(f"  [WARN] weasyprint unavailable/failed: {e}")

        if pdf_done:
            print(f"  [OK] {doc_name}.pdf written ({pdf_path.stat().st_size} bytes)")
        else:
            print(f"  [WARN] PDF export skipped for {doc_name} (no headless PDF backend)")

        App.closeDocument(doc_name)

        generated.append(doc_name)
        print(f"  [OK] {doc_name} exported")

    return generated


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