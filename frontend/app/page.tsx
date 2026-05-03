import Link from "next/link";

export default function Home() {
  return (
    <main className="min-h-screen flex items-center justify-center bg-gradient-to-br from-slate-50 to-slate-200 p-6">
      <div className="max-w-md w-full text-center space-y-8">
        <div>
          <h1 className="text-5xl font-bold text-slate-900 mb-2">MedAgent</h1>
          <p className="text-slate-600">
            AI emergency response — Islamabad
          </p>
        </div>

        <p className="text-sm text-slate-500">
          Choose how you would like to continue:
        </p>

        <div className="grid grid-cols-1 gap-3">
          <Link
            href="/patient"
            className="block px-6 py-4 bg-red-600 hover:bg-red-700 text-white rounded-lg font-medium shadow transition"
          >
            I am a Patient
            <div className="text-xs font-normal opacity-90 mt-1">
              Describe your emergency and get help
            </div>
          </Link>

          <Link
            href="/doctor/login"
            className="block px-6 py-4 bg-blue-700 hover:bg-blue-800 text-white rounded-lg font-medium shadow transition"
          >
            I am a Doctor
            <div className="text-xs font-normal opacity-90 mt-1">
              Sign in to see assigned patients
            </div>
          </Link>
        </div>

        <p className="text-xs text-slate-400 pt-4">
          ⚠️ This is a demo. Not real medical advice. In life-threatening
          emergencies, call your local emergency number.
        </p>
      </div>
    </main>
  );
}
