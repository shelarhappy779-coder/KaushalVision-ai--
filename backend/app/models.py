from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class Role(Base):
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True, nullable=False, index=True)
    display_name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    permissions_json = Column(Text, default="[]")
    created_at = Column(DateTime(timezone=True), default=utcnow)

    users = relationship("User", back_populates="role")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(180), unique=True, nullable=False, index=True)
    full_name = Column(String(150), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role_id = Column(Integer, ForeignKey("roles.id"), nullable=False)
    organization = Column(String(180), nullable=True)
    state = Column(String(100), default="Gujarat")
    district = Column(String(100), default="Ahmedabad")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    last_login = Column(DateTime(timezone=True), nullable=True)

    role = relationship("Role", back_populates="users")
    audit_logs = relationship("AuditLog", back_populates="user")


class Location(Base):
    __tablename__ = "locations"
    __table_args__ = (UniqueConstraint("state", "district", name="uq_state_district"),)

    id = Column(Integer, primary_key=True, index=True)
    state = Column(String(100), nullable=False, index=True)
    district = Column(String(100), nullable=False, index=True)
    region = Column(String(60), default="West")
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    is_featured = Column(Boolean, default=False)
    population_working_age = Column(Integer, default=0)
    industrial_cluster = Column(String(200), nullable=True)

    job_postings = relationship("JobPosting", back_populates="location")
    workforce_supplies = relationship("WorkforceSupply", back_populates="location")
    training_courses = relationship("TrainingCourse", back_populates="location")
    training_centres = relationship("TrainingCentre", back_populates="location")
    alerts = relationship("Alert", back_populates="location")


class Skill(Base):
    __tablename__ = "skills"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), unique=True, nullable=False, index=True)
    category = Column(String(80), nullable=False, index=True)  # Technical, Soft, Green, Digital, Manufacturing, Safety
    sector = Column(String(100), nullable=False, index=True)
    is_emerging = Column(Boolean, default=False)
    growth_velocity_pct = Column(Float, default=0.0)
    nsqf_level = Column(Integer, default=4)
    aliases_json = Column(Text, default="[]")
    description = Column(Text, nullable=True)

    job_skills = relationship("JobSkill", back_populates="skill", cascade="all, delete-orphan")


class DataSource(Base):
    __tablename__ = "data_sources"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), unique=True, nullable=False)
    code = Column(String(50), unique=True, nullable=False)
    provider = Column(String(150), nullable=False)
    source_type = Column(String(50), nullable=False)  # verified, imported, sample
    api_endpoint = Column(String(300), nullable=True)
    api_status = Column(String(60), default="Requires Institutional Credentials")
    license_info = Column(String(250), nullable=False)
    record_count = Column(Integer, default=0)
    last_synced = Column(DateTime(timezone=True), default=utcnow)
    notes = Column(Text, nullable=True)


class JobPosting(Base):
    __tablename__ = "job_postings"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(180), nullable=False, index=True)
    company = Column(String(180), default="Regional Employer")
    industry = Column(String(120), nullable=False, index=True)
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=False, index=True)
    min_salary = Column(Integer, default=15000)
    max_salary = Column(Integer, default=35000)
    experience_min = Column(Float, default=0.0)
    experience_max = Column(Float, default=3.0)
    qualification = Column(String(150), default="ITI / Diploma")
    description = Column(Text, nullable=False)
    openings_count = Column(Integer, default=1)
    source_type = Column(String(40), default="sample")  # verified, imported, sample
    data_source_id = Column(Integer, ForeignKey("data_sources.id"), nullable=True)
    content_hash = Column(String(64), index=True, nullable=True)
    posted_year = Column(Integer, default=2026)
    posted_month = Column(Integer, default=11)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    location = relationship("Location", back_populates="job_postings")
    job_skills = relationship("JobSkill", back_populates="job_posting", cascade="all, delete-orphan")


class JobSkill(Base):
    __tablename__ = "job_skills"
    __table_args__ = (UniqueConstraint("job_id", "skill_id", name="uq_job_skill"),)

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("job_postings.id", ondelete="CASCADE"), nullable=False)
    skill_id = Column(Integer, ForeignKey("skills.id", ondelete="CASCADE"), nullable=False)
    confidence = Column(Float, default=0.85)
    extraction_method = Column(String(50), default="nlp")  # nlp, manual, verified
    is_verified = Column(Boolean, default=False)

    job_posting = relationship("JobPosting", back_populates="job_skills")
    skill = relationship("Skill", back_populates="job_skills")


