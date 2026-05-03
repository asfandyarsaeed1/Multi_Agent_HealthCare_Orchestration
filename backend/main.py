"""backend/main.py — FastAPI gateway for MedAgent.

Run: uv run uvicorn backend.main:app --reload --port 8000
Docs: http://localhost:8000/docs   (Swagger UI — click through every endpoint)

Routes:
  GET  /health                              → liveness
  POST /webhook                             → WhatsApp path; calls run_agent
  POST /api/patient/case                    → web form path; calls run_agent_form
  POST /api/doctor/login                    → email + password → JWT
  GET  /api/doctor/cases                    → list_doctor_cases (JWT required)
  POST /api/doctor/case/{case_id}/visit     → update_case_visit (JWT required)

JWT auth:
  Login returns `{token: <jwt>, doctor: {...}}`. Subsequent doctor calls send
  `Authorization: Bearer <jwt>`. Token is signed with HS256 + JWT_SECRET env.
  Token payload: {sub: <doctor_id>, email, exp}. Default expiry: 12 hours.
"""

from __future__ import annotations

import logging
import os
from datetime import datetime, timedelta, timezone

import jwt
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from medagent.runner import run_agent, run_agent_form
from medagent.tools.auth_doctor import auth_doctor
from medagent.tools.get_doctor import get_doctor
from medagent.tools.list_doctor_cases import list_doctor_cases
from medagent.tools.update_case_visit import update_case_visit

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)

JWT_SECRET = os.environ.get("JWT_SECRET")
if not JWT_SECRET:
    raise RuntimeError("JWT_SECRET not set in .env")
JWT_ALG = "HS256"
JWT_TTL_HOURS = 12

app = FastAPI(title="MedAgent API", version="3.0.0")

# CORS — explicit allowlist (cannot use `*` with credentials).
# Local dev defaults plus anything in ALLOWED_ORIGINS env (comma-separated).
# In production, set ALLOWED_ORIGINS=https://your-app.vercel.app on Render.
_DEFAULT_ORIGINS = ["http://127.0.0.1:3000", "http://localhost:3000"]
_extra = [o.strip() for o in os.environ.get("ALLOWED_ORIGINS", "").split(",") if o.strip()]
_ALLOWED_ORIGINS = _DEFAULT_ORIGINS + _extra
logger.info("CORS allowed origins: %s", _ALLOWED_ORIGINS)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

# ── auth helpers ─────────────────────────────────────────────────────────────

bearer_scheme = HTTPBearer(auto_error=False)


def _issue_token(doctor: dict) -> str:
    payload = {
        "sub":   doctor["doctor_id"],
        "email": doctor["email"],
        "name":  doctor["name"],
        "exp":   datetime.now(tz=timezone.utc) + timedelta(hours=JWT_TTL_HOURS),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALG)


def get_current_doctor(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict:
    """FastAPI dependency: parse Bearer token, verify, return {doctor_id, email, name}."""
    if creds is None or creds.scheme.lower() != "bearer":
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Bearer token required")
    try:
        payload = jwt.decode(creds.credentials, JWT_SECRET, algorithms=[JWT_ALG])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "token expired") from None
    except jwt.InvalidTokenError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid token") from None
    return {"doctor_id": payload["sub"], "email": payload["email"], "name": payload["name"]}


# ── request models ───────────────────────────────────────────────────────────


class PatientCaseRequest(BaseModel):
    name: str = Field(..., examples=["Asfandyar"])
    cnic: str = Field(..., examples=["35202-1234567-1"])
    phone: str = Field(..., examples=["+923129677783"])
    area: str = Field(..., examples=["F-7"])
    issue: str = Field(..., examples=["severe chest pain and shortness of breath"])


class DoctorLoginRequest(BaseModel):
    email: str = Field(..., examples=["ahmed.khan@medagent.test"])
    password: str = Field(..., examples=["demo1234"])


class VisitUpdateRequest(BaseModel):
    status_of_visit: str = Field(..., examples=["done"])  # in_progress | done | cancelled
    remarks: str = Field(..., examples=["Patient stable. ECG normal. Prescribed nitrate."])


class WebhookRequest(BaseModel):
    message: str
    phone: str


# ── routes ───────────────────────────────────────────────────────────────────


@app.get("/health")
def health() -> dict:
    return {"status": "MedAgent is running", "version": "3.0.0"}


@app.post("/webhook")
async def webhook(req: WebhookRequest) -> dict:
    """WhatsApp / unstructured-text path. Calls run_agent (intake_agent + triage_agent)."""
    try:
        return await run_agent(req.message, req.phone)
    except ValueError as e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(e)) from e


@app.post("/api/patient/case")
async def patient_case(req: PatientCaseRequest) -> dict:
    """Web dashboard path. Form fields are pre-structured, skips intake_agent (1 LLM call)."""
    try:
        return await run_agent_form(
            name=req.name, cnic=req.cnic, phone=req.phone,
            area=req.area, issue=req.issue,
        )
    except ValueError as e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(e)) from e


@app.post("/api/doctor/login")
async def doctor_login(req: DoctorLoginRequest) -> dict:
    """Email + password → JWT. Verified against argon2 hash in DB."""
    try:
        doctor = await auth_doctor(req.email, req.password)
    except ValueError as e:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, str(e)) from e
    return {"token": _issue_token(doctor), "doctor": doctor}


@app.get("/api/doctor/cases")
async def doctor_cases(current=Depends(get_current_doctor)) -> dict:
    """Cases assigned to the authenticated doctor. Pending first.
    Returns full doctor record (specialty, area, phone) — not just the JWT-stripped fields."""
    full_doctor = await get_doctor(current["doctor_id"])
    if full_doctor is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "doctor not found")
    cases = await list_doctor_cases(current["doctor_id"])
    return {"doctor": full_doctor, "cases": cases}


@app.post("/api/doctor/case/{case_id}/visit")
async def doctor_case_visit(
    case_id: str,
    req: VisitUpdateRequest,
    current=Depends(get_current_doctor),
) -> dict:
    """Doctor saves status_of_visit + remarks. SQL-level authz (only own cases)."""
    try:
        return await update_case_visit(
            case_id=case_id,
            doctor_id=current["doctor_id"],
            status_of_visit=req.status_of_visit,
            remarks=req.remarks,
        )
    except ValueError as e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(e)) from e
    except PermissionError as e:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(e)) from e
