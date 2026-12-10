import os
import sys
import datetime
from pathlib import Path
import FreeCAD as App
import Part

sys.path.insert(0, r"C:\CLERE Cad")
from params import PARAMS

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
            {"name": "SideView", "direction": (0.0, -1.0, 0.0), "x": 125.0, "y": 175.0},
            {"name": "EndView", "direction": (0.0, 0.0, 1.0), "x": 310.0, "y": 215.0},
            {"name": "IsoView", "direction": (0.577, -0.577, 0.577), "x": 310.0, "y": 125.0},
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
            {"name": "SideView", "direction": (0.0, -1.0, 0.0), "x": 130.0, "y": 175.0},
            {"name": "EndView", "direction": (0.0, 0.0, 1.0), "x": 305.0, "y": 215.0},
            {"name": "IsoView", "direction": (0.577, -0.577, 0.577), "x": 305.0, "y": 125.0},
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
            {"name": "SideView", "direction": (0.0, -1.0, 0.0), "x": 135.0, "y": 175.0},
            {"name": "EndView", "direction": (0.0, 0.0, 1.0), "x": 305.0, "y": 215.0},
            {"name": "IsoView", "direction": (0.577, -0.577, 0.577), "x": 305.0, "y": 125.0},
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
            {"name": "SideView", "direction": (0.0, -1.0, 0.0), "x": 135.0, "y": 175.0},
            {"name": "EndView", "direction": (0.0, 0.0, 1.0), "x": 305.0, "y": 215.0},
            {"name": "IsoView", "direction": (0.577, -0.577, 0.577), "x": 305.0, "y": 125.0},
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


def _export_sheet_outputs(doc, page, out_dir, doc_name):
    """Export TechDraw page to SVG, DXF, and PDF (best-effort headless)."""
    import TechDraw

    svg_path = out_dir / f"{doc_name}.svg"
    dxf_path = out_dir / f"{doc_name}.dxf"
    pdf_path = out_dir / f"{doc_name}.pdf"

    page.exportSvg(str(svg_path))
    TechDraw.writeDXFPage(page, str(dxf_path))

    def _is_genuine_pdf(p):
        try:
            with open(p, "rb") as fh:
                return fh.read(5) == b"%PDF-"
        except Exception:
            return False

    pdf_done = False
    if hasattr(page, "exportPdf"):
        try:
            page.exportPdf(str(pdf_path))
            pdf_done = _is_genuine_pdf(pdf_path)
        except Exception:
            pdf_done = False
    if not pdf_done:
        for mod_name in ("PySide6", "PySide2", "PySide", "pyside6", "pyside2"):
            try:
                qt_widgets = __import__(mod_name + ".QtWidgets", fromlist=["QApplication"])
                qt_core = __import__(mod_name + ".QtCore", fromlist=["QCoreApplication"])
                qt_gui = __import__(mod_name + ".QtGui", fromlist=["QPrinter", "QPainter"])
                qt_svg = __import__(mod_name + ".QtSvg", fromlist=["QSvgRenderer"])
                if qt_core.QCoreApplication.instance() is None:
                    _app = qt_widgets.QApplication([])  # noqa: F841 (keep alive)
                printer = qt_gui.QPrinter(qt_gui.QPrinter.HighResolution)
                printer.setOutputFormat(qt_gui.QPrinter.PdfFormat)
                printer.setOutputFileName(str(pdf_path))
                printer.setPageSize(qt_gui.QPrinter.A3)
                printer.setPageOrientation(qt_gui.QPageLayout.Orientation.Landscape) if hasattr(qt_gui, "QPageLayout") else printer.setOrientation(qt_gui.QPrinter.Landscape)
                painter = qt_gui.QPainter(printer)
                renderer = qt_svg.QSvgRenderer(str(svg_path))
                renderer.render(painter)
                painter.end()
                pdf_done = _is_genuine_pdf(pdf_path)
                if pdf_done:
                    break
            except Exception:
                continue
    if not pdf_done:
        print(f"  [WARN]  PDF export skipped for {doc_name} (no headless PDF backend)")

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
        shape.read(str(step_path))

        part_obj = doc.addObject("Part::Feature", "SourceShape")
        part_obj.Shape = shape

        page = doc.addObject("TechDraw::DrawPage", "Page")
        template = doc.addObject("TechDraw::DrawSVGTemplate", "Template")
        template.Template = template_path
        page.Template = template

        _populate_template_texts(template, cfg, today_str)

        view_objects = []
        for vcfg in cfg["views"]:
            view = doc.addObject("TechDraw::DrawViewPart", vcfg["name"])
            view.Source = [part_obj]
            view.Direction = App.Vector(*vcfg["direction"])
            view.Scale = cfg["scale"]
            view.X = vcfg["x"]
            view.Y = vcfg["y"]
            if hasattr(view, "HardHidden"):
                view.HardHidden = True
            elif hasattr(view, "ShowHiddenLines"):
                view.ShowHiddenLines = True
            page.addView(view)
            view_objects.append(view)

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

        doc.recompute()
        _export_sheet_outputs(page, view_objects, drawings_dir, doc_name)
        generated.append(doc_name)
        print(f"  [OK] {doc_name} exported")

    return generated


# -----------------------------------------------------------------------------
# Export helper – FreeCAD 1.1 TechDraw API (headless-safe)
# -----------------------------------------------------------------------------
def _export_sheet_outputs(page, view_objects, out_dir, doc_name):
    """Export a TechDraw sheet to SVG/DXF/PDF using FreeCAD 1.1 APIs."""
    import re
    import TechDraw

    svg_path = out_dir / f"{doc_name}.svg"
    dxf_path = out_dir / f"{doc_name}.dxf"
    pdf_path = out_dir / f"{doc_name}.pdf"

    # --- SVG: combine each view's SVG content into one document ---
    parts = []
    for v in view_objects:
        try:
            inner = TechDraw.viewPartAsSvg(v) or ""
        except Exception:
            inner = ""
        inner = re.sub(r"^\s*<svg[^>]*>\s*", "", inner, flags=re.S)
        inner = re.sub(r"\s*</svg>\s*$", "", inner, flags=re.S)
        parts.append(f'  <g id="{v.Name}">\n{inner}\n  </g>')
    combined = (
        '<svg xmlns="http://www.w3.org/2000/svg"\n'
        '     width="420mm" height="297mm" viewBox="0 0 420 297">\n'
        + "\n".join(parts)
        + "\n</svg>\n"
    )
    svg_path.write_text(combined, encoding="utf-8")

    # --- DXF ---
    TechDraw.writeDXFPage(page, str(dxf_path))

    # --- PDF via Qt QPrinter + QSvgRenderer ---
    import os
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
        pdf_done = True
    except Exception as e:
        print(f"  [WARN] PDF export skipped for {doc_name} ({e})")
    if not pdf_done:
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