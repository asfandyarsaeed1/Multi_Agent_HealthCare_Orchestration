"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { api } from "@/lib/api";

export default function DoctorLoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("ahmed.khan@medagent.test");
  const [password, setPassword] = useState("demo1234");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      const { token, doctor } = await api.doctorLogin(email, password);
      localStorage.setItem("medagent_token", token);
      localStorage.setItem("medagent_doctor", JSON.stringify(doctor));
      router.push("/doctor/cases");
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="min-h-screen flex items-center justify-center bg-slate-50 p-6">
      <div className="max-w-md w-full">
        <div className="text-center mb-6">
          <Link href="/" className="text-sm text-slate-600 hover:text-slate-900">← Home</Link>
          <h1 className="text-2xl font-bold text-slate-900 mt-2">Doctor Sign In</h1>
        </div>

        <form onSubmit={onSubmit} className="bg-white rounded-lg shadow p-6 space-y-4">
          <label className="block">
            <span className="block text-sm font-medium text-slate-700 mb-1">Email</span>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full border rounded px-3 py-2 focus:ring-2 focus:ring-blue-500"
            />
          </label>

          <label className="block">
            <span className="block text-sm font-medium text-slate-700 mb-1">Password</span>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full border rounded px-3 py-2 focus:ring-2 focus:ring-blue-500"
            />
          </label>

          <button
            type="submit"
            disabled={submitting}
            className="w-full py-3 bg-blue-700 hover:bg-blue-800 disabled:opacity-50 text-white rounded-lg font-medium transition"
          >
            {submitting ? "Signing in..." : "Sign in"}
          </button>

          {error && <p className="text-red-600 text-sm text-center">⚠ {error}</p>}
        </form>

        <p className="text-xs text-slate-500 text-center mt-4">
          Demo logins: ahmed.khan / sara.malik / bilal.ahmed / ayesha.riaz / imran.yusuf
          <br />all @medagent.test · password <code>demo1234</code>
        </p>
      </div>
    </main>
  );
}
