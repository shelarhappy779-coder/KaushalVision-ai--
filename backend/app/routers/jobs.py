import hashlib
import io
from typing import List, Optional
import pandas as pd
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.ml.nlp_extractor import nlp_extractor
from app.models import DataSource, HistoricalDemand, JobPosting, JobSkill, Location, Skill, User
from app.schemas import JobPostingCreate, JobPostingUpdate
from app.security import get_current_user_optional, log_audit, require_roles

router = APIRouter(prefix="/api/jobs", tags=["Labour Market & Data Management"])


def _compute_hash(title: str, company: str, district: str, industry: str) -> str:
    raw = f"{title.strip().lower()}|{company.strip().lower()}|{district.strip().lower()}|{industry.strip().lower()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _get_or_create_location(db: Session, state: str, district: str) -> Location:
    st = state.strip() or "Gujarat"
    dist = district.strip() or "Ahmedabad"
    loc = db.query(Location).filter(Location.state.ilike(st), Location.district.ilike(dist)).first()
    if loc:
        return loc
    # Fallback coordinates centered in India if a custom district is uploaded
    loc = Location(
        state=st,
        district=dist,
        region="India",
        latitude=22.5,
        longitude=74.5,
        is_featured=(st.lower() == "gujarat"),
        population_working_age=1000000,
        industrial_cluster="Regional Cluster",
    )
    db.add(loc)
    db.flush()
    return loc


def _attach_extracted_skills(db: Session, job: JobPosting):
    nlp_res = nlp_extractor.extract(f"{job.title}. {job.description}", db=db)
    for item in nlp_res["technical_skills"] + nlp_res["soft_skills"]:
        sk = db.query(Skill).filter(Skill.name == item["name"]).first()
        if not sk:
            sk = Skill(
                name=item["name"],
                category=item["category"],
                sector=item["sector"],
                is_emerging=False,
                growth_velocity_pct=15.0,
            )
            db.add(sk)
            db.flush()
        exists = db.query(JobSkill).filter(JobSkill.job_id == job.id, JobSkill.skill_id == sk.id).first()
        if not exists:
            db.add(JobSkill(job_id=job.id, skill_id=sk.id, confidence=item["confidence"], extraction_method="nlp"))


@router.get("/filters")
def get_filter_options(db: Session = Depends(get_db)):
    locs = db.query(Location).order_by(Location.is_featured.desc(), Location.state, Location.district).all()
    industries = [r[0] for r in db.query(JobPosting.industry).distinct().all() if r[0]]
    ws_inds = [r[0] for r in db.query(HistoricalDemand.industry).distinct().all() if r[0]]
    all_industries = sorted(set(industries + ws_inds))
    skills = [s.name for s in db.query(Skill).order_by(Skill.name).all()]
    states = sorted(set(l.state for l in locs))
    return {
        "states": states,
        "locations": [
            {"id": l.id, "state": l.state, "district": l.district, "is_featured": l.is_featured}
            for l in locs
        ],
        "industries": all_industries,
        "skills": skills,
    }


@router.get("")
def list_jobs(
    search: Optional[str] = Query(default=None),
    state: Optional[str] = Query(default=None),
    district: Optional[str] = Query(default=None),
    industry: Optional[str] = Query(default=None),
    source_type: Optional[str] = Query(default=None),
    limit: int = Query(default=100, le=500),
    db: Session = Depends(get_db),
):
    q = (
        db.query(JobPosting)
        .options(joinedload(JobPosting.location), joinedload(JobPosting.job_skills).joinedload(JobSkill.skill))
        .join(Location)
    )
    if state and state != "All":
        q = q.filter(Location.state == state)
    if district and district != "All":
        q = q.filter(Location.district == district)
    if industry and industry != "All":
        q = q.filter(JobPosting.industry == industry)
    if source_type and source_type != "All":
        q = q.filter(JobPosting.source_type == source_type)
    if search:
        like = f"%{search.strip()}%"
        q = q.filter(
            (JobPosting.title.ilike(like))
            | (JobPosting.company.ilike(like))
            | (JobPosting.description.ilike(like))
        )

    jobs = q.order_by(JobPosting.id.desc()).limit(limit).all()
    return [
        {
            "id": j.id,
            "title": j.title,
            "company": j.company,
            "industry": j.industry,
            "state": j.location.state if j.location else "",
            "district": j.location.district if j.location else "",
            "min_salary": j.min_salary,
            "max_salary": j.max_salary,
            "experience_min": j.experience_min,
            "experience_max": j.experience_max,
            "qualification": j.qualification,
            "description": j.description,
            "openings_count": j.openings_count,
            "source_type": j.source_type,
            "posted_year": j.posted_year,
            "posted_month": j.posted_month,
            "skills": [
                {"name": js.skill.name, "confidence": js.confidence, "is_verified": js.is_verified}
                for js in j.job_skills
                if js.skill
            ],
        }
        for j in jobs
    ]


