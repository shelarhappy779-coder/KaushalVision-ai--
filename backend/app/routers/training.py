import json
from collections import defaultdict
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Location, Skill, TrainingCentre, TrainingCourse, WorkforceSupply

router = APIRouter(prefix="/api/training", tags=["Training & Capacity Optimizer"])


@router.get("/recommendations")
def get_training_recommendations(
    state: Optional[str] = Query(default="All"),
    district: Optional[str] = Query(default="All"),
    sector: Optional[str] = Query(default="All"),
    db: Session = Depends(get_db),
):
    q = db.query(TrainingCourse, Location).join(Location)
    if state and state != "All":
        q = q.filter(Location.state == state)
    if district and district != "All":
        q = q.filter(Location.district == district)
    if sector and sector != "All":
        q = q.filter(TrainingCourse.sector == sector)
    courses = q.all()

    # Map location+sector skill gaps to enrich recommendation explanations
    ws_rows = db.query(WorkforceSupply, Location, Skill).join(Location).outerjoin(Skill).all()
    loc_sector_gap = defaultdict(int)
    for ws, loc, _ in ws_rows:
        loc_sector_gap[(loc.id, ws.industry)] += max(0, ws.predicted_demand - ws.available_supply)

    recommendations = []
    for c, loc in courses:
        skills_cov = json.loads(c.skills_covered_json or "[]")
        gap_volume = loc_sector_gap.get((loc.id, c.sector), 400)
        seat_deficit = max(0, gap_volume - c.batch_capacity)
        utilization = round((c.enrolled_count / max(1, c.batch_capacity)) * 100.0, 1)

        explanation = (
            f"Recommended in {loc.district}, {loc.state} due to a projected {c.sector} skill gap of "
            f"{gap_volume:,} roles while current batch capacity is {c.batch_capacity:,} seats "
            f"({utilization}% utilized, {c.placement_rate_pct:.0f}% historical placement)."
        )
        recommendations.append({
            "id": c.id,
            "recommended_course": c.title,
            "sector": c.sector,
            "required_skills": skills_cov,
            "target_state": loc.state,
            "target_district": loc.district,
            "duration_weeks": c.duration_weeks,
            "nsqf_level": c.nsqf_level,
            "training_capacity": c.batch_capacity,
            "current_enrolled": c.enrolled_count,
            "utilization_pct": utilization,
            "district_skill_gap": gap_volume,
            "additional_seats_needed": seat_deficit,
            "priority_level": c.priority_level,
            "provider_type": c.provider_type,
            "placement_rate_pct": c.placement_rate_pct,
            "explanation": explanation,
        })

    priority_order = {"Critical": 0, "High": 1, "Medium": 2}
    recommendations.sort(key=lambda x: (priority_order.get(x["priority_level"], 3), -x["district_skill_gap"]))
    return {"recommendations": recommendations}


@router.get("/capacity-optimizer")
def get_capacity_optimizer(
    state: Optional[str] = Query(default="All"),
    db: Session = Depends(get_db),
):
    loc_q = db.query(Location)
    if state and state != "All":
        loc_q = loc_q.filter(Location.state == state)
    locations = loc_q.all()

    district_plans = []
    courses_to_introduce = []
    courses_to_expand = []

    for loc in locations:
        ws_rows = db.query(WorkforceSupply, Skill).outerjoin(Skill).filter(WorkforceSupply.location_id == loc.id).all()
        if not ws_rows:
            continue
        centres = db.query(TrainingCentre).filter(TrainingCentre.location_id == loc.id).all()
        courses = db.query(TrainingCourse).filter(TrainingCourse.location_id == loc.id).all()

        total_demand = sum(w.predicted_demand for w, _ in ws_rows)
        total_supply = sum(w.available_supply for w, _ in ws_rows)
        total_shortage = max(0, total_demand - total_supply)
        total_cap = sum(ct.annual_capacity for ct in centres)
        total_enr = sum(ct.current_enrollment for ct in centres)
        utilization = round((total_enr / max(1, total_cap)) * 100.0, 1) if total_cap else 0.0

        trainee_req = total_shortage
        new_centres_needed = max(0, round((trainee_req - max(0, total_cap - total_enr)) / 800))

        # Check gaps without matching courses -> Courses to Introduce
        covered_sectors = {c.sector for c in courses}
        for w, sk in ws_rows:
            gap = w.predicted_demand - w.available_supply
            if gap > 500 and w.industry not in covered_sectors:
                courses_to_introduce.append({
                    "district": loc.district,
                    "state": loc.state,
                    "proposed_course": f"NSQF Certified {sk.name if sk else w.job_role} Bootcamp",
                    "sector": w.industry,
                    "estimated_trainee_requirement": gap,
                    "priority": "Critical" if gap > 1500 else "High",
                })
                covered_sectors.add(w.industry)

        for c in courses:
            util_c = (c.enrolled_count / max(1, c.batch_capacity)) * 100.0
            if util_c >= 82.0 or c.priority_level == "Critical":
                courses_to_expand.append({
                    "district": loc.district,
                    "state": loc.state,
                    "course_title": c.title,
                    "sector": c.sector,
                    "current_capacity": c.batch_capacity,
                    "recommended_capacity": int(round(c.batch_capacity * 1.65)),
                    "utilization_pct": round(util_c, 1),
                    "priority": c.priority_level,
                })

        if total_shortage > 0 or centres:
            priority_sectors = sorted(
                {w.industry for w, _ in ws_rows if (w.predicted_demand - w.available_supply) > 0}
            )
            district_plans.append({
                "state": loc.state,
                "district": loc.district,
                "is_featured": loc.is_featured,
                "centres_count": len(centres),
                "current_annual_capacity": total_cap,
                "utilization_pct": utilization,
                "estimated_trainee_requirement": trainee_req,
                "recommended_new_centres": new_centres_needed,
                "priority_sectors": priority_sectors,
                "action_status": "New Centres & Expansion Needed" if new_centres_needed >= 2 else ("Expand Existing Batches" if trainee_req > 500 else "Balanced"),
            })

    district_plans.sort(key=lambda x: x["estimated_trainee_requirement"], reverse=True)
    return {
        "summary": {
            "total_districts_analyzed": len(district_plans),
            "total_new_centres_recommended": sum(d["recommended_new_centres"] for d in district_plans),
            "courses_to_introduce_count": len(courses_to_introduce),
            "courses_to_expand_count": len(courses_to_expand),
        },
        "district_capacity_plans": district_plans,
        "courses_to_introduce": courses_to_introduce,
        "courses_to_expand": courses_to_expand,
    }
