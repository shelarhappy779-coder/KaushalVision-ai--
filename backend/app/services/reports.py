import csv
import io
from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Image as RLImage, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from app.ml.forecaster import run_demand_forecast
from app.models import DataSource, JobPosting, Location, Skill, TrainingCourse, WorkforceSupply


REPORT_TYPES = {
    "labour_market": "Labour Market Intelligence Report",
    "skill_gap": "Skill Gap Analysis Report",
    "district": "District Intelligence Report (Gujarat Featured)",
    "forecast": "Future Job Demand Forecast Report",
    "training": "Smart Training Recommendation & Capacity Report",
}


def _collect_report_rows(db: Session, report_type: str, state: str = "All") -> Tuple[List[str], List[List[Any]], Dict[str, Any]]:
    meta = {
        "title": REPORT_TYPES.get(report_type, "KaushalVision AI Intelligence Report"),
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "state_filter": state,
        "methodology": (
            "Skill Gap = Predicted Demand - Estimated Available Workforce. "
            "Forecasting evaluated using Linear Regression, Random Forest, XGBoost, and ARIMA on historical demand time series."
        ),
        "sources": [ds.name + f" ({ds.source_type})" for ds in db.query(DataSource).all()],
    }

    if report_type == "labour_market":
        q = db.query(JobPosting, Location).join(Location)
        if state != "All":
            q = q.filter(Location.state == state)
        rows = q.order_by(JobPosting.openings_count.desc()).limit(40).all()
        headers = ["Job Title", "Company", "Industry", "State", "District", "Salary Range (INR)", "Openings", "Source"]
        data = [
            [
                jp.title,
                jp.company,
                jp.industry,
                loc.state,
                loc.district,
                f"{jp.min_salary:,}-{jp.max_salary:,}",
                jp.openings_count,
                jp.source_type.upper(),
            ]
            for jp, loc in rows
        ]
        return headers, data, meta

    elif report_type == "skill_gap":
        q = db.query(WorkforceSupply, Location, Skill).join(Location).outerjoin(Skill)
        if state != "All":
            q = q.filter(Location.state == state)
        rows = q.all()
        headers = ["State", "District", "Industry", "Skill / Role", "Predicted Demand", "Available Supply", "Skill Gap", "Status"]
        data = []
        for ws, loc, sk in rows:
            gap = ws.predicted_demand - ws.available_supply
            status = "Shortage" if gap > 0 else ("Surplus" if gap < 0 else "Balanced")
            data.append([
                loc.state,
                loc.district,
                ws.industry,
                sk.name if sk else ws.job_role,
                ws.predicted_demand,
                ws.available_supply,
                gap,
                status,
            ])
        data.sort(key=lambda r: r[6], reverse=True)
        return headers, data, meta

    elif report_type == "district":
        locs = db.query(Location).all()
        if state != "All":
            locs = [l for l in locs if l.state == state]
        headers = ["State", "District", "Featured", "Total Demand", "Available Supply", "Net Shortage", "Industrial Cluster"]
        data = []
        for loc in locs:
            ws_list = db.query(WorkforceSupply).filter(WorkforceSupply.location_id == loc.id).all()
            dem = sum(w.predicted_demand for w in ws_list)
            sup = sum(w.available_supply for w in ws_list)
            data.append([
                loc.state,
                loc.district,
                "Yes" if loc.is_featured else "No",
                dem,
                sup,
                dem - sup,
                (loc.industrial_cluster or "")[:48],
            ])
        data.sort(key=lambda r: r[5], reverse=True)
        return headers, data, meta

    elif report_type == "forecast":
        fc = run_demand_forecast(
            db,
            state=state if state != "All" else "Gujarat",
            district="All",
            industry="All",
            skill_name="All",
            horizon_years=3,
            save_to_db=False,
        )
        headers = ["Model", "Validation MAE", "Validation RMSE", "3Y Predicted Demand", "Growth %", "Best Model"]
        data = [
            [
                m["model_name"],
                m["mae"],
                m["rmse"],
                m["predicted_end_demand"],
                f"{m['growth_pct']:+.2f}%",
                "YES" if m["model_name"] == fc["best_model"] else "No",
            ]
            for m in fc["model_comparison"]
        ]
        meta["forecast_summary"] = fc
        return headers, data, meta

    else:  # training
        q = db.query(TrainingCourse, Location).join(Location)
        if state != "All":
            q = q.filter(Location.state == state)
        rows = q.all()
        headers = ["Course Title", "Sector", "State", "District", "NSQF", "Capacity", "Enrolled", "Priority", "Placement %"]
        data = [
            [
                c.title,
                c.sector,
                loc.state,
                loc.district,
                f"L{c.nsqf_level}",
                c.batch_capacity,
                c.enrolled_count,
                c.priority_level,
                f"{c.placement_rate_pct:.1f}%",
            ]
            for c, loc in rows
        ]
        return headers, data, meta


