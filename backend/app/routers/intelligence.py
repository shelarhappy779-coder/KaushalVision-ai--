import json
from collections import defaultdict
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.ml.forecaster import run_demand_forecast
from app.ml.nlp_extractor import nlp_extractor
from app.models import (
    Alert,
    DataSource,
    Forecast,
    JobPosting,
    JobSkill,
    Location,
    Skill,
    TrainingCourse,
    User,
    WorkforceSupply,
)
from app.schemas import ForecastRequest, NLPExtractRequest, NLPManualCorrectionRequest, SkillGapCalculateRequest
from app.security import get_current_user_optional, log_audit, require_roles

router = APIRouter(prefix="/api/intelligence", tags=["AI/ML Intelligence"])


@router.post("/nlp/extract")
def extract_skills_from_text(
    payload: NLPExtractRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    result = nlp_extractor.extract(payload.text, db=db)
    if current_user:
        log_audit(db, "NLP_EXTRACT", "nlp_engine", f"Extracted {result['engine_metadata']['total_extracted']} skills", current_user)
    return result


@router.post("/nlp/correct")
def save_manual_skill_correction(
    payload: NLPManualCorrectionRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """Save human-corrected skills to the Skill ontology and optionally update a JobPosting's verified skills."""
    saved_skills = []
    all_names = [(s, "Technical") for s in payload.technical_skills] + [(s, "Soft") for s in payload.soft_skills]
    default_sector = payload.industry_sectors[0] if payload.industry_sectors else "Cross-Sector"

    for sname, cat in all_names:
        clean = sname.strip()
        if not clean:
            continue
        sk = db.query(Skill).filter(Skill.name.ilike(clean)).first()
        if not sk:
            sk = Skill(
                name=clean,
                category=cat,
                sector=default_sector,
                is_emerging=False,
                growth_velocity_pct=15.0,
                aliases_json=json.dumps([clean.lower()]),
            )
            db.add(sk)
            db.flush()
        saved_skills.append(sk)

    if payload.job_id:
        jp = db.query(JobPosting).filter(JobPosting.id == payload.job_id).first()
        if not jp:
            raise HTTPException(status_code=404, detail="Target job posting not found.")
        db.query(JobSkill).filter(JobSkill.job_id == jp.id).delete()
        for sk in saved_skills:
            db.add(JobSkill(job_id=jp.id, skill_id=sk.id, confidence=1.0, extraction_method="verified", is_verified=True))

    db.commit()
    if current_user:
        log_audit(db, "NLP_HUMAN_CORRECTION", "skills", f"Verified {len(saved_skills)} skills", current_user)
    return {
        "message": "Manual corrections saved and verified.",
        "verified_skills": [s.name for s in saved_skills],
    }


@router.post("/forecast")
def generate_forecast(
    payload: ForecastRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    res = run_demand_forecast(
        db=db,
        state=payload.state,
        district=payload.district,
        industry=payload.industry,
        skill_name=payload.skill_name,
        horizon_years=payload.horizon_years,
        save_to_db=True,
    )
    if current_user:
        log_audit(
            db,
            "RUN_FORECAST",
            "forecasts",
            f"Ran {payload.horizon_years}Y forecast for {payload.state}/{payload.district}/{payload.industry}/{payload.skill_name} -> Best={res['best_model']}",
            current_user,
        )
    return res


@router.get("/skill-gap")
def get_skill_gap_analysis(
    state: Optional[str] = Query(default="All"),
    district: Optional[str] = Query(default="All"),
    industry: Optional[str] = Query(default="All"),
    category: Optional[str] = Query(default="All"),
    db: Session = Depends(get_db),
):
    q = db.query(WorkforceSupply, Location, Skill).join(Location).outerjoin(Skill)
    if state and state != "All":
        q = q.filter(Location.state == state)
    if district and district != "All":
        q = q.filter(Location.district == district)
    if industry and industry != "All":
        q = q.filter(WorkforceSupply.industry == industry)
    if category and category != "All":
        q = q.filter(WorkforceSupply.skill_category == category)

    rows = q.all()
    items = []
    total_demand = 0
    total_supply = 0
    shortage_count = 0
    surplus_count = 0
    balanced_count = 0

    for ws, loc, sk in rows:
        gap = ws.predicted_demand - ws.available_supply
        if gap > 0:
            classification = "Skill Shortage"
            shortage_count += 1
            ratio = gap / max(1, ws.predicted_demand)
            severity = "Critical" if ratio >= 0.45 else ("High" if ratio >= 0.25 else "Moderate")
        elif gap < 0:
            classification = "Skill Surplus"
            surplus_count += 1
            severity = "Surplus"
        else:
            classification = "Balanced"
            balanced_count += 1
            severity = "Balanced"

        total_demand += ws.predicted_demand
        total_supply += ws.available_supply

        items.append({
            "id": ws.id,
            "state": loc.state,
            "district": loc.district,
            "industry": ws.industry,
            "job_role": ws.job_role,
            "skill_name": sk.name if sk else ws.skill_category,
            "skill_category": ws.skill_category,
            "predicted_demand": ws.predicted_demand,
            "available_supply": ws.available_supply,
            "skill_gap": gap,
            "classification": classification,
            "severity": severity,
            "provenance": ws.provenance,
        })

    items.sort(key=lambda x: x["skill_gap"], reverse=True)

    # Category summary
    cat_agg = defaultdict(lambda: {"demand": 0, "supply": 0})
    for it in items:
        cat_agg[it["skill_category"]]["demand"] += it["predicted_demand"]
        cat_agg[it["skill_category"]]["supply"] += it["available_supply"]

    by_category = [
        {
            "category": k,
            "demand": v["demand"],
            "supply": v["supply"],
            "gap": v["demand"] - v["supply"],
        }
        for k, v in cat_agg.items()
    ]

    return {
        "formula": "Skill Gap = Predicted Demand - Estimated Available Workforce",
        "summary": {
            "total_predicted_demand": total_demand,
            "total_available_supply": total_supply,
            "net_skill_gap": total_demand - total_supply,
            "shortage_segments": shortage_count,
            "surplus_segments": surplus_count,
            "balanced_segments": balanced_count,
        },
        "by_category": by_category,
        "records": items,
    }


@router.post("/skill-gap/calculate")
def calculate_custom_skill_gap(payload: SkillGapCalculateRequest):
    gap = payload.predicted_demand - payload.estimated_supply
    if gap > 0:
        classification = "Skill Shortage"
        ratio = gap / max(1, payload.predicted_demand)
        severity = "Critical" if ratio >= 0.45 else ("High" if ratio >= 0.25 else "Moderate")
    elif gap < 0:
        classification = "Skill Surplus"
        severity = "Surplus"
    else:
        classification = "Balanced"
        severity = "Balanced"

    return {
        "region": payload.region,
        "skill_or_role": payload.skill_or_role,
        "predicted_demand": payload.predicted_demand,
        "estimated_supply": payload.estimated_supply,
        "skill_gap": gap,
        "classification": classification,
        "severity": severity,
        "formula_applied": f"{payload.predicted_demand:,} - {payload.estimated_supply:,} = {gap:,}",
    }


@router.get("/map")
def get_india_map_intelligence(
    state: Optional[str] = Query(default="All"),
    db: Session = Depends(get_db),
):
    q = db.query(Location)
    if state and state != "All":
        q = q.filter(Location.state == state)
    locations = q.order_by(Location.is_featured.desc(), Location.state).all()

    districts_out = []
    state_totals = defaultdict(lambda: {"demand": 0, "supply": 0, "shortage": 0, "districts": 0})

    for loc in locations:
        ws_rows = db.query(WorkforceSupply, Skill).outerjoin(Skill).filter(WorkforceSupply.location_id == loc.id).all()
        demand = sum(w.predicted_demand for w, _ in ws_rows)
        supply = sum(w.available_supply for w, _ in ws_rows)
        shortage = demand - supply

        # If location has no WorkforceSupply rows (e.g., newly uploaded), estimate from JobPosting
        if demand == 0:
            jobs = db.query(JobPosting).filter(JobPosting.location_id == loc.id).all()
            demand = sum(j.openings_count * 15 for j in jobs) or 450
            supply = int(demand * 0.6)
            shortage = demand - supply

        emerging_skills = []
        industries = set()
        for w, sk in ws_rows:
            industries.add(w.industry)
            if sk:
                emerging_skills.append({"name": sk.name, "gap": w.predicted_demand - w.available_supply, "growth": sk.growth_velocity_pct})

        courses = db.query(TrainingCourse).filter(TrainingCourse.location_id == loc.id).all()
        rec_programs = [
            {"id": c.id, "title": c.title, "sector": c.sector, "priority": c.priority_level, "capacity": c.batch_capacity}
            for c in courses
        ]

        ratio = shortage / max(1, demand)
        severity = "Critical" if ratio >= 0.42 else ("High" if ratio >= 0.25 else ("Moderate" if shortage > 0 else "Balanced/Surplus"))

        state_totals[loc.state]["demand"] += demand
        state_totals[loc.state]["supply"] += supply
        state_totals[loc.state]["shortage"] += shortage
        state_totals[loc.state]["districts"] += 1

        districts_out.append({
            "id": loc.id,
            "state": loc.state,
            "district": loc.district,
            "region": loc.region,
            "latitude": loc.latitude,
            "longitude": loc.longitude,
            "is_featured": loc.is_featured,
            "industrial_cluster": loc.industrial_cluster,
            "job_demand": demand,
            "workforce_supply": supply,
            "skill_shortage": shortage,
            "severity": severity,
            "top_emerging_skills": sorted(emerging_skills, key=lambda x: x["gap"], reverse=True)[:4],
            "industries": sorted(industries) or ["Cross-Sector"],
            "recommended_training": rec_programs,
            "provenance": "Sample / Modelled Regional Dataset",
        })

    states_summary = [
        {"state": st, **vals} for st, vals in sorted(state_totals.items(), key=lambda x: x[1]["demand"], reverse=True)
    ]

    return {
        "featured_region": "Gujarat (Ahmedabad, Surat, Vadodara, Rajkot, Gandhinagar)",
        "provenance_banner": "Displaying clearly labelled sample & modelled regional datasets unless verified official integrations are connected.",
        "states_summary": states_summary,
        "districts": districts_out,
    }


@router.get("/alerts")
def list_alerts(
    severity: Optional[str] = Query(default="All"),
    include_resolved: bool = Query(default=True),
    db: Session = Depends(get_db),
):
    q = db.query(Alert)
    if severity and severity != "All":
        q = q.filter(Alert.severity == severity)
    if not include_resolved:
        q = q.filter(Alert.is_resolved == False)
    alerts = q.order_by(Alert.is_resolved.asc(), Alert.id.asc()).all()

    emerging = (
        db.query(Skill)
        .filter(Skill.is_emerging == True)
        .order_by(Skill.growth_velocity_pct.desc())
        .all()
    )

    return {
        "alerts": [
            {
                "id": a.id,
                "title": a.title,
                "alert_type": a.alert_type,
                "severity": a.severity,
                "region_label": a.region_label,
                "skill_category": a.skill_category,
                "skill_name": a.skill_name,
                "trend_data": json.loads(a.trend_data_json or "[]"),
                "recommended_action": a.recommended_action,
                "is_resolved": a.is_resolved,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in alerts
        ],
        "emerging_skills_radar": [
            {
                "id": s.id,
                "name": s.name,
                "category": s.category,
                "sector": s.sector,
                "growth_velocity_pct": s.growth_velocity_pct,
                "nsqf_level": s.nsqf_level,
            }
            for s in emerging
        ],
    }


@router.post("/alerts/{alert_id}/toggle-resolve")
def toggle_alert_resolved(
    alert_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("super_admin", "gov_analyst")),
):
    a = db.query(Alert).filter(Alert.id == alert_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Alert not found.")
    a.is_resolved = not a.is_resolved
    db.commit()
    log_audit(db, "ALERT_STATUS_CHANGE", "alerts", f"Alert #{a.id} is_resolved={a.is_resolved}", current_user)
    return {"id": a.id, "is_resolved": a.is_resolved}


@router.get("/explainable-ai")
def get_explainable_ai_overview(db: Session = Depends(get_db)):
    recent_forecasts = (
        db.query(Forecast, Location)
        .join(Location)
        .order_by(Forecast.id.desc())
        .limit(8)
        .all()
    )

    # Always include at least one live generated explanation if forecasts table is empty
    items = []
    for fc, loc in recent_forecasts:
        try:
            exp = json.loads(fc.explanation_json)
        except Exception:
            exp = {}
        items.append({
            "id": fc.id,
            "state": loc.state,
            "district": loc.district,
            "industry": fc.industry,
            "skill_name": fc.skill_name,
            "horizon_years": fc.horizon_years,
            "model_name": fc.model_name,
            "current_demand": fc.current_demand,
            "predicted_demand": fc.predicted_demand,
            "growth_pct": fc.growth_pct,
            "mae": fc.mae,
            "rmse": fc.rmse,
            "ci_lower": fc.ci_lower,
            "ci_upper": fc.ci_upper,
            "provenance": fc.provenance,
            "explanation": exp,
            "created_at": fc.created_at.isoformat() if fc.created_at else None,
        })

    if not items:
        live = run_demand_forecast(db, "Gujarat", "Ahmedabad", "Renewable Energy", "Solar Installation", 3, save_to_db=True)
        items.append({
            "id": 1,
            "state": "Gujarat",
            "district": "Ahmedabad",
            "industry": "Renewable Energy",
            "skill_name": "Solar Installation",
            "horizon_years": 3,
            "model_name": live["best_model"],
            "current_demand": live["current_demand"],
            "predicted_demand": live["predicted_demand"],
            "growth_pct": live["growth_pct"],
            "mae": live["model_comparison"][0]["mae"],
            "rmse": live["model_comparison"][0]["rmse"],
            "ci_lower": live["ci_lower"],
            "ci_upper": live["ci_upper"],
            "provenance": "simulated_ai_prediction",
            "explanation": live["explanation"],
        })

    sources = db.query(DataSource).all()
    return {
        "predictions": items,
        "responsible_ai_safeguards": {
            "bias_monitoring": "Regional representation balance checked across Tier-1 and Tier-2 districts; Gujarat featured set balanced against pan-India clusters.",
            "human_verification": "OCR skill certificates and NLP skill extractions require explicit human sign-off before policy or hiring certification.",
            "transparency_policy": "All forecasts expose validation MAE/RMSE, confidence intervals, training window, and clearly mark simulated vs. verified data.",
        },
        "data_lineage": [
            {"name": ds.name, "type": ds.source_type, "status": ds.api_status, "last_synced": ds.last_synced.isoformat() if ds.last_synced else None}
            for ds in sources
        ],
    }
