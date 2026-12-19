import json
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Role, User
from app.schemas import TokenResponse, UserLogin, UserOut, UserRegister
from app.security import (
    create_access_token,
    get_current_user,
    get_password_hash,
    log_audit,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _serialize_user(user: User) -> UserOut:
    perms = []
    if user.role and user.role.permissions_json:
        try:
            perms = json.loads(user.role.permissions_json)
        except Exception:
            perms = []
    return UserOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role_name=user.role.name if user.role else "student",
        role_display_name=user.role.display_name if user.role else "Student / Job Seeker",
        organization=user.organization,
        state=user.state,
        district=user.district,
        is_active=user.is_active,
        permissions=perms,
    )


@router.get("/roles")
def list_roles(db: Session = Depends(get_db)):
    roles = db.query(Role).all()
    return [
        {
            "id": r.id,
            "name": r.name,
            "display_name": r.display_name,
            "description": r.description,
            "permissions": json.loads(r.permissions_json or "[]"),
        }
        for r in roles
    ]


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="An account with this email already exists.")

    # Public self-registration disallows escalating directly to super_admin unless none exists
    requested_role = payload.role_name
    if requested_role == "super_admin":
        requested_role = "student"

    role = db.query(Role).filter(Role.name == requested_role).first()
    if not role:
        role = db.query(Role).filter(Role.name == "student").first()

    user = User(
        email=payload.email,
        full_name=payload.full_name,
        hashed_password=get_password_hash(payload.password),
        role_id=role.id,
        organization=payload.organization,
        state=payload.state,
        district=payload.district,
        is_active=True,
        last_login=datetime.now(timezone.utc),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    user = db.query(User).options(joinedload(User.role)).filter(User.id == user.id).first()

    log_audit(db, "USER_REGISTER", "users", f"Registered new {role.name} account: {user.email}", user)
    token = create_access_token({"sub": user.email, "role": role.name})
    return TokenResponse(access_token=token, user=_serialize_user(user))


@router.post("/login", response_model=TokenResponse)
def login(payload: UserLogin, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = (
        db.query(User)
        .options(joinedload(User.role))
        .filter(User.email == email)
        .first()
    )
    if not user or not verify_password(payload.password, user.hashed_password):
        log_audit(db, "LOGIN_FAILED", "auth", f"Failed login attempt for {email}", status_text="denied")
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is deactivated. Contact Super Admin.")

    user.last_login = datetime.now(timezone.utc)
    db.commit()
    log_audit(db, "USER_LOGIN", "auth", f"Authenticated as {user.role.name}", user)

    token = create_access_token({"sub": user.email, "role": user.role.name})
    return TokenResponse(access_token=token, user=_serialize_user(user))


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return _serialize_user(current_user)
