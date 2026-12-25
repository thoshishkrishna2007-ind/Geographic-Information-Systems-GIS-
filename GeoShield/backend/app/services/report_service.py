"""Report generation service: ReportLab PDF with Matplotlib charts, CSV, and Excel exports."""

from __future__ import annotations

import csv
import io
from collections import Counter
from datetime import datetime, timezone
from typing import Any, Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from app.models.models import EmergencyResource, Incident
from app.services.hotspot_service import run_dbscan_hotspot_analysis
from app.services.risk_service import RISK_DISCLAIMER, get_latest_risk_assessments


def _filtered_incidents(
    db: Session,
    district: Optional[str] = None,
    category: Optional[str] = None,
    severity: Optional[str] = None,
    status: Optional[str] = None,
) -> list[Incident]:
    q = db.query(Incident)
    if district and district != "All":
        q = q.filter(Incident.district_name == district)
    if category and category != "All":
        q = q.filter(Incident.category == category)
    if severity and severity != "All":
        q = q.filter(Incident.severity == severity)
    if status and status != "All":
        q = q.filter(Incident.status == status)
    return q.order_by(Incident.occurred_at.desc()).all()


def generate_csv_export(
    db: Session,
    district: Optional[str] = None,
    category: Optional[str] = None,
    severity: Optional[str] = None,
    status: Optional[str] = None,
) -> bytes:
    """Export filtered incident records to UTF-8 CSV bytes."""
    incidents = _filtered_incidents(db, district, category, severity, status)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "Incident Code",
            "Name",
            "Category",
            "District",
            "Latitude",
            "Longitude",
            "Occurred At (UTC)",
            "Severity",
            "Status",
            "Affected Population",
            "Data Source",
            "Demo Data",
            "Description",
        ]
    )
    for inc in incidents:
        writer.writerow(
            [
                inc.incident_code,
                inc.name,
                inc.category,
                inc.district_name,
                inc.latitude,
                inc.longitude,
                inc.occurred_at.isoformat(),
                inc.severity,
                inc.status,
                inc.affected_population,
                inc.data_source,
                "YES (DEMO DATA)" if inc.is_demo_data else "NO",
                inc.description,
            ]
        )
    return buf.getvalue().encode("utf-8-sig")