def generate_csv_report(db: Session, report_type: str, state: str = "All") -> bytes:
    headers, data, meta = _collect_report_rows(db, report_type, state)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["KAUSHALVISION AI - " + meta["title"]])
    writer.writerow(["Generated At", meta["generated_at"], "Scope", state])
    writer.writerow(["Methodology", meta["methodology"]])
    writer.writerow(["Data Sources", "; ".join(meta["sources"])])
    writer.writerow([])
    writer.writerow(headers)
    writer.writerows(data)
    return buf.getvalue().encode("utf-8")


def _make_chart_png(report_type: str, headers: List[str], data: List[List[Any]]) -> io.BytesIO:
    fig, ax = plt.subplots(figsize=(6.8, 2.7), dpi=150)
    fig.patch.set_facecolor("#0f172a")
    ax.set_facecolor("#111c36")

    labels = []
    values = []
    if report_type in ("skill_gap", "district") and data:
        for row in data[:7]:
            lbl = f"{row[1]}" if len(row) > 1 else str(row[0])
            val = float(row[6] if report_type == "skill_gap" else row[5])
            labels.append(lbl[:16])
            values.append(val)
        bar_colors = ["#06b6d4" if v >= 0 else "#10b981" for v in values]
        ax.barh(labels[::-1], values[::-1], color=bar_colors[::-1])
        ax.set_title("Top Skill Gaps by Region (Demand - Supply)", color="white", fontsize=10, pad=8)
    elif report_type == "forecast" and data:
        for row in data:
            labels.append(str(row[0]))
            values.append(float(row[3]))
        ax.bar(labels, values, color=["#2563eb", "#06b6d4", "#38bdf8", "#818cf8"])
        ax.set_title("3-Year Predicted Demand Comparison Across ML Models", color="white", fontsize=10, pad=8)
    else:
        for row in data[:7]:
            labels.append(str(row[0])[:18])
            try:
                values.append(float(row[-2]) if report_type == "labour_market" else float(row[5]))
            except Exception:
                values.append(10.0)
        ax.barh(labels[::-1], values[::-1], color="#38bdf8")
        ax.set_title("Top Records Summary", color="white", fontsize=10, pad=8)

    ax.tick_params(colors="#cbd5e1", labelsize=8)
    for spine in ax.spines.values():
        spine.set_color("#334155")
    plt.tight_layout()
    out = io.BytesIO()
    plt.savefig(out, format="png", facecolor=fig.get_facecolor())
    plt.close(fig)
    out.seek(0)
    return out


def generate_pdf_report(db: Session, report_type: str, state: str = "All") -> bytes:
    headers, data, meta = _collect_report_rows(db, report_type, state)
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=30, leftMargin=30, topMargin=32, bottomMargin=32)

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("KVTitle", parent=styles["Heading1"], fontSize=16, textColor=colors.HexColor("#0f172a"), spaceAfter=4)
    sub_style = ParagraphStyle("KVSub", parent=styles["Normal"], fontSize=9, textColor=colors.HexColor("#334155"), spaceAfter=6)
    cell_style = ParagraphStyle("KVCell", parent=styles["Normal"], fontSize=7.5, leading=9.5, textColor=colors.HexColor("#0f172a"))

    story = [
        Paragraph("KAUSHALVISION AI — Workforce & Skill Intelligence", title_style),
        Paragraph(f"<b>Report:</b> {meta['title']} &nbsp;|&nbsp; <b>Scope:</b> {state} &nbsp;|&nbsp; <b>Generated:</b> {meta['generated_at']}", sub_style),
        Paragraph(f"<b>Methodology:</b> {meta['methodology']}", sub_style),
        Paragraph(f"<b>Data Sources & Provenance:</b> {'; '.join(meta['sources'])} (Sample/Demonstration baseline unless marked Verified)", sub_style),
        Spacer(1, 8),
    ]

    if data:
        chart_buf = _make_chart_png(report_type, headers, data)
        story.append(RLImage(chart_buf, width=6.6 * inch, height=2.6 * inch))
        story.append(Spacer(1, 10))

    table_rows = [[Paragraph(f"<b>{h}</b>", cell_style) for h in headers]]
    for row in data[:25]:
        table_rows.append([Paragraph(str(col), cell_style) for col in row])

    col_w = (7.4 * inch) / max(1, len(headers))
    tbl = Table(table_rows, colWidths=[col_w] * len(headers), repeatRows=1)
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#f8fafc"), colors.HexColor("#eff6ff")]),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(tbl)
    doc.build(story)
    buf.seek(0)
    return buf.read()
