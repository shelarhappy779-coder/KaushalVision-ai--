from collections import defaultdict
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    Alert,
    HistoricalDemand,
    JobPosting,
    Location,
    Skill,
    TrainingCentre,
    TrainingCourse,
    User,
    WorkforceSupply,
)
from app.security import get_current_user_optional

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/overview")
def get_executive_overview(
    state: Optional[str] = Query(default="All"),
    industry: Optional[str] = Query(default="All"),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    # Job Opportunities
    job_q = db.query(JobPosting).join(Location)
    if state and state != "All":
        job_q = job_q.filter(Location.state == state)
    if industry and industry != "All":
        job_q = job_q.filter(JobPosting.industry == industry)
    jobs = job_q.all()
    total_job_opportunities = sum(j.openings_count for j in jobs)

    # Demand vs Supply
    ws_q = db.query(WorkforceSupply, Location, Skill).join(Location).outerjoin(Skill)
    if state and state != "All":
        ws_q = ws_q.filter(Location.state == state)
    if industry and industry != "All":
        ws_q = ws_q.filter(WorkforceSupply.industry == industry)
    ws_rows = ws_q.all()

    total_predicted_demand = sum(w.predicted_demand for w, _, _ in ws_rows)
    total_available_workforce = sum(w.available_supply for w, _, _ in ws_rows)
    net_shortage = total_predicted_demand - total_available_workforce
    shortage_index = round((max(0, net_shortage) / max(1, total_predicted_demand)) * 100.0, 1)

    # Industry Demand Breakdown
    ind_map = defaultdict(lambda: {"demand": 0, "supply": 0})
    state_map = defaultdict(lambda: {"demand": 0, "supply": 0, "districts": set()})
    district_gaps = []

    for ws, loc, sk in ws_rows:
        ind_map[ws.industry]["demand"] += ws.predicted_demand
        ind_map[ws.industry]["supply"] += ws.available_supply
        state_map[loc.state]["demand"] += ws.predicted_demand
        state_map[loc.state]["supply"] += ws.available_supply
        state_map[loc.state]["districts"].add(loc.district)

    # Aggregate District-wise Skill Gap
    dist_agg = defaultdict(lambda: {"state": "", "district": "", "demand": 0, "supply": 0, "featured": False})
    for ws, loc, _ in ws_rows:
        key = (loc.state, loc.district)
        dist_agg[key]["state"] = loc.state
        dist_agg[key]["district"] = loc.district
        dist_agg[key]["demand"] += ws.predicted_demand
        dist_agg[key]["supply"] += ws.available_supply
        dist_agg[key]["featured"] = loc.is_featured

    for d in dist_agg.values():
        gap = d["demand"] - d["supply"]
        district_gaps.append({
            "state": d["state"],
            "district": d["district"],
            "demand": d["demand"],
            "supply": d["supply"],
            "skill_gap": gap,
            "status": "Shortage" if gap > 0 else ("Surplus" if gap < 0 else "Balanced"),
            "is_featured": d["featured"],
        })
    district_gaps.sort(key=lambda x: x["skill_gap"], reverse=True)

    industry_demand = [
        {
            "industry": k,
            "demand": v["demand"],
            "supply": v["supply"],
            "gap": v["demand"] - v["supply"],
        }
        for k, v in sorted(ind_map.items(), key=lambda x: x[1]["demand"], reverse=True)
    ]

    state_intelligence = [
        {
            "state": k,
            "demand": v["demand"],
            "supply": v["supply"],
            "gap": v["demand"] - v["supply"],
            "districts_tracked": len(v["districts"]),
        }
        for k, v in sorted(state_map.items(), key=lambda x: x[1]["demand"], reverse=True)
    ]

    # Historical Trends & Forecast Preview (last 12 months + 12 months projected)
    hist_q = db.query(HistoricalDemand).join(Location)
    if state and state != "All":
        hist_q = hist_q.filter(Location.state == state)
    if industry and industry != "All":
        hist_q = hist_q.filter(HistoricalDemand.industry == industry)
    hist_rows = hist_q.all()

    monthly_agg = defaultdict(lambda: {"demand": 0, "supply": 0})
    for hr in hist_rows:
        monthly_agg[hr.period_date]["demand"] += hr.demand_count
        monthly_agg[hr.period_date]["supply"] += hr.supply_count

    sorted_periods = sorted(monthly_agg.keys())
    historical_trends = [
        {
            "period": p,
            "demand": monthly_agg[p]["demand"],
            "supply": monthly_agg[p]["supply"],
        }
        for p in sorted_periods[-18:]
    ]

    # Simple projection series for dashboard forecast preview
    forecast_preview = []
    if historical_trends:
        last_d = historical_trends[-1]["demand"]
        first_d = historical_trends[0]["demand"]
        step_growth = (last_d - first_d) / max(1, len(historical_trends) - 1)
        for i in range(1, 7):
            proj = int(round(last_d + step_growth * i * 1.15))
            forecast_preview.append({
                "period": f"2027-{(i * 2):02d}",
                "predicted_demand": proj,
                "ci_lower": int(round(proj * 0.92)),
                "ci_upper": int(round(proj * 1.09)),
            })

    # Emerging Skills
    emerging_skills = [
        {
            "id": s.id,
            "name": s.name,
            "category": s.category,
            "sector": s.sector,
            "growth_velocity_pct": s.growth_velocity_pct,
            "nsqf_level": s.nsqf_level,
        }
        for s in db.query(Skill)
        .filter(Skill.is_emerging == True)
        .order_by(Skill.growth_velocity_pct.desc())
        .limit(8)
        .all()
    ]

    active_alerts = db.query(Alert).filter(Alert.is_resolved == False).count()
    training_capacity = db.query(func.sum(TrainingCentre.annual_capacity)).scalar() or 0
    total_courses = db.query(TrainingCourse).count()

    role_name = current_user.role.name if current_user and current_user.role else "guest"

    return {
        "kpis": {
            "total_job_opportunities": total_job_opportunities,
            "total_job_postings_records": len(jobs),
            "predicted_job_demand": total_predicted_demand,
            "available_skilled_workforce": total_available_workforce,
            "net_skill_shortage": net_shortage,
            "skill_shortage_index": shortage_index,
            "active_early_warnings": active_alerts,
            "annual_training_capacity": int(training_capacity),
            "active_training_courses": total_courses,
        },
        "emerging_skills": emerging_skills,
        "industry_demand": industry_demand,
        "state_intelligence": state_intelligence,
        "district_gaps": district_gaps,
        "historical_trends": historical_trends,
        "forecast_preview": forecast_preview,
        "role_context": role_name,
        "data_provenance_notice": "Metrics combine regional sample demonstration datasets & modelled forecasts unless explicitly marked Verified.",
    }