class WorkforceSupply(Base):
    __tablename__ = "workforce_supply"

    id = Column(Integer, primary_key=True, index=True)
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=False, index=True)
    industry = Column(String(120), nullable=False, index=True)
    job_role = Column(String(150), nullable=False)
    skill_id = Column(Integer, ForeignKey("skills.id"), nullable=True)
    skill_category = Column(String(80), nullable=False)
    predicted_demand = Column(Integer, nullable=False)
    available_supply = Column(Integer, nullable=False)
    year = Column(Integer, default=2026)
    provenance = Column(String(50), default="sample")
    data_source_id = Column(Integer, ForeignKey("data_sources.id"), nullable=True)
    updated_at = Column(DateTime(timezone=True), default=utcnow)

    location = relationship("Location", back_populates="workforce_supplies")
    skill = relationship("Skill")


class HistoricalDemand(Base):
    __tablename__ = "historical_demand"

    id = Column(Integer, primary_key=True, index=True)
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=False, index=True)
    industry = Column(String(120), nullable=False, index=True)
    skill_name = Column(String(120), nullable=False, index=True)
    period_date = Column(String(20), nullable=False, index=True)  # YYYY-MM
    demand_count = Column(Integer, nullable=False)
    supply_count = Column(Integer, nullable=False)
    avg_salary = Column(Integer, default=25000)
    provenance = Column(String(40), default="sample")

    location = relationship("Location")


class Forecast(Base):
    __tablename__ = "forecasts"

    id = Column(Integer, primary_key=True, index=True)
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=False, index=True)
    industry = Column(String(120), nullable=False)
    skill_name = Column(String(120), nullable=False)
    horizon_years = Column(Integer, nullable=False)
    model_name = Column(String(60), nullable=False)
    current_demand = Column(Integer, nullable=False)
    predicted_demand = Column(Integer, nullable=False)
    growth_pct = Column(Float, nullable=False)
    mae = Column(Float, nullable=False)
    rmse = Column(Float, nullable=False)
    ci_lower = Column(Integer, nullable=True)
    ci_upper = Column(Integer, nullable=True)
    explanation_json = Column(Text, nullable=False)
    provenance = Column(String(60), default="simulated_ai_prediction")
    created_at = Column(DateTime(timezone=True), default=utcnow)

    location = relationship("Location")


class TrainingCourse(Base):
    __tablename__ = "training_courses"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    sector = Column(String(120), nullable=False, index=True)
    skills_covered_json = Column(Text, nullable=False)
    duration_weeks = Column(Integer, default=12)
    nsqf_level = Column(Integer, default=4)
    batch_capacity = Column(Integer, default=120)
    enrolled_count = Column(Integer, default=90)
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=False, index=True)
    priority_level = Column(String(30), default="High")  # Critical, High, Medium
    provider_type = Column(String(80), default="ITI / Skill India Partner")
    placement_rate_pct = Column(Float, default=74.0)

    location = relationship("Location", back_populates="training_courses")


class TrainingCentre(Base):
    __tablename__ = "training_centres"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=False, index=True)
    sector_focus = Column(String(120), nullable=False)
    institute_type = Column(String(80), default="Government ITI")
    active_courses_count = Column(Integer, default=5)
    annual_capacity = Column(Integer, default=500)
    current_enrollment = Column(Integer, default=430)
    needs_expansion = Column(Boolean, default=False)

    location = relationship("Location", back_populates="training_centres")


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    alert_type = Column(String(80), nullable=False)  # Critical Shortage, Rapid Skill Growth, Emerging Industry, Regional Mismatch
    severity = Column(String(30), nullable=False, index=True)  # Critical, High, Moderate
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=True)
    region_label = Column(String(120), nullable=False)
    skill_category = Column(String(100), nullable=False)
    skill_name = Column(String(120), nullable=False)
    trend_data_json = Column(Text, default="[]")
    recommended_action = Column(Text, nullable=False)
    is_resolved = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    location = relationship("Location", back_populates="alerts")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    user_email = Column(String(180), nullable=True)
    role_name = Column(String(50), nullable=True)
    action = Column(String(100), nullable=False, index=True)
    resource = Column(String(120), nullable=False)
    details = Column(Text, nullable=True)
    status = Column(String(30), default="success")
    created_at = Column(DateTime(timezone=True), default=utcnow)

    user = relationship("User", back_populates="audit_logs")


class OCRDocument(Base):
    __tablename__ = "ocr_documents"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    uploaded_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    raw_text = Column(Text, nullable=False)
    candidate_name = Column(String(150), nullable=True)
    certificate_title = Column(String(200), nullable=True)
    institution = Column(String(200), nullable=True)
    course_details = Column(Text, nullable=True)
    extracted_skills_json = Column(Text, default="[]")
    ocr_engine = Column(String(80), default="OpenCV + RapidOCR")
    confidence = Column(Float, default=0.0)
    verification_status = Column(String(40), default="pending_human_review")  # pending_human_review, verified, flagged
    reviewer_notes = Column(Text, nullable=True)
    verified_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
