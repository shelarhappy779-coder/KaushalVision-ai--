import json
from typing import Optional
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.ml.chatbot import ask_kaushal_assistant
from app.ml.ocr_engine import process_document_ocr
from app.models import AuditLog, DataSource, Forecast, JobPosting, OCRDocument, Role, User
from app.schemas import ChatRequest, OCRVerifyRequest, UserRoleUpdateRequest
from app.security import get_current_user, get_current_user_optional, log_audit, require_roles
from app.services.reports import REPORT_TYPES, generate_csv_report, generate_pdf_report

router = APIRouter(prefix="/api/tools", tags=["OCR, Assistant, Reports & Admin"])


# --- Document OCR ---
@router.post("/ocr/upload")
async def upload_and_extract_ocr(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    allowed_ext = (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff")
    fname = file.filename or "certificate.png"
    if not fname.lower().endswith(allowed_ext):
        raise HTTPException(
            status_code=400,
            detail="Unsupported image format. Please upload a PNG, JPG, WEBP, BMP, or TIFF certificate image.",
        )

    raw_bytes = await file.read()
    if len(raw_bytes) > 8 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File exceeds 8 MB upload limit.")

    res = process_document_ocr(raw_bytes, fname)
    doc = OCRDocument(
        filename=fname,
        uploaded_by=current_user.id if current_user else None,
        raw_text=res["raw_text"],
        candidate_name=res["candidate_name"],
        certificate_title=res["certificate_title"],
        institution=res["institution"],
        course_details=res["course_details"],
        extracted_skills_json=json.dumps(res["extracted_skills"]),
        ocr_engine=res["engine_used"],
        confidence=res["confidence"],
        verification_status="pending_human_review",
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    if current_user:
        log_audit(db, "OCR_UPLOAD", "ocr_documents", f"Processed document #{doc.id}: {fname}", current_user)

    return {"id": doc.id, **res}


@router.get("/ocr/history")
def list_ocr_documents(db: Session = Depends(get_db)):
    docs = db.query(OCRDocument).order_by(OCRDocument.id.desc()).limit(25).all()
    return [
        {
            "id": d.id,
            "filename": d.filename,
            "candidate_name": d.candidate_name,
            "certificate_title": d.certificate_title,
            "institution": d.institution,
            "course_details": d.course_details,
            "extracted_skills": json.loads(d.extracted_skills_json or "[]"),
            "raw_text": d.raw_text,
            "ocr_engine": d.ocr_engine,
            "confidence": d.confidence,
            "verification_status": d.verification_status,
            "reviewer_notes": d.reviewer_notes,
            "created_at": d.created_at.isoformat() if d.created_at else None,
        }
        for d in docs
    ]


@router.put("/ocr/{doc_id}/verify")
def verify_ocr_document(
    doc_id: int,
    payload: OCRVerifyRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    doc = db.query(OCRDocument).filter(OCRDocument.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="OCR document record not found.")

    if payload.candidate_name is not None:
        doc.candidate_name = payload.candidate_name
    if payload.certificate_title is not None:
        doc.certificate_title = payload.certificate_title
    if payload.institution is not None:
        doc.institution = payload.institution
    if payload.course_details is not None:
        doc.course_details = payload.course_details
    if payload.extracted_skills:
        doc.extracted_skills_json = json.dumps(payload.extracted_skills)

    doc.verification_status = payload.verification_status
    doc.reviewer_notes = payload.reviewer_notes or "Verified by human reviewer (document authenticity only; practical competency assessed separately)."
    doc.verified_by = current_user.id
    db.commit()
    log_audit(db, "OCR_HUMAN_VERIFY", "ocr_documents", f"Doc #{doc.id} status={doc.verification_status}", current_user)
    return {"id": doc.id, "verification_status": doc.verification_status, "message": "Human verification recorded."}


# --- Kaushal AI Assistant ---
@router.post("/assistant/chat")
async def chat_with_kaushal_ai(
    payload: ChatRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    result = await ask_kaushal_assistant(db, payload.message, payload.language)
    if current_user:
        log_audit(db, "AI_CHAT", "kaushal_assistant", f"Lang={result['language']} Query='{payload.message[:60]}'", current_user)
    return result


# --- Reports ---
@router.get("/reports/types")
def list_report_types():
    return [{"id": k, "title": v} for k, v in REPORT_TYPES.items()]


@router.get("/reports/download")
def download_report(
    report_type: str = Query(default="labour_market"),
    fmt: str = Query(default="pdf"),
    state: str = Query(default="All"),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    if report_type not in REPORT_TYPES:
        raise HTTPException(status_code=400, detail=f"Invalid report_type. Choose from: {', '.join(REPORT_TYPES.keys())}")

    if current_user:
        log_audit(db, "REPORT_EXPORT", "reports", f"Downloaded {report_type} ({fmt.upper()}) scope={state}", current_user)

    if fmt.lower() == "csv":
        content = generate_csv_report(db, report_type, state)
        return Response(
            content=content,
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="kaushalvision_{report_type}.csv"'},
        )
    elif fmt.lower() == "pdf":
        content = generate_pdf_report(db, report_type, state)
        return Response(
            content=content,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="kaushalvision_{report_type}.pdf"'},
        )
    else:
        raise HTTPException(status_code=400, detail="Unsupported format. Use 'pdf' or 'csv'.")


# --- Admin Panel ---
@router.get("/admin/overview")
def admin_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("super_admin")),
):
    users = db.query(User).options(joinedload(User.role)).order_by(User.id.asc()).all()
    roles = db.query(Role).all()
    sources = db.query(DataSource).all()
    logs = db.query(AuditLog).order_by(AuditLog.id.desc()).limit(40).all()
    forecasts = db.query(Forecast).order_by(Forecast.id.desc()).limit(15).all()
    total_jobs = db.query(JobPosting).count()
    ocr_count = db.query(OCRDocument).count()

    return {
        "users": [
            {
                "id": u.id,
                "email": u.email,
                "full_name": u.full_name,
                "role_name": u.role.name if u.role else "",
                "role_display_name": u.role.display_name if u.role else "",
                "organization": u.organization,
                "state": u.state,
                "district": u.district,
                "is_active": u.is_active,
                "last_login": u.last_login.isoformat() if u.last_login else None,
            }
            for u in users
        ],
        "roles": [
            {
                "id": r.id,
                "name": r.name,
                "display_name": r.display_name,
                "description": r.description,
                "permissions": json.loads(r.permissions_json or "[]"),
            }
            for r in roles
        ],
        "data_sources": [
            {
                "id": ds.id,
                "name": ds.name,
                "code": ds.code,
                "provider": ds.provider,
                "source_type": ds.source_type,
                "api_endpoint": ds.api_endpoint,
                "api_status": ds.api_status,
                "license_info": ds.license_info,
                "record_count": ds.record_count,
                "last_synced": ds.last_synced.isoformat() if ds.last_synced else None,
                "notes": ds.notes,
            }
            for ds in sources
        ],
        "model_monitoring": [
            {
                "id": f.id,
                "model_name": f.model_name,
                "industry": f.industry,
                "skill_name": f.skill_name,
                "horizon_years": f.horizon_years,
                "mae": f.mae,
                "rmse": f.rmse,
                "created_at": f.created_at.isoformat() if f.created_at else None,
            }
            for f in forecasts
        ],
        "audit_logs": [
            {
                "id": l.id,
                "user_email": l.user_email,
                "role_name": l.role_name,
                "action": l.action,
                "resource": l.resource,
                "details": l.details,
                "status": l.status,
                "created_at": l.created_at.isoformat() if l.created_at else None,
            }
            for l in logs
        ],
        "system_metrics": {
            "total_users": len(users),
            "total_job_records": total_jobs,
            "total_ocr_documents": ocr_count,
            "total_forecasts_logged": len(forecasts),
            "security_mode": "JWT HS256 + Bcrypt + Strict RBAC + Audit Trail Active",
        },
    }


@router.put("/admin/users/{user_id}")
def admin_update_user(
    user_id: int,
    payload: UserRoleUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("super_admin")),
):
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")

    if payload.role_name:
        role = db.query(Role).filter(Role.name == payload.role_name).first()
        if not role:
            raise HTTPException(status_code=400, detail="Invalid role name.")
        target.role_id = role.id
    if payload.is_active is not None:
        target.is_active = payload.is_active
    if payload.state:
        target.state = payload.state
    if payload.district:
        target.district = payload.district

    db.commit()
    log_audit(db, "ADMIN_USER_UPDATE", "users", f"Updated user #{target.id} ({target.email})", current_user)
    return {"message": "User updated successfully."}
