"""SlotEase API - appointment booking SaaS for clinics and salons."""
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.exceptions import AppError
from app.routers import auth, owner, public

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Multi-tenant appointment booking: public booking pages + owner dashboard.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(AppError)
async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"error": exc.code, "message": exc.message})


@app.exception_handler(RequestValidationError)
async def validation_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    first = exc.errors()[0] if exc.errors() else {}
    field = ".".join(str(p) for p in first.get("loc", [])[1:])
    msg = first.get("msg", "Invalid input").removeprefix("Value error, ")
    return JSONResponse(
        status_code=422,
        content={"error": "VALIDATION_ERROR", "message": f"{field}: {msg}" if field else msg, "details": [{"loc": e.get("loc"), "msg": e.get("msg")} for e in exc.errors()]},
    )


app.include_router(auth.router)
app.include_router(public.router)
app.include_router(owner.router)


@app.get("/health", tags=["meta"])
def health() -> dict:
    return {"status": "ok"}