@router.post("", status_code=201)
def create_job(
    payload: JobPostingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("super_admin", "gov_analyst", "employer")),
):
    if payload.max_salary < payload.min_salary:
        raise HTTPException(status_code=400, detail="Maximum salary cannot be less than minimum salary.")
    if payload.experience_max < payload.experience_min:
        raise HTTPException(status_code=400, detail="Max experience cannot be less than min experience.")

    loc = _get_or_create_location(db, payload.state, payload.district)
    chash = _compute_hash(payload.title, payload.company, loc.district, payload.industry)
    dup = db.query(JobPosting).filter(JobPosting.content_hash == chash).first()
    if dup:
        raise HTTPException(
            status_code=409,
            detail=f"Duplicate record detected (matches existing job ID #{dup.id}: {dup.title} at {dup.company}).",
        )

    jp = JobPosting(
        title=payload.title.strip(),
        company=payload.company.strip(),
        industry=payload.industry.strip(),
        location_id=loc.id,
        min_salary=payload.min_salary,
        max_salary=payload.max_salary,
        experience_min=payload.experience_min,
        experience_max=payload.experience_max,
        qualification=payload.qualification.strip(),
        description=payload.description.strip(),
        openings_count=payload.openings_count,
        source_type=payload.source_type,
        content_hash=chash,
        created_by=current_user.id,
    )
    db.add(jp)
    db.flush()
    _attach_extracted_skills(db, jp)
    db.commit()
    db.refresh(jp)
    log_audit(db, "JOB_CREATE", "job_postings", f"Created job #{jp.id}: {jp.title}", current_user)
    return {"id": jp.id, "message": "Job posting validated, deduplicated, and stored with NLP skills."}


@router.put("/{job_id}")
def update_job(
    job_id: int,
    payload: JobPostingUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("super_admin", "gov_analyst", "employer")),
):
    jp = db.query(JobPosting).filter(JobPosting.id == job_id).first()
    if not jp:
        raise HTTPException(status_code=404, detail="Job posting not found.")

    if payload.state or payload.district:
        cur_loc = db.query(Location).filter(Location.id == jp.location_id).first()
        loc = _get_or_create_location(
            db,
            payload.state or (cur_loc.state if cur_loc else "Gujarat"),
            payload.district or (cur_loc.district if cur_loc else "Ahmedabad"),
        )
        jp.location_id = loc.id

    for field in ["title", "company", "industry", "min_salary", "max_salary", "experience_min", "experience_max", "qualification", "description", "openings_count"]:
        val = getattr(payload, field)
        if val is not None:
            setattr(jp, field, val.strip() if isinstance(val, str) else val)

    db.commit()
    log_audit(db, "JOB_UPDATE", "job_postings", f"Updated job #{jp.id}: {jp.title}", current_user)
    return {"id": jp.id, "message": "Job posting updated successfully."}


@router.delete("/{job_id}")
def delete_job(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("super_admin", "gov_analyst", "employer")),
):
    jp = db.query(JobPosting).filter(JobPosting.id == job_id).first()
    if not jp:
        raise HTTPException(status_code=404, detail="Job posting not found.")
    title = jp.title
    db.delete(jp)
    db.commit()
    log_audit(db, "JOB_DELETE", "job_postings", f"Deleted job #{job_id}: {title}", current_user)
    return {"message": f"Deleted job posting #{job_id}."}


