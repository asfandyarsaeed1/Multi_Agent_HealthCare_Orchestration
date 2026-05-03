"use client";

import Link from "next/link";
import { useState } from "react";
import { api, type CaseResponse } from "@/lib/api";

const SECTORS = ["E-7", "F-6", "F-7", "F-8", "F-10", "F-11", "G-6", "G-7", "G-8", "G-9", "G-10", "G-11", "I-8", "I-9", "I-10", "Blue Area", "DHA-1", "DHA-2"];

export default function PatientPage() {
  const [form, setForm] = useState({
    name: "",
    cnic: "",
    phone: "",
    area: "F-7",
    issue: "",
  });
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<CaseResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    setResult(null);
    try {
      const res = await api.patientCase(form);
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setSubmitting(false);
    }
  }

  function set<K extends keyof typeof form>(k: K, v: string) {
    setForm({ ...form, [k]: v });
  }

  return (
    <main className="min-h-screen bg-slate-50 p-6">
      <div className="max-w-2xl mx-auto">
        <div className="flex items-center justify-between mb-6">
          <Link href="/" className="text-sm text-slate-600 hover:text-slate-900">← Home</Link>
          <h1 className="text-2xl font-bold text-slate-900">Patient Intake</h1>
          <span className="w-12" />
        </div>

        {!result && (
          <form onSubmit={onSubmit} className="bg-white rounded-lg shadow p-6 space-y-4">
            <Field label="Your name">
              <input
                required
                value={form.name}
                onChange={(e) => set("name", e.target.value)}
                placeholder="e.g. Asfandyar"
                className="w-full border rounded px-3 py-2 focus:ring-2 focus:ring-blue-500"
              />
            </Field>

            <Field label="CNIC" hint="Format: 5 digits - 7 digits - 1 digit (e.g. 35202-1234567-1)">
              <input
                required
                inputMode="numeric"
                value={form.cnic}
                onChange={(e) => set("cnic", e.target.value)}
                placeholder="35202-1234567-1"
                className="w-full border rounded px-3 py-2 focus:ring-2 focus:ring-blue-500 font-mono"
              />
            </Field>

            <Field label="Phone" hint="Include country code with + (e.g. +923001234567)">
              <input
                required
                inputMode="tel"
                value={form.phone}
                onChange={(e) => set("phone", e.target.value)}
                placeholder="+923001234567"
                className="w-full border rounded px-3 py-2 focus:ring-2 focus:ring-blue-500 font-mono"
              />
            </Field>

            <Field label="Your sector / area in Islamabad">
              <select
                value={form.area}
                onChange={(e) => set("area", e.target.value)}
                className="w-full border rounded px-3 py-2 focus:ring-2 focus:ring-blue-500"
              >
                {SECTORS.map((s) => <option key={s} value={s}>{s}</option>)}
              </select>
            </Field>

            <Field label="What is happening? (your symptoms)">
              <textarea
                required
                rows={4}
                value={form.issue}
                onChange={(e) => set("issue", e.target.value)}
                placeholder="e.g. severe chest pain and shortness of breath"
                className="w-full border rounded px-3 py-2 focus:ring-2 focus:ring-blue-500"
              />
            </Field>

            <button
              type="submit"
              disabled={submitting}
              className="w-full py-3 bg-red-600 hover:bg-red-700 disabled:opacity-50 text-white rounded-lg font-medium transition"
            >
              {submitting ? "Contacting a doctor..." : "Get help now"}
            </button>

            {error && (
              <div className="bg-red-50 border border-red-200 text-red-800 rounded p-3 text-sm">
                <strong>Couldn&apos;t submit:</strong> {error}
              </div>
            )}
          </form>
        )}

        {result && <ResultCard result={result} onReset={() => setResult(null)} />}
      </div>
    </main>
  );
}

function Field({
  label, hint, children,
}: { label: string; hint?: string; children: React.ReactNode }) {
  return (
    <label className="block">
      <span className="block text-sm font-medium text-slate-700 mb-1">{label}</span>
      {children}
      {hint && <span className="block text-xs text-slate-500 mt-1">{hint}</span>}
    </label>
  );
}

function ResultCard({ result, onReset }: { result: CaseResponse; onReset: () => void }) {
  const urgencyClass =
    result.urgency === "critical" ? "bg-red-100 text-red-800" :
    result.urgency === "moderate" ? "bg-amber-100 text-amber-800" :
    "bg-emerald-100 text-emerald-800";

  return (
    <div className="bg-white rounded-lg shadow p-6 space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-xl font-bold text-slate-900">A doctor has been alerted</h2>
        <span className={`px-3 py-1 rounded-full text-sm font-medium ${urgencyClass}`}>
          {result.urgency.toUpperCase()} · {result.emergency_type}
        </span>
      </div>

      <div className="bg-slate-50 rounded p-4">
        <h3 className="font-semibold text-slate-700 mb-2">Stay calm. Do this now:</h3>
        <pre className="whitespace-pre-wrap text-sm text-slate-800 font-sans">{result.first_aid}</pre>
      </div>

      <div className="bg-blue-50 rounded p-4">
        <h3 className="font-semibold text-blue-900 mb-1">Doctor on the way</h3>
        <p className="text-blue-900">{result.doctor_assigned}</p>
        {result.doctor_phone && (
          <p className="text-sm text-blue-800 mt-1">
            Direct line: <a href={`tel:${result.doctor_phone}`} className="underline">{result.doctor_phone}</a>
          </p>
        )}
      </div>

      <p className="text-xs text-slate-500">{result.disclaimer}</p>

      <p className="text-xs text-slate-400">
        Case ID: <code>{result.case_id}</code>
        {result.is_new_patient && <span className="ml-2 text-emerald-600">· new profile created</span>}
      </p>

      <button
        onClick={onReset}
        className="w-full py-2 bg-slate-200 hover:bg-slate-300 text-slate-800 rounded transition text-sm"
      >
        Submit another
      </button>
    </div>
  );
}
