import re

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.schemas.common import Phone

SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
RESERVED_SLUGS = {"login", "register", "dashboard", "api", "admin", "auth", "public", "docs", "health", "app"}


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60]


class RegisterRequest(BaseModel):
    business_name: str = Field(min_length=2, max_length=120)
    slug: str | None = Field(default=None, max_length=60)
    phone: Phone
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)

    @field_validator("slug")
    @classmethod
    def check_slug(cls, v: str | None) -> str | None:
        if v is None or v == "":
            return None
        v = v.strip().lower()
        if not SLUG_RE.match(v) or len(v) < 3:
            raise ValueError("Use 3+ lowercase letters, numbers and dashes, e.g. glow-salon")
        if v in RESERVED_SLUGS:
            raise ValueError("This link name is reserved")
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class BusinessOut(BaseModel):
    id: int
    name: str
    slug: str
    phone: str
    plan: str
    timezone: str

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    business: BusinessOut


class MeResponse(BaseModel):
    id: int
    email: str
    role: str
    business: BusinessOut


class BusinessUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    phone: Phone | None = None