@router.post("/upload")
async def upload_jobs_file(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("super_admin", "gov_analyst", "employer")),
):
    """Upload CSV or Excel (.xlsx/.xls) job dataset with cleaning, validation, and duplicate detection."""
    filename = (file.filename or "").lower()
    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    try:
        if filename.endswith(".csv"):
            df = pd.read_csv(io.BytesIO(raw_bytes))
        elif filename.endswith(".xlsx") or filename.endswith(".xls"):
            df = pd.read_excel(io.BytesIO(raw_bytes))
        else:
            raise HTTPException(status_code=400, detail="Unsupported file format. Upload .csv or .xlsx.")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not parse file: {exc}")

    # Normalize column headers
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    required_cols = {"job_title", "industry", "description"}
    # Also allow 'title' alias for 'job_title'
    if "title" in df.columns and "job_title" not in df.columns:
        df["job_title"] = df["title"]

    missing = required_cols - set(df.columns)
    if missing:
        raise HTTPException(
            status_code=400,
            detail=f"Missing required columns: {', '.join(sorted(missing))}. Required: job_title, industry, description (optional: company, state, district, location, min_salary, max_salary, experience, qualification, openings).",
        )

    inserted = 0
    duplicates_skipped = 0
    invalid_rows: List[str] = []
    cleaned_fields = 0

    for idx, row in df.iterrows():
        title = str(row.get("job_title") or "").strip()
        industry = str(row.get("industry") or "").strip()
        desc = str(row.get("description") or "").strip()

        if not title or title == "nan" or not industry or industry == "nan" or len(desc) < 5 or desc == "nan":
            invalid_rows.append(f"Row {idx + 2}: missing job_title, industry, or valid description")
            continue

        # Clean whitespace & location parsing
        company = str(row.get("company") or "Imported Employer").strip()
        if company == "nan" or not company:
            company = "Imported Employer"
            cleaned_fields += 1

        state = str(row.get("state") or "Gujarat").strip()
        district = str(row.get("district") or "").strip()
        if (not district or district == "nan") and "location" in df.columns:
            loc_str = str(row.get("location") or "").strip()
            if "," in loc_str:
                parts = [p.strip() for p in loc_str.split(",")]
                district, state = parts[0], parts[1]
            elif loc_str and loc_str != "nan":
                district = loc_str
        if not district or district == "nan":
            district = "Ahmedabad"
            cleaned_fields += 1
        if not state or state == "nan":
            state = "Gujarat"
            cleaned_fields += 1

        try:
            min_sal = max(0, int(float(row.get("min_salary", 20000) or 20000)))
        except Exception:
            min_sal = 20000
            cleaned_fields += 1
        try:
            max_sal = max(min_sal, int(float(row.get("max_salary", max(min_sal, 38000)) or max(min_sal, 38000))))
        except Exception:
            max_sal = max(min_sal, 38000)
            cleaned_fields += 1

        try:
            exp_val = float(row.get("experience", row.get("experience_min", 1)) or 1)
        except Exception:
            exp_val = 1.0
            cleaned_fields += 1

        qual = str(row.get("qualification") or "ITI / Diploma").strip()
        if qual == "nan" or not qual:
            qual = "ITI / Diploma"
        try:
            openings = max(1, int(float(row.get("openings", row.get("openings_count", 5)) or 5)))
        except Exception:
            openings = 5

        chash = _compute_hash(title, company, district, industry)
        if db.query(JobPosting).filter(JobPosting.content_hash == chash).first():
            duplicates_skipped += 1
            continue

        loc = _get_or_create_location(db, state, district)
        jp = JobPosting(
            title=title,
            company=company,
            industry=industry,
            location_id=loc.id,
            min_salary=min_sal,
            max_salary=max_sal,
            experience_min=exp_val,
            experience_max=exp_val + 2.0,
            qualification=qual,
            description=desc,
            openings_count=openings,
            source_type="imported",
            content_hash=chash,
            created_by=current_user.id,
        )
        db.add(jp)
        db.flush()
        _attach_extracted_skills(db, jp)
        inserted += 1

    db.commit()
    log_audit(
        db,
        "DATASET_UPLOAD",
        "job_postings",
        f"Uploaded {file.filename}: inserted={inserted}, duplicates={duplicates_skipped}, invalid={len(invalid_rows)}",
        current_user,
    )
    return {
        "filename": file.filename,
        "total_rows": len(df),
        "inserted": inserted,
        "duplicates_skipped": duplicates_skipped,
        "cleaned_fields_normalized": cleaned_fields,
        "invalid_count": len(invalid_rows),
        "invalid_rows": invalid_rows[:15],
    }


@router.get("/historical-series")
def get_historical_series(
    state: Optional[str] = Query(default="Gujarat"),
    industry: Optional[str] = Query(default="All"),
    db: Session = Depends(get_db),
):
    q = db.query(HistoricalDemand, Location).join(Location)
    if state and state != "All":
        q = q.filter(Location.state == state)
    if industry and industry != "All":
        q = q.filter(HistoricalDemand.industry == industry)
    rows = q.order_by(HistoricalDemand.period_date.asc()).limit(300).all()
    return [
        {
            "id": h.id,
            "period_date": h.period_date,
            "state": loc.state,
            "district": loc.district,
            "industry": h.industry,
            "skill_name": h.skill_name,
            "demand_count": h.demand_count,
            "supply_count": h.supply_count,
            "avg_salary": h.avg_salary,
            "provenance": h.provenance,
        }
        for h, loc in rows
    ]
