"""Auth dependency: resolves the logged-in user. Every owner query is scoped by user.business_id."""
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.auth.security import decode_token
from app.database import get_db
from app.exceptions import AppError
from app.models import User

bearer = HTTPBearer(auto_error=False)


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    if creds is None:
        raise AppError(401, "UNAUTHORIZED", "Login required")
    payload = decode_token(creds.credentials)
    if not payload or payload.get("type") != "access":
        raise AppError(401, "UNAUTHORIZED", "Invalid or expired token")
    user = db.get(User, int(payload["sub"]))
    if user is None:
        raise AppError(401, "UNAUTHORIZED", "User not found")
    return user
