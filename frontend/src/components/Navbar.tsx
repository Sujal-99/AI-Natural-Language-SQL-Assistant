import { Zap } from "lucide-react";
import { Link } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";

export function BrandLogo({ dark = false }: { dark?: boolean }) {
  return (
    <Link to="/" className="flex items-center gap-3 group">
      <div className="w-10 h-10 bg-black border-2 border-black flex items-center justify-center rounded-lg">
        <Zap className="w-5 h-5 text-[#ffe17c] fill-[#ffe17c]" />
      </div>
      <span
        className={`font-display text-2xl font-extrabold tracking-tighter ${
          dark ? "text-white" : "text-black"
        }`}
      >
        dlite
      </span>
    </Link>
  );
}

export function LandingNavbar() {
  const { user } = useAuth();

  return (
    <header className="fixed top-0 left-0 right-0 z-50 h-20 bg-[#ffe17c] border-b-2 border-black">
      <div className="max-w-7xl mx-auto h-full px-4 sm:px-6 lg:px-8 flex items-center justify-between">
        <BrandLogo />

        <nav className="hidden md:flex items-center gap-8 font-bold text-black text-base">
          <a href="#problem-solution" className="hover:underline underline-offset-4">
            Why dlite
          </a>
          <a href="#features" className="hover:underline underline-offset-4">
            Features
          </a>
          <a href="#how-it-works" className="hover:underline underline-offset-4">
            How It Works
          </a>
          <a href="#personas" className="hover:underline underline-offset-4">
            Use Cases
          </a>
        </nav>

        <div className="flex items-center gap-3">
          {user ? (
            <Link
              to="/workspace"
              className="neo-btn-4 bg-black text-white px-5 py-2.5 font-bold text-sm"
            >
              Open Workspace
            </Link>
          ) : (
            <>
              <Link
                to="/login"
                className="hidden sm:inline-flex neo-btn-4 bg-white text-black px-4 py-2.5 font-bold text-sm"
              >
                Sign In
              </Link>
              <Link
                to="/login?mode=register"
                className="neo-btn-4 bg-black text-white px-5 py-2.5 font-bold text-sm"
              >
                Start Free Trial
              </Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
}
