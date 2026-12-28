import React, { useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import { Compass, Globe, LogIn, LogOut, Menu, Shield, Smartphone, UserCheck, X } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { LANGUAGES } from "../i18n/translations";
import type { LanguageCode } from "../types/campus";

interface NavbarProps {
  onOpenPhonePreview?: () => void;
  showPhoneToggle?: boolean;
}

export const Navbar: React.FC<NavbarProps> = ({ onOpenPhonePreview, showPhoneToggle = false }) => {
  const { user, logout, language, isEnglishLocked, setLanguage } = useAuth();
  const [open, setOpen] = useState(false);
  const navigate = useNavigate();

  const publicLinks = [
    { to: "/", label: "Home" },
    { to: "/about", label: "About Project" },
    { to: "/explore", label: "Explore Campus" },
    { to: "/visitor", label: "Visitor Navigation" },
    { to: "/facilities", label: "Campus Facilities" },
    { to: "/help", label: "Contact / Help" },
  ];

  const dashboardPath =
    user?.role === "admin" ? "/admin" : user?.role === "faculty" ? "/faculty" : "/student";

  return (
    <header className="sticky top-0 z-40 bg-[#091833]/95 backdrop-blur border-b border-white/10 text-white shadow-sm">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-3">
        <Link to="/" className="flex items-center gap-2.5 shrink-0">
          <div className="w-9 h-9 rounded-lg bg-amber-500 text-[#091833] flex items-center justify-center shadow">
            <Compass className="w-5 h-5" />
          </div>
          <div className="leading-tight">
            <div className="font-extrabold text-sm sm:text-base tracking-tight">
              CAMPUS CONNECT <span className="text-amber-400">3D</span>
            </div>
            <div className="text-[10px] sm:text-[11px] text-slate-300 font-medium">
              Presidency University, Bengaluru
            </div>
          </div>
        </Link>

        {/* Desktop Nav */}
        <nav className="hidden lg:flex items-center gap-1">
          {publicLinks.map((lnk) => (
            <NavLink
              key={lnk.to}
              to={lnk.to}
              end={lnk.to === "/"}
              className={({ isActive }) =>
                `px-3 py-2 rounded-lg text-xs font-semibold transition-colors ${
                  isActive
                    ? "bg-white/15 text-amber-300"
                    : "text-slate-200 hover:bg-white/10 hover:text-white"
                }`
              }
            >
              {lnk.label}
            </NavLink>
          ))}
        </nav>

        {/* Right Controls */}
        <div className="hidden lg:flex items-center gap-2">
          {showPhoneToggle && onOpenPhonePreview && (
            <button
              type="button"
              onClick={onOpenPhonePreview}
              className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-white/10 hover:bg-white/20 border border-white/15 text-xs font-bold text-amber-300 transition"
              title="Switch to interactive 390×844 mobile phone preview"
            >
              <Smartphone className="w-3.5 h-3.5" />
              Phone View
            </button>
          )}
          {!isEnglishLocked && (
            <div className="flex items-center gap-1.5 bg-white/10 border border-white/15 rounded-lg px-2 py-1">
              <Globe className="w-3.5 h-3.5 text-amber-300" />
              <select
                aria-label="Interface Language"
                value={language}
                onChange={(e) => setLanguage(e.target.value as LanguageCode)}
                className="bg-transparent text-xs font-semibold text-white outline-none cursor-pointer"
              >
                {LANGUAGES.map((l) => (
                  <option key={l.code} value={l.code} className="text-slate-900">
                    {l.native} ({l.name})
                  </option>
                ))}
              </select>
            </div>
          )}

          {user ? (
            <div className="flex items-center gap-2">
              <Link
                to={dashboardPath}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-amber-500 hover:bg-amber-400 text-[#091833] text-xs font-bold transition"
              >
                {user.role === "admin" ? <Shield className="w-3.5 h-3.5" /> : <UserCheck className="w-3.5 h-3.5" />}
                {user.role.toUpperCase()} Dashboard
              </Link>
              <button
                onClick={() => {
                  logout();
                  navigate("/");
                }}
                className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-white/10 hover:bg-white/20 text-xs font-semibold"
                title="Logout"
              >
                <LogOut className="w-3.5 h-3.5" />
                Logout
              </button>
            </div>
          ) : (
            <Link
              to="/login"
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-amber-500 hover:bg-amber-400 text-[#091833] text-xs font-bold transition shadow"
            >
              <LogIn className="w-3.5 h-3.5" />
              Login
            </Link>
          )}
        </div>

        {/* Mobile Menu Toggle */}
        <button
          onClick={() => setOpen((v) => !v)}
          aria-label="Toggle navigation menu"
          className="lg:hidden p-2 rounded-lg bg-white/10 hover:bg-white/20 min-w-[40px] min-h-[40px] flex items-center justify-center"
        >
          {open ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
        </button>
      </div>

      {/* Mobile Drawer */}
      {open && (
        <div className="lg:hidden border-t border-white/10 bg-[#0c1f3f] px-4 py-3 space-y-2">
          {!isEnglishLocked && (
            <div className="flex items-center justify-between gap-2 pb-2 border-b border-white/10">
              <span className="text-xs font-semibold text-slate-300 flex items-center gap-1.5">
                <Globe className="w-4 h-4 text-amber-300" /> Language
              </span>
              <select
                aria-label="Mobile Interface Language"
                value={language}
                onChange={(e) => setLanguage(e.target.value as LanguageCode)}
                className="bg-white/10 border border-white/20 rounded-md px-2 py-1.5 text-xs font-semibold text-white"
              >
                {LANGUAGES.map((l) => (
                  <option key={l.code} value={l.code} className="text-slate-900">
                    {l.native} ({l.name})
                  </option>
                ))}
              </select>
            </div>
          )}
          <div className="grid grid-cols-2 gap-1.5">
            {publicLinks.map((lnk) => (
              <NavLink
                key={lnk.to}
                to={lnk.to}
                end={lnk.to === "/"}
                onClick={() => setOpen(false)}
                className={({ isActive }) =>
                  `px-3 py-2.5 rounded-lg text-xs font-semibold text-center ${
                    isActive ? "bg-amber-500 text-[#091833]" : "bg-white/5 text-slate-200"
                  }`
                }
              >
                {lnk.label}
              </NavLink>
            ))}
          </div>
          <div className="pt-2 border-t border-white/10 flex gap-2">
            {user ? (
              <>
                <Link
                  to={dashboardPath}
                  onClick={() => setOpen(false)}
                  className="flex-1 text-center py-2.5 rounded-lg bg-amber-500 text-[#091833] text-xs font-bold"
                >
                  {user.role.toUpperCase()} Dashboard
                </Link>
                <button
                  onClick={() => {
                    logout();
                    setOpen(false);
                    navigate("/");
                  }}
                  className="px-4 py-2.5 rounded-lg bg-white/10 text-xs font-semibold"
                >
                  Logout
                </button>
              </>
            ) : (
              <Link
                to="/login"
                onClick={() => setOpen(false)}
                className="flex-1 text-center py-2.5 rounded-lg bg-amber-500 text-[#091833] text-xs font-bold"
              >
                Student / Faculty / Admin Login
              </Link>
            )}
          </div>
        </div>
      )}
    </header>
  );
};
