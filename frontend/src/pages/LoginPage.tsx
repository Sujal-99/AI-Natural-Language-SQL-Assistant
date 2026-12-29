import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { ArrowLeft, KeyRound, Shield, UserCheck } from "lucide-react";
import { BrandLogo } from "../components/Navbar";
import { useAuth } from "../hooks/useAuth";
import { ApiError } from "../services/api";

const DEMO_ACCOUNTS = [
  {
    label: "Business User",
    name: "Maya Lin",
    email: "maya@dlite.io",
    password: "DemoUser123!",
    bg: "bg-[#b7c6c2]",
  },
  {
    label: "Analyst",
    name: "Alex Rivera",
    email: "alex@dlite.io",
    password: "DemoAnalyst123!",
    bg: "bg-[#ffe17c]",
  },
  {
    label: "Admin",
    name: "Jordan Vance",
    email: "admin@dlite.io",
    password: "DemoAdmin123!",
    bg: "bg-white",
  },
];

export default function LoginPage() {
  const [searchParams] = useSearchParams();
  const [mode, setMode] = useState<"login" | "register">(
    searchParams.get("mode") === "register" ? "register" : "login"
  );
  const [name, setName] = useState("");
  const [email, setEmail] = useState("maya@dlite.io");
  const [password, setPassword] = useState("DemoUser123!");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const { login, register } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      if (mode === "login") {
        await login(email, password);
      } else {
        await register(name, email, password);
      }
      navigate("/workspace");
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError("Unable to reach the dlite API server.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  const quickLogin = async (demoEmail: string, demoPassword: string) => {
    setMode("login");
    setEmail(demoEmail);
    setPassword(demoPassword);
    setError("");
    setSubmitting(true);
    try {
      await login(demoEmail, demoPassword);
      navigate("/workspace");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Login failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-yellow-dots flex flex-col justify-between p-4 sm:p-8">
      <div className="max-w-5xl w-full mx-auto flex items-center justify-between">
        <BrandLogo />
        <Link
          to="/"
          className="neo-btn-4 bg-white px-4 py-2 font-bold text-sm inline-flex items-center gap-2"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Landing</span>
        </Link>
      </div>

      <div className="max-w-5xl w-full mx-auto my-8 grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        {/* Left: Auth Card */}
        <div className="lg:col-span-7 bg-white border-2 border-black rounded-2xl p-6 sm:p-8 neo-shadow-8">
          <div className="flex gap-2 mb-6">
            <button
              type="button"
              onClick={() => {
                setMode("login");
                setError("");
              }}
              className={`neo-btn-4 px-5 py-2 font-bold text-sm ${
                mode === "login" ? "bg-black text-[#ffe17c]" : "bg-white text-black"
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => {
                setMode("register");
                setError("");
                setEmail("");
                setPassword("");
              }}
              className={`neo-btn-4 px-5 py-2 font-bold text-sm ${
                mode === "register" ? "bg-black text-[#ffe17c]" : "bg-white text-black"
              }`}
            >
              Create Account
            </button>
          </div>

          <h1 className="font-display text-3xl sm:text-4xl font-extrabold tracking-tighter mb-2">
            {mode === "login" ? "Welcome Back to dlite" : "Start Your Free Workspace"}
          </h1>
          <p className="text-sm font-medium text-black/75 mb-6">
            {mode === "login"
              ? "Authenticate to query approved business databases with verified SQL."
              : "New registrations start with Business User permissions."}
          </p>

          {error && (
            <div className="mb-5 bg-[#ffe17c] border-2 border-black rounded-xl p-3.5 text-sm font-bold flex items-center gap-2">
              <Shield className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === "register" && (
              <div>
                <label className="block text-xs font-bold uppercase tracking-wider mb-1.5">
                  Full Name
                </label>
                <input
                  type="text"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Sam Patel"
                  className="w-full border-2 border-black rounded-xl px-4 py-3 font-medium bg-white focus:outline-none focus:bg-[#ffe17c]/25"
                />
              </div>
            )}

            <div>
              <label className="block text-xs font-bold uppercase tracking-wider mb-1.5">
                Work Email
              </label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@company.com"
                className="w-full border-2 border-black rounded-xl px-4 py-3 font-medium bg-white focus:outline-none focus:bg-[#ffe17c]/25"
              />
            </div>

            <div>
              <label className="block text-xs font-bold uppercase tracking-wider mb-1.5">
                Password
              </label>
              <input
                type="password"
                required
                minLength={4}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full border-2 border-black rounded-xl px-4 py-3 font-medium bg-white focus:outline-none focus:bg-[#ffe17c]/25"
              />
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full neo-btn-4 bg-black text-white py-3.5 font-bold text-base flex items-center justify-center gap-2"
            >
              <KeyRound className="w-4 h-4 text-[#ffe17c]" />
              <span>
                {submitting
                  ? "Signing in..."
                  : mode === "login"
                  ? "Sign In to Workspace"
                  : "Create Account & Launch"}
              </span>
            </button>
          </form>
        </div>

        {/* Right: One-Click Demo Accounts */}
        <div className="lg:col-span-5 bg-[#171e19] text-white border-2 border-black rounded-2xl p-6 neo-shadow-8 space-y-4">
          <div className="inline-flex items-center gap-2 bg-[#ffe17c] text-black border-2 border-black rounded-full px-3 py-1 text-xs font-bold uppercase">
            <UserCheck className="w-3.5 h-3.5" />
            <span>One-Click Demo Access</span>
          </div>
          <h2 className="font-display text-2xl font-extrabold tracking-tighter">
            Test Every Role Immediately
          </h2>
          <p className="text-xs text-[#b7c6c2] leading-relaxed">
            Click any role below to sign in instantly and test RBAC, SQL
            validation, team history, or admin allow-list management.
          </p>

          <div className="space-y-3 pt-1">
            {DEMO_ACCOUNTS.map((acc) => (
              <button
                key={acc.email}
                type="button"
                disabled={submitting}
                onClick={() => quickLogin(acc.email, acc.password)}
                className={`w-full text-left neo-btn-4 ${acc.bg} text-black p-3.5 flex items-center justify-between gap-2`}
              >
                <div>
                  <div className="text-xs font-bold uppercase tracking-wider">
                    {acc.label}
                  </div>
                  <div className="font-display font-extrabold text-base">
                    {acc.name}
                  </div>
                  <div className="text-xs font-medium opacity-75">{acc.email}</div>
                </div>
                <span className="bg-black text-[#ffe17c] text-xs font-bold px-2.5 py-1 rounded-lg">
                  Sign In →
                </span>
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="text-center text-xs font-bold text-black/70">
        dlite · Natural Language SQL Analytics Prototype
      </div>
    </div>
  );
}