def generate_excel_export(
    db: Session,
    district: Optional[str] = None,
    category: Optional[str] = None,
    severity: Optional[str] = None,
    status: Optional[str] = None,
) -> bytes:
    """Export multi-sheet formatted Excel workbook (Summary, Incidents, District Risk, Resources)."""
    incidents = _filtered_incidents(db, district, category, severity, status)
    risks = get_latest_risk_assessments(db)
    resources = db.query(EmergencyResource).order_by(EmergencyResource.district_name.asc()).all()

    wb = Workbook()
    header_fill = PatternFill(start_color="0F2942", end_color="0F2942", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    # Sheet 1: Executive Summary
    ws_sum = wb.active
    ws_sum.title = "Executive Summary"
    ws_sum.append(["GeoShield — Geospatial Disaster Intelligence & Emergency Response Report"])
    ws_sum["A1"].font = Font(size=14, bold=True, color="0E7490")
    ws_sum.append(["Generated At (UTC)", datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")])
    ws_sum.append(["Student / Author", "V. Thoshish Krishna (258P1A05G4) — Aditya College of Engineering, Madanapalle"])
    ws_sum.append(["Filters Applied", f"District={district or 'All'}, Category={category or 'All'}, Severity={severity or 'All'}, Status={status or 'All'}"])
    ws_sum.append([])
    ws_sum.append(["Metric", "Value"])
    for cell in ws_sum[6]:
        cell.fill = header_fill
        cell.font = header_font
    ws_sum.append(["Filtered Incidents", len(incidents)])
    ws_sum.append(["Active / Monitoring Incidents", sum(1 for i in incidents if i.status in {"Active", "Monitoring"})])
    ws_sum.append(["Critical Severity Incidents", sum(1 for i in incidents if i.severity == "Critical")])
    ws_sum.append(["Emergency Resources Mapped", len(resources)])
    ws_sum.append(["High/Critical Risk Districts", sum(1 for r in risks if r["risk_level"] in {"High", "Critical"})])
    ws_sum.append(["Methodology Note", RISK_DISCLAIMER])
    ws_sum.column_dimensions["A"].width = 34
    ws_sum.column_dimensions["B"].width = 88

    # Sheet 2: Incidents
    ws_inc = wb.create_sheet("Incidents")
    inc_headers = [
        "Code", "Name", "Category", "District", "Latitude", "Longitude",
        "Occurred At", "Severity", "Status", "Affected Pop", "Data Source", "Demo Flag"
    ]
    ws_inc.append(inc_headers)
    for cell in ws_inc[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")
    for inc in incidents:
        ws_inc.append([
            inc.incident_code, inc.name, inc.category, inc.district_name,
            inc.latitude, inc.longitude, inc.occurred_at.strftime("%Y-%m-%d %H:%M"),
            inc.severity, inc.status, inc.affected_population, inc.data_source,
            "DEMO DATA" if inc.is_demo_data else "USER DATA",
        ])

    # Sheet 3: District Risk Intelligence
    ws_risk = wb.create_sheet("District Risk")
    risk_headers = [
        "District", "Code", "Risk Score (0-100)", "Classification",
        "Incident Count", "Active Count", "Explanation"
    ]
    ws_risk.append(risk_headers)
    for cell in ws_risk[1]:
        cell.fill = header_fill
        cell.font = header_font
    for r in risks:
        ws_risk.append([
            r["district_name"], r["district_code"], r["risk_score"], r["risk_level"],
            r["incident_count"], r["active_incident_count"], r["explanation"],
        ])

    # Sheet 4: Emergency Resources
    ws_res = wb.create_sheet("Emergency Resources")
    res_headers = [
        "Code", "Name", "Category", "District", "Latitude", "Longitude",
        "Capacity", "Available", "Status", "Contact Info", "Demo Flag"
    ]
    ws_res.append(res_headers)
    for cell in ws_res[1]:
        cell.fill = header_fill
        cell.font = header_font
    for res in resources:
        ws_res.append([
            res.resource_code, res.name, res.category, res.district_name,
            res.latitude, res.longitude, res.capacity, res.available_capacity,
            res.status, res.contact_info, "DEMO DATA" if res.is_demo_data else "USER DATA",
        ])

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def _render_charts_png(incidents: list[Incident], risks: list[dict[str, Any]]) -> bytes:
    """Render side-by-side category distribution and district risk charts as a crisp PNG."""
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.3), dpi=160)
    fig.patch.set_facecolor("#0b132b")

    # Left chart: Category Distribution
    ax1 = axes[0]
    ax1.set_facecolor("#111d38")
    cat_counts = Counter(inc.category for inc in incidents)
    cats = list(cat_counts.keys()) or ["No Data"]
    vals = [cat_counts[c] for c in cats] if cat_counts else [0]
    bars1 = ax1.barh(cats, vals, color="#22d3ee", edgecolor="#06b6d4")
    ax1.set_title("Incidents by Category", color="#e2e8f0", fontsize=10, fontweight="bold", pad=8)
    ax1.tick_params(colors="#cbd5e1", labelsize=8)
    for spine in ax1.spines.values():
        spine.set_color("#334155")
    for b in bars1:
        w = b.get_width()
        ax1.text(w + 0.15, b.get_y() + b.get_height() / 2, str(int(w)), va="center", color="#f8fafc", fontsize=8)

    # Right chart: District Risk Scores
    ax2 = axes[1]
    ax2.set_facecolor("#111d38")
    d_names = [r["district_name"] for r in risks[:8]] or ["No Data"]
    d_scores = [r["risk_score"] for r in risks[:8]] or [0]
    bar_colors = [
        "#ef4444" if s >= 70 else "#f97316" if s >= 45 else "#eab308" if s >= 25 else "#22d3ee"
        for s in d_scores
    ]
    bars2 = ax2.barh(d_names, d_scores, color=bar_colors)
    ax2.set_xlim(0, 108)
    ax2.set_title("District Risk Classification Score (0-100)", color="#e2e8f0", fontsize=10, fontweight="bold", pad=8)
    ax2.tick_params(colors="#cbd5e1", labelsize=8)
    for spine in ax2.spines.values():
        spine.set_color("#334155")
    for b in bars2:
        w = b.get_width()
        ax2.text(w + 1.5, b.get_y() + b.get_height() / 2, f"{w:.1f}", va="center", color="#f8fafc", fontsize=8)

    plt.tight_layout(pad=1.4)
    img_buf = io.BytesIO()
    fig.savefig(img_buf, format="png", facecolor=fig.get_facecolor())
    plt.close(fig)
    return img_buf.getvalue()


def generate_pdf_report(
    db: Session,
    district: Optional[str] = None,
    category: Optional[str] = None,
    severity: Optional[str] = None,
    status: Optional[str] = None,
) -> bytes:
    """Generate a publication-quality ReportLab PDF analytical report."""
    incidents = _filtered_incidents(db, district, category, severity, status)
    risks = get_latest_risk_assessments(db)
    hotspots = run_dbscan_hotspot_analysis(
        db,
        category=category if category and category != "All" else None,
        district_name=district if district and district != "All" else None,
    )
    resources = db.query(EmergencyResource).all()

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=1.6 * cm,
        rightMargin=1.6 * cm,
        topMargin=1.6 * cm,
        bottomMargin=1.6 * cm,
        title="GeoShield Disaster Intelligence Report",
        author="V. Thoshish Krishna (258P1A05G4)",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "GSTitle",
        parent=styles["Title"],
        fontSize=17,
        textColor=colors.HexColor("#0e7490"),
        spaceAfter=6,
    )
    h2_style = ParagraphStyle(
        "GSH2",
        parent=styles["Heading2"],
        fontSize=12,
        textColor=colors.HexColor("#0f172a"),
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "GSBody",
        parent=styles["Normal"],
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#1e293b"),
    )
    note_style = ParagraphStyle(
        "GSNote",
        parent=styles["Normal"],
        fontSize=8.2,
        leading=11.5,
        textColor=colors.HexColor("#475569"),
    )

    story: list[Any] = []
    gen_ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    filters_str = (
        f"District: {district or 'All'} | Category: {category or 'All'} | "
        f"Severity: {severity or 'All'} | Status: {status or 'All'}"
    )

    story.append(Paragraph("GeoShield — Geospatial Disaster Intelligence & Emergency Response Report", title_style))
    story.append(
        Paragraph(
            f"<b>Generated:</b> {gen_ts} &nbsp;&nbsp;|&nbsp;&nbsp; <b>Demonstration Region:</b> Andhra Pradesh (Krishna-Godavari Basin)<br/>"
            f"<b>Academic Project:</b> V. Thoshish Krishna (Roll No: 258P1A05G4), B.Tech CSE (2nd Year), Aditya College of Engineering, Madanapalle<br/>"
            f"<b>Selected Filters:</b> {filters_str}",
            note_style,
        )
    )
    story.append(Spacer(1, 10))

    # KPI Summary Table
    kpi_data = [
        ["Filtered Incidents", "Active / Monitoring", "Critical Incidents", "DBSCAN Hotspots", "Emergency Resources"],
        [
            str(len(incidents)),
            str(sum(1 for i in incidents if i.status in {"Active", "Monitoring"})),
            str(sum(1 for i in incidents if i.severity == "Critical")),
            str(hotspots["cluster_count"]),
            str(len(resources)),
        ],
    ]
    kpi_table = Table(kpi_data, colWidths=[3.5 * cm] * 5)
    kpi_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f2942")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 8.5),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 1), (-1, 1), 12),
                ("TEXTCOLOR", (0, 1), (-1, 1), colors.HexColor("#0e7490")),
                ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#f0f9ff")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(kpi_table)
    story.append(Spacer(1, 12))

    # Visual Charts
    story.append(Paragraph("1. Geospatial Analytics & Risk Distribution Charts", h2_style))
    chart_png = _render_charts_png(incidents, risks)
    story.append(Image(io.BytesIO(chart_png), width=17.4 * cm, height=6.2 * cm))
    story.append(Spacer(1, 10))

    # District Risk Table
    story.append(Paragraph("2. District-Wise Geographic & Explainable Risk Summary", h2_style))
    risk_rows = [["District", "Code", "Risk Score", "Level", "Incidents", "Active"]]
    for r in risks:
        risk_rows.append(
            [
                r["district_name"],
                r["district_code"],
                f"{r['risk_score']:.1f} / 100",
                r["risk_level"],
                str(r["incident_count"]),
                str(r["active_incident_count"]),
            ]
        )
    r_table = Table(risk_rows, colWidths=[4.2 * cm, 2.2 * cm, 2.8 * cm, 2.8 * cm, 2.6 * cm, 2.6 * cm])
    r_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f2942")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                ("ALIGN", (2, 0), (-1, -1), "CENTER"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(r_table)
    story.append(Spacer(1, 10))

    # Hotspot Summary
    story.append(Paragraph("3. Spatial Hotspot Summary (DBSCAN Spherical Clustering)", h2_style))
    if hotspots["clusters"]:
        hs_rows = [["Cluster ID", "Primary District", "Incidents", "Dominant Hazard", "Centre (Lat, Lon)", "Radius (km)"]]
        for c in hotspots["clusters"][:8]:
            hs_rows.append(
                [
                    c["cluster_id"],
                    c["primary_district"],
                    str(c["incident_count"]),
                    c["dominant_category"],
                    f"{c['center_lat']:.3f}, {c['center_lon']:.3f}",
                    f"{c['radius_km']:.1f}",
                ]
            )
        hs_table = Table(hs_rows, colWidths=[2.2 * cm, 3.6 * cm, 2.0 * cm, 3.0 * cm, 3.8 * cm, 2.6 * cm])
        hs_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.2),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                    ("ALIGN", (2, 0), (-1, -1), "CENTER"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(hs_table)
    else:
        story.append(Paragraph("No multi-incident spatial clusters found under current filter criteria.", body_style))
    story.append(Spacer(1, 10))

    # Methodology, Data Sources & Limitations
    story.append(Paragraph("4. Data Sources, Methodology & Limitations", h2_style))
    story.append(
        Paragraph(
            "<b>Data Sources:</b> OpenStreetMap (ODbL) base cartography; simplified Krishna-Godavari administrative "
            "reference polygons derived from Natural Earth / geoBoundaries extents; NASA GIBS public WMTS tile overlays; "
            "USGS Earthquake Hazards GeoJSON feed (when reachable); and clearly labeled synthetic DEMO DATA records "
            "for academic evaluation (Andhra Pradesh Krishna-Godavari demonstration).",
            body_style,
        )
    )
    story.append(Spacer(1, 5))
    story.append(
        Paragraph(
            "<b>Methodology:</b> District risk scores (0–100) are calculated using a transparent weighted composite of "
            "historical incident frequency, mean severity & critical share, recency decay, and static coastal/river-basin "
            "geographic exposure. Unavailable live environmental telemetry is never fabricated; its weight is transparently "
            "re-normalized across available evidence. Spatial hotspots use scikit-learn DBSCAN with spherical Haversine distance.",
            body_style,
        )
    )
    story.append(Spacer(1, 5))
    story.append(
        Paragraph(
            f"<b>Limitations:</b> {RISK_DISCLAIMER} Synthetic demonstration incidents and emergency facilities must not "
            "be used for operational emergency dispatch.",
            note_style,
        )
    )

    doc.build(story)
    return buf.getvalue()
