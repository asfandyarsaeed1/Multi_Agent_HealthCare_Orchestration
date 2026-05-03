"""Exhaustive API test — Swagger-equivalent, prints full JSON responses.

Run while backend is up:
    uv run uvicorn backend.main:app --port 8000   # in another terminal
    uv run python -m backend._test_api
"""

from __future__ import annotations

import asyncio
import json
import os
import sys

import httpx
from dotenv import find_dotenv, load_dotenv

load_dotenv(find_dotenv())
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = "http://localhost:8000"


def section(title: str) -> None:
    print("\n" + "=" * 75)
    print(title)
    print("=" * 75)


def show(label: str, status: int, body) -> None:
    snippet = json.dumps(body, indent=2, default=str)
    if len(snippet) > 1500:
        snippet = snippet[:1500] + "\n  ...(truncated)"
    print(f"  [{label}] HTTP {status}")
    for line in snippet.splitlines():
        print(f"    {line}")


async def main() -> None:
    async with httpx.AsyncClient(timeout=60.0) as c:

        # ── 1. health ────────────────────────────────────────────────────
        section("1. GET /health")
        r = await c.get(f"{BASE}/health")
        show("health", r.status_code, r.json())

        # ── 2. login each of the 5 doctors ──────────────────────────────
        section("2. POST /api/doctor/login (all 5 doctors)")
        emails = [
            "ahmed.khan@medagent.test",
            "sara.malik@medagent.test",
            "bilal.ahmed@medagent.test",
            "ayesha.riaz@medagent.test",
            "imran.yusuf@medagent.test",
        ]
        tokens: dict[str, str] = {}
        for email in emails:
            r = await c.post(
                f"{BASE}/api/doctor/login",
                json={"email": email, "password": "demo1234"},
            )
            body = r.json()
            tokens[email] = body.get("token", "")
            short = {
                "doctor": body.get("doctor"),
                "token_prefix": (body.get("token") or "")[:30] + "...",
            }
            show(email, r.status_code, short)

        # ── 3. login failures ───────────────────────────────────────────
        section("3. POST /api/doctor/login — failure cases")
        for label, body in [
            ("wrong_password", {"email": "ahmed.khan@medagent.test", "password": "WRONG"}),
            ("unknown_email",  {"email": "nobody@example.com",       "password": "demo1234"}),
            ("malformed",      {"email": "not-an-email",             "password": "demo1234"}),
            ("missing_field",  {"email": "ahmed.khan@medagent.test"}),
        ]:
            r = await c.post(f"{BASE}/api/doctor/login", json=body)
            try: body_out = r.json()
            except Exception: body_out = r.text
            show(label, r.status_code, body_out)

        # ── 4. cases for each doctor ────────────────────────────────────
        section("4. GET /api/doctor/cases (each doctor with their JWT)")
        for email in emails:
            tok = tokens[email]
            if not tok:
                show(email, 0, {"skipped": "no token"})
                continue
            r = await c.get(
                f"{BASE}/api/doctor/cases",
                headers={"Authorization": f"Bearer {tok}"},
            )
            body = r.json()
            cases = body.get("cases", [])
            short = {
                "doctor": body.get("doctor"),
                "case_count": len(cases),
                "cases_summary": [
                    {
                        "case_id": c.get("case_id", "")[:8] + "...",
                        "status_of_visit": c.get("status_of_visit"),
                        "emergency_type": c.get("emergency_type"),
                        "urgency": c.get("urgency"),
                        "patient_name": c.get("patient_name"),
                        "patient_area": c.get("patient_area"),
                    }
                    for c in cases[:5]
                ],
            }
            show(email, r.status_code, short)

        # ── 5. show ONE full case dict for Ahmed (so user sees every field) ──
        section("5. GET /api/doctor/cases (Ahmed) — FULL first case object")
        r = await c.get(
            f"{BASE}/api/doctor/cases",
            headers={"Authorization": f"Bearer {tokens[emails[0]]}"},
        )
        cases = r.json().get("cases", [])
        if cases:
            show("first_case_full", r.status_code, cases[0])
        else:
            show("no_cases", r.status_code, "Ahmed has no cases right now")

        # ── 6. auth failures on /cases ──────────────────────────────────
        section("6. GET /api/doctor/cases — auth failures")
        for label, headers in [
            ("no_token",        {}),
            ("malformed_token", {"Authorization": "Bearer not-a-jwt"}),
            ("wrong_scheme",    {"Authorization": "Basic xxx"}),
        ]:
            r = await c.get(f"{BASE}/api/doctor/cases", headers=headers)
            try: body = r.json()
            except Exception: body = r.text
            show(label, r.status_code, body)

        # ── 7. update visit (Ahmed updates one of his pending cases) ───
        section("7. POST /api/doctor/case/{id}/visit (Ahmed updates pending)")
        ahmed_tok = tokens[emails[0]]
        r = await c.get(f"{BASE}/api/doctor/cases", headers={"Authorization": f"Bearer {ahmed_tok}"})
        ahmed_cases = r.json().get("cases", [])
        pending = [c for c in ahmed_cases if c["status_of_visit"] == "pending"]
        if pending:
            cid = pending[0]["case_id"]
            r = await c.post(
                f"{BASE}/api/doctor/case/{cid}/visit",
                headers={"Authorization": f"Bearer {ahmed_tok}"},
                json={"status_of_visit": "in_progress", "remarks": "Acknowledged by API test."},
            )
            show(f"update {cid[:8]}... -> in_progress", r.status_code, r.json())
        else:
            print("    (no pending case for Ahmed to update)")

        # ── 8. cross-doctor authz: Sara tries to update Ahmed's case ──
        section("8. POST /api/doctor/case/{id}/visit — cross-doctor authz block")
        if pending:
            cid = pending[0]["case_id"]
            sara_tok = tokens["sara.malik@medagent.test"]
            r = await c.post(
                f"{BASE}/api/doctor/case/{cid}/visit",
                headers={"Authorization": f"Bearer {sara_tok}"},
                json={"status_of_visit": "cancelled", "remarks": "Sara hijack attempt"},
            )
            try: body = r.json()
            except Exception: body = r.text
            show("sara hijacks ahmed's case", r.status_code, body)

        # ── 9. validation rejects on visit update ───────────────────────
        section("9. POST /api/doctor/case/{id}/visit — validation rejects")
        if pending:
            cid = pending[0]["case_id"]
            for label, body in [
                ("bad_status",    {"status_of_visit": "completed",  "remarks": "ok"}),
                ("status_pending",{"status_of_visit": "pending",     "remarks": "ok"}),
                ("empty_remarks", {"status_of_visit": "done",        "remarks": "  "}),
                ("missing_field", {"remarks": "no status given"}),
            ]:
                r = await c.post(
                    f"{BASE}/api/doctor/case/{cid}/visit",
                    headers={"Authorization": f"Bearer {ahmed_tok}"},
                    json=body,
                )
                try: out = r.json()
                except Exception: out = r.text
                show(label, r.status_code, out)

        # ── 10. patient/case form (1 LLM call) ────────────────────────
        section("10. POST /api/patient/case — happy path (will hit OpenRouter)")
        r = await c.post(
            f"{BASE}/api/patient/case",
            json={
                "name": "TestPatient",
                "cnic": "12345-1234567-9",
                "phone": "+923009990000",
                "area": "G-9",
                "issue": "fell from stairs and arm is bleeding heavily",
            },
            timeout=120.0,
        )
        try: body = r.json()
        except Exception: body = r.text
        if isinstance(body, dict):
            show("trauma G-9", r.status_code, {
                "emergency_type": body.get("emergency_type"),
                "urgency": body.get("urgency"),
                "doctor_assigned": body.get("doctor_assigned"),
                "doctor_phone": body.get("doctor_phone"),
                "is_new_patient": body.get("is_new_patient"),
                "case_id": body.get("case_id"),
                "response_first_200": (body.get("response") or "")[:200],
            })
        else:
            show("trauma G-9", r.status_code, body)

        # ── 11. patient/case validation rejects ────────────────────────
        section("11. POST /api/patient/case — validation rejects")
        for label, body in [
            ("bad_phone",  {"name":"x","cnic":"12345-1234567-1","phone":"923009990000","area":"F-7","issue":"x"}),
            ("bad_cnic",   {"name":"x","cnic":"12345","phone":"+923009990000","area":"F-7","issue":"x"}),
            ("missing",    {"name":"x","cnic":"12345-1234567-1","phone":"+923009990000","area":"F-7"}),
        ]:
            r = await c.post(f"{BASE}/api/patient/case", json=body)
            try: out = r.json()
            except Exception: out = r.text
            show(label, r.status_code, out)


if __name__ == "__main__":
    asyncio.run(main())
