from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator


class UserRegister(BaseModel):
    email: str = Field(..., min_length=5, max_length=180)
    full_name: str = Field(..., min_length=2, max_length=150)
    password: str = Field(..., min_length=6, max_length=128)
    role_name: str = Field(default="student")
    organization: Optional[str] = None
    state: str = Field(default="Gujarat")
    district: str = Field(default="Ahmedabad")

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        if "@" not in v or "." not in v:
            raise ValueError("Please enter a valid email address")
        return v.strip().lower()


class UserLogin(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    role_name: str
    role_display_name: str
    organization: Optional[str]
    state: str
    district: str
    is_active: bool
    permissions: List[str] = []


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class JobPostingCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=180)
    company: str = Field(default="Regional Employer", max_length=180)
    industry: str = Field(..., min_length=2, max_length=120)
    state: str = Field(default="Gujarat")
    district: str = Field(default="Ahmedabad")
    min_salary: int = Field(default=18000, ge=0)
    max_salary: int = Field(default=38000, ge=0)
    experience_min: float = Field(default=0.0, ge=0)
    experience_max: float = Field(default=3.0, ge=0)
    qualification: str = Field(default="ITI / Diploma")
    description: str = Field(..., min_length=10)
    openings_count: int = Field(default=1, ge=1)
    source_type: str = Field(default="imported")


class JobPostingUpdate(BaseModel):
    title: Optional[str] = None
    company: Optional[str] = None
    industry: Optional[str] = None
    state: Optional[str] = None
    district: Optional[str] = None
    min_salary: Optional[int] = Field(default=None, ge=0)
    max_salary: Optional[int] = Field(default=None, ge=0)
    experience_min: Optional[float] = Field(default=None, ge=0)
    experience_max: Optional[float] = Field(default=None, ge=0)
    qualification: Optional[str] = None
    description: Optional[str] = None
    openings_count: Optional[int] = Field(default=None, ge=1)


class NLPExtractRequest(BaseModel):
    text: str = Field(..., min_length=8)
    job_id: Optional[int] = None


class NLPManualCorrectionRequest(BaseModel):
    job_id: Optional[int] = None
    text: Optional[str] = None
    technical_skills: List[str] = []
    soft_skills: List[str] = []
    qualifications: List[str] = []
    job_roles: List[str] = []
    industry_sectors: List[str] = []


class ForecastRequest(BaseModel):
    state: str = Field(default="Gujarat")
    district: str = Field(default="All")
    industry: str = Field(default="Renewable Energy")
    skill_name: str = Field(default="Solar Installation")
    horizon_years: int = Field(default=3)

    @field_validator("horizon_years")
    @classmethod
    def check_horizon(cls, v: int) -> int:
        if v not in (1, 3, 5):
            raise ValueError("Horizon must be 1, 3, or 5 years")
        return v


class SkillGapCalculateRequest(BaseModel):
    predicted_demand: int = Field(..., ge=0)
    estimated_supply: int = Field(..., ge=0)
    region: str = "Gujarat - Ahmedabad"
    skill_or_role: str = "Solar Installation Technician"


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1500)
    language: str = Field(default="auto")  # auto, en, hi, gu


class OCRVerifyRequest(BaseModel):
    candidate_name: Optional[str] = None
    certificate_title: Optional[str] = None
    institution: Optional[str] = None
    course_details: Optional[str] = None
    extracted_skills: List[str] = []
    verification_status: str = Field(default="verified")
    reviewer_notes: Optional[str] = None


class UserRoleUpdateRequest(BaseModel):
    role_name: Optional[str] = None
    is_active: Optional[bool] = None
    state: Optional[str] = None
    district: Optional[str] = None
