"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, type Doctor, type DoctorCase } from "@/lib/api";

export default function DoctorCasesPage() {
  const router = useRouter();
  const [token, setToken] = useState<string | null>(null);
  const [doctor, setDoctor] = useState<Doctor | null>(null);
  const [cases, setCases] = useState<DoctorCase[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<DoctorCase | null>(null);

  useEffect(() => {
    const t = localStorage.getItem("medagent_token");
    if (!t) { router.push("/doctor/login"); return; }
    setToken(t);
    fetchCases(t);
  }, [router]);

  async function fetchCases(t: string) {
    setLoading(true);
    setError(null);
    try {
      const { doctor, cases } = await api.doctorCases(t);
      setDoctor(doctor);
      setCases(cases);
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      if (msg.toLowerCase().includes("token") || msg.toLowerCase().includes("expired")) {
        localStorage.removeItem("medagent_token");
        router.push("/doctor/login");
        return;
      }
      setError(msg);
    } finally {
      setLoading(false);
    }
  }

  function logout() {
    localStorage.removeItem("medagent_token");
    localStorage.removeItem("medagent_doctor");
    router.push("/doctor/login");
  }

  return (
    <main className="min-h-screen bg-slate-50 p-6">
      <div className="max-w-5xl mx-auto">
        <header className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">My Cases</h1>
            {doctor && (
              <p className="text-sm text-slate-600">
                {doctor.name} — {doctor.specialty}, {doctor.area}
              </p>
            )}
          </div>
          <div className="flex gap-2">
            <button
              onClick={() => token && fetchCases(token)}
              className="px-3 py-1 text-sm border rounded text-slate-700 hover:bg-slate-100"
            >
              Refresh
            </button>
            <button
              onClick={logout}
              className="px-3 py-1 text-sm border rounded text-slate-700 hover:bg-slate-100"
            >
              Sign out
            </button>
          </div>
        </header>

        {loading && <p className="text-slate-600">Loading…</p>}
        {error && <p className="text-red-600">⚠ {error}</p>}

        {!loading && !error && cases.length === 0 && (
          <div className="bg-white rounded-lg shadow p-8 text-center text-slate-500">
            No cases assigned yet.
          </div>
        )}

        {!loading && !error && cases.length > 0 && (
          <div className="bg-white rounded-lg shadow overflow-hidden">
            <table className="w-full text-sm">
              <thead className="bg-slate-100 text-left text-slate-700">
                <tr>
                  <Th>Status</Th><Th>Type</Th><Th>Urgency</Th>
                  <Th>Patient</Th><Th>Phone</Th><Th>Area</Th><Th>Created</Th><Th></Th>
                </tr>
              </thead>
              <tbody>
                {cases.map((c) => (
                  <tr key={c.case_id} className="border-t hover:bg-slate-50">
                    <td className="px-4 py-2"><StatusPill s={c.status_of_visit} /></td>
                    <td className="px-4 py-2">{c.emergency_type}</td>
                    <td className="px-4 py-2">{c.urgency}</td>
                    <td className="px-4 py-2 font-medium">{c.patient_name ?? "—"}</td>
                    <td className="px-4 py-2 font-mono text-xs">{c.patient_phone}</td>
                    <td className="px-4 py-2">{c.patient_area ?? "—"}</td>
                    <td className="px-4 py-2 text-xs text-slate-500">
                      {new Date(c.created_at).toLocaleString()}
                    </td>
                    <td className="px-4 py-2">
                      <button
                        onClick={() => setSelected(c)}
                        className="px-3 py-1 text-xs bg-blue-600 hover:bg-blue-700 text-white rounded"
                      >
                        Open
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {selected && token && (
          <CaseModal
            caseRow={selected}
            token={token}
            onClose={() => setSelected(null)}
            onSaved={() => { setSelected(null); fetchCases(token); }}
          />
        )}
      </div>
    </main>
  );
}

function Th({ children }: { children: React.ReactNode }) {
  return <th className="px-4 py-2 font-semibold">{children}</th>;
}

function StatusPill({ s }: { s: string }) {
  const cls =
    s === "pending" ? "bg-amber-100 text-amber-800" :
    s === "in_progress" ? "bg-blue-100 text-blue-800" :
    s === "done" ? "bg-emerald-100 text-emerald-800" :
    "bg-slate-200 text-slate-700";
  return <span className={`px-2 py-0.5 rounded text-xs font-medium ${cls}`}>{s}</span>;
}

function CaseModal({
  caseRow, token, onClose, onSaved,
}: {
  caseRow: DoctorCase;
  token: string;
  onClose: () => void;
  onSaved: () => void;
}) {
  const [status, setStatus] = useState(
    caseRow.status_of_visit === "pending" ? "in_progress" : caseRow.status_of_visit,
  );
  const [remarks, setRemarks] = useState(caseRow.remarks ?? "");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function save() {
    setSaving(true);
    setError(null);
    try {
      await api.updateVisit(token, caseRow.case_id, { status_of_visit: status, remarks });
      onSaved();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="fixed inset-0 bg-black/40 flex items-center justify-center p-4 z-10">
      <div className="bg-white rounded-lg shadow-xl max-w-2xl w-full max-h-[90vh] overflow-y-auto">
        <header className="px-6 py-4 border-b flex items-center justify-between">
          <h2 className="text-lg font-bold text-slate-900">
            Case for {caseRow.patient_name ?? "—"}
          </h2>
          <button onClick={onClose} className="text-slate-500 hover:text-slate-900 text-xl">×</button>
        </header>

        <div className="p-6 space-y-4">
          <Section label="Patient">
            <div className="grid grid-cols-2 gap-2 text-sm">
              <KV k="Name"  v={caseRow.patient_name ?? "—"} />
              <KV k="Phone" v={caseRow.patient_phone} />
              <KV k="CNIC"  v={caseRow.patient_cnic ?? "—"} />
              <KV k="Area"  v={caseRow.patient_area ?? "—"} />
              <KV k="Age"   v={caseRow.patient_age?.toString() ?? "unknown"} />
              <KV k="Member" v={caseRow.patient_is_member ? "Yes" : "New"} />
            </div>
          </Section>

          <Section label={`Triage: ${caseRow.emergency_type} / ${caseRow.urgency}`}>
            <p className="text-sm text-slate-700"><strong>Reported:</strong> {caseRow.message}</p>
          </Section>

          <Section label="First-aid given to patient">
            <pre className="text-xs text-slate-800 whitespace-pre-wrap font-sans bg-slate-50 p-3 rounded">
              {caseRow.agent_advice}
            </pre>
          </Section>

          <Section label="Visit update">
            <label className="block mb-2">
              <span className="block text-sm font-medium text-slate-700 mb-1">Status</span>
              <select
                value={status}
                onChange={(e) => setStatus(e.target.value)}
                className="w-full border rounded px-3 py-2"
              >
                <option value="in_progress">In progress</option>
                <option value="done">Done</option>
                <option value="cancelled">Cancelled</option>
              </select>
            </label>

            <label className="block">
              <span className="block text-sm font-medium text-slate-700 mb-1">Remarks (required)</span>
              <textarea
                rows={4}
                required
                value={remarks}
                onChange={(e) => setRemarks(e.target.value)}
                placeholder="Visited patient at home. ECG normal. Prescribed nitrate. Follow-up in 2 days."
                className="w-full border rounded px-3 py-2"
              />
            </label>
          </Section>

          {error && <p className="text-red-600 text-sm">⚠ {error}</p>}
        </div>

        <footer className="px-6 py-4 border-t bg-slate-50 flex justify-end gap-2">
          <button
            onClick={onClose}
            className="px-4 py-2 text-sm border rounded text-slate-700 hover:bg-slate-100"
          >
            Cancel
          </button>
          <button
            onClick={save}
            disabled={saving || !remarks.trim()}
            className="px-4 py-2 text-sm bg-blue-700 hover:bg-blue-800 disabled:opacity-50 text-white rounded"
          >
            {saving ? "Saving..." : "Save visit"}
          </button>
        </footer>
      </div>
    </div>
  );
}

function Section({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div>
      <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2">{label}</h3>
      {children}
    </div>
  );
}

function KV({ k, v }: { k: string; v: string }) {
  return (
    <div>
      <span className="text-slate-500">{k}:</span>{" "}
      <span className="text-slate-900">{v}</span>
    </div>
  );
}
