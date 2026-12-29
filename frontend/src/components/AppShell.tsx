import { Link, useLocation } from "react-router-dom";
import { History, LogOut, ShieldCheck, Sparkles } from "lucide-react";
import { BrandLogo } from "./Navbar";
import { useAuth } from "../hooks/useAuth";

export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, logout } = useAuth();
  const location = useLocation();

  const navItems = [
    { to: "/workspace", label: "Workspace", icon: Sparkles, show: true },
    { to: "/history", label: "History", icon: History, show: true },
    { to: "/admin", label: "Admin", icon: ShieldCheck, show: user?.role === "admin" },
  ];

  return (
    <div className="min-h-screen bg-[#ffffff] text-black flex flex-col">
      <header className="sticky top-0 z-40 h-20 bg-[#ffe17c] border-b-2 border-black">
        <div className="max-w-7xl mx-auto h-full px-4 sm:px-6 lg:px-8 flex items-center justify-between gap-4">
          <div className="flex items-center gap-6">
            <BrandLogo />
            <nav className="flex items-center gap-2 sm:gap-3">
              {navItems
                .filter((i) => i.show)
                .map((item) => {
                  const Icon = item.icon;
                  const active = location.pathname === item.to;
                  return (
                    <Link
                      key={item.to}
                      to={item.to}
                      className={`neo-btn-4 px-3 sm:px-4 py-2 font-bold text-sm flex items-center gap-2 ${
                        active ? "bg-black text-white" : "bg-white text-black"
                      }`}
                    >
                      <Icon className="w-4 h-4" />
                      <span>{item.label}</span>
                    </Link>
                  );
                })}
            </nav>
          </div>

          <div className="flex items-center gap-3">
            {user && (
              <div className="hidden md:flex items-center gap-2 bg-white border-2 border-black rounded-xl px-3 py-1.5 neo-shadow-4">
                <span className="text-xs font-bold uppercase tracking-wider px-2 py-0.5 bg-[#b7c6c2] border-2 border-black rounded-lg">
                  {user.role.replace("_", " ")}
                </span>
                <span className="text-sm font-bold">{user.name}</span>
              </div>
            )}
            <button
              onClick={logout}
              className="neo-btn-4 bg-white text-black px-3.5 py-2 font-bold text-sm flex items-center gap-1.5"
              title="Sign Out"
            >
              <LogOut className="w-4 h-4" />
              <span className="hidden sm:inline">Sign Out</span>
            </button>
          </div>
        </div>
      </header>

      <main className="flex-1 bg-yellow-dots">{children}</main>
    </div>
  );
}
