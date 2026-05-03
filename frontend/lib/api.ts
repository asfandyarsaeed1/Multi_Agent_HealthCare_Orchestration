// Thin client for the FastAPI backend. All calls happen from the browser (client-side).
//
// Auth: doctor endpoints require Bearer JWT (returned from /api/doctor/login).
// Token storage is localStorage — simple for demo. Move to HttpOnly cookies for prod.

const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

// ── shared types ─────────────────────────────────────────────────────────────

export type CaseResponse = {
  response: string;
  emergency_type: string;       // cardiac | trauma | neuro | general
  urgency: string;              // critical | moderate | low
  doctor_assigned: string;
  disclaimer: string;
  case_id: string;
  patient_id: string;
  is_new_patient: boolean;
  doctor_phone: string;
  doctor_specialty: string;
  first_aid: string;
};

export type Doctor = {
  doctor_id: string;
  name: string;
  email: string;
  specialty: string;
  city: string;
  area: string;
  phone: string;
};

export type LoginResponse = { token: string; doctor: Doctor };

export type DoctorCase = {
  case_id: string;
  message: string;
  emergency_type: string;
  urgency: string;
  agent_advice: string;
  status_of_visit: string;      // pending | in_progress | done | cancelled
  remarks: string | null;
  created_at: string;
  updated_at: string;
  patient_id: string;
  patient_name: string | null;
  patient_phone: string;
  patient_area: string | null;
  patient_age: number | null;
  patient_is_member: boolean;
  patient_cnic: string | null;
};

// ── core fetch helper — surfaces backend `detail` strings as Error.message ───

async function call<T>(
  path: string,
  init: RequestInit = {},
  token?: string,
): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set("Content-Type", "application/json");
  if (token) headers.set("Authorization", `Bearer ${token}`);

  const res = await fetch(`${BASE}${path}`, { ...init, headers });
  const text = await res.text();
  let body: unknown = null;
  try { body = text ? JSON.parse(text) : null; } catch { body = text; }

  if (!res.ok) {
    const detail =
      (body && typeof body === "object" && "detail" in body
        ? String((body as { detail: unknown }).detail)
        : null) ?? `HTTP ${res.status}`;
    throw new Error(detail);
  }
  return body as T;
}

// ── endpoints ────────────────────────────────────────────────────────────────

export const api = {
  patientCase(req: {
    name: string; cnic: string; phone: string; area: string; issue: string;
  }): Promise<CaseResponse> {
    return call("/api/patient/case", { method: "POST", body: JSON.stringify(req) });
  },

  doctorLogin(email: string, password: string): Promise<LoginResponse> {
    return call("/api/doctor/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
  },

  doctorCases(token: string): Promise<{ doctor: Doctor; cases: DoctorCase[] }> {
    return call("/api/doctor/cases", { method: "GET" }, token);
  },

  updateVisit(
    token: string,
    caseId: string,
    body: { status_of_visit: string; remarks: string },
  ): Promise<{ updated: boolean; case_id: string; status_of_visit: string }> {
    return call(
      `/api/doctor/case/${encodeURIComponent(caseId)}/visit`,
      { method: "POST", body: JSON.stringify(body) },
      token,
    );
  },
};
