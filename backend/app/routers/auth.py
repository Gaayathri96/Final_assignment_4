"""Owner sign-up and login. Registering creates the business (tenant) and its owner user."""
from datetime import time

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.auth.security import create_access_token, hash_password, verify_password
from app.database import get_db
from app.exceptions import AppError
from app.models import Business, User, WorkingHours
from app.schemas.auth import (
    RESERVED_SLUGS,
    BusinessOut,
    BusinessUpdate,
    LoginRequest,
    MeResponse,
    RegisterRequest,
    TokenResponse,
    slugify,
)
from app.config import settings

router = APIRouter(tags=["auth"])


def _unique_slug(db: Session, wanted: str) -> str:
    base = wanted if len(wanted) >= 3 and wanted not in RESERVED_SLUGS else f"{wanted}-studio".strip("-")
    slug, n = base, 2
    while db.scalars(select(Business.id).where(Business.slug == slug)).first() is not None:
        slug, n = f"{base}-{n}", n + 1
    return slug


@router.post("/auth/register", response_model=TokenResponse, status_code=201)
def register(req: RegisterRequest, db: Session = Depends(get_db)) -> TokenResponse:
    email = req.email.lower()
    if db.scalars(select(User.id).where(User.email == email)).first() is not None:
        raise AppError(409, "EMAIL_EXISTS", "An account with this email already exists")
    if req.slug and db.scalars(select(Business.id).where(Business.slug == req.slug)).first() is not None:
        raise AppError(409, "SLUG_TAKEN", "This booking link is already taken, try another")

    business = Business(
        name=req.business_name.strip(),
        slug=req.slug or _unique_slug(db, slugify(req.business_name)),
        phone=req.phone,
        plan="basic",
        timezone=settings.DEFAULT_TIMEZONE,
    )
    db.add(business)
    db.flush()
    db.add(User(business_id=business.id, email=email, password_hash=hash_password(req.password), role="owner"))
    # sensible default: Mon-Sat 10:00-19:00, editable from the dashboard
    for wd in range(6):
        db.add(WorkingHours(business_id=business.id, weekday=wd, open_time=time(10), close_time=time(19)))
    db.commit()
    user = db.scalars(select(User).where(User.email == email)).one()
    return TokenResponse(
        access_token=create_access_token(user.id, business.id), business=BusinessOut.model_validate(business)
    )


@router.post("/auth/login", response_model=TokenResponse)
def login(req: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    user = db.scalars(select(User).where(User.email == req.email.lower())).first()
    if user is None or not verify_password(req.password, user.password_hash):
        raise AppError(401, "INVALID_CREDENTIALS", "Wrong email or password")
    return TokenResponse(
        access_token=create_access_token(user.id, user.business_id),
        business=BusinessOut.model_validate(user.business),
    )


@router.get("/auth/me", response_model=MeResponse)
def me(user: User = Depends(get_current_user)) -> MeResponse:
    return MeResponse(id=user.id, email=user.email, role=user.role, business=BusinessOut.model_validate(user.business))


@router.patch("/business", response_model=BusinessOut)
def update_business(
    req: BusinessUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> Business:
    business = db.get(Business, user.business_id)
    if req.name is not None:
        business.name = req.name.strip()
    if req.phone is not None:
        business.phone = req.phone
    db.commit()
    return business
