import React, { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { GraduationCap, KeyRound, LogIn, Mail, ShieldCheck, UserCheck, UserPlus } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { api } from "../services/api";

type RoleTab = "student" | "faculty" | "admin";
type AuthMode = "login" | "register" | "request-reset" | "confirm-reset";

export const LoginPage: React.FC = () => {
  const [params] = useSearchParams();
  const initialRole = (params.get("role") as RoleTab) || "student";
  const [roleTab, setRoleTab] = useState<RoleTab>(
    ["student", "faculty", "admin"].includes(initialRole) ? initialRole : "student"
  );
  const [mode, setMode] = useState<AuthMode>(() =>
    params.get("mode") === "confirm-reset" ? "confirm-reset" : "login"
  );

  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [department, setDepartment] = useState("");
  const [regNo, setRegNo] = useState("");
  const [resetToken, setResetToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");

  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const { user, login, register } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    const reqRole = params.get("role");
    if (reqRole && ["student", "faculty", "admin"].includes(reqRole)) {
      setRoleTab(reqRole as RoleTab);
      setMode("login");
    }
    if (params.get("mode") === "confirm-reset") {
      setMode("confirm-reset");
      const tokenFromUrl = params.get("token");
      if (tokenFromUrl) {
        setResetToken(tokenFromUrl);
        // Remove sensitive reset token from the browser address bar immediately
        navigate("/login?mode=confirm-reset", { replace: true });
      }
    }
  }, [params, navigate]);

  useEffect(() => {
    if (user) {
      navigate(user.role === "admin" ? "/admin" : user.role === "faculty" ? "/faculty" : "/student", {
        replace: true,
      });
    }
  }, [user, navigate]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    setBusy(true);
    try {
      if (mode === "login") {
        const loggedUser = await login(identifier, password, roleTab);
        navigate(
          loggedUser.role === "admin" ? "/admin" : loggedUser.role === "faculty" ? "/faculty" : "/student"
        );
      } else if (mode === "register") {
        if (roleTab === "admin") {
          setError("Administrator accounts cannot self-register. Contact an existing Admin.");
          setBusy(false);
          return;
        }
        const regUser = await register({
          username,
          email,
          full_name: fullName,
          password,
          role: roleTab,
          department,
          reg_no: regNo,
        });
        navigate(regUser.role === "faculty" ? "/faculty" : "/student");
      } else if (mode === "request-reset") {
        const res = await api.requestPasswordReset(identifier);
        setNotice(res.message);
      } else {
        if (newPassword !== confirmPassword) {
          setError("Passwords do not match.");
          setBusy(false);
          return;
        }
        const res = await api.confirmPasswordReset(resetToken, newPassword);
        setNotice(res.message);
        setResetToken("");
        setNewPassword("");
        setConfirmPassword("");
        setMode("login");
      }
    } catch (err: any) {
      setError(err.message || "Authentication failed.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-[82vh] flex items-center justify-center px-4 py-10">
      <div className="w-full max-w-md bg-white border border-slate-200 rounded-2xl shadow-xl overflow-hidden">
        <div className="pu-navy-grad text-white p-6 text-center">
          <h1 className="text-xl font-extrabold">Presidency University Portal</h1>
          <p className="text-xs text-slate-300 mt-1">
            Role-based access to Campus Connect 3D
          </p>
        </div>

        {/* Role Selector Tabs */}
        <div className="grid grid-cols-3 bg-slate-100 p-1.5 border-b border-slate-200 gap-1">
          {(
            [
              ["student", "Student", GraduationCap],
              ["faculty", "Faculty", UserCheck],
              ["admin", "Admin", ShieldCheck],
            ] as [RoleTab, string, any][]
          ).map(([role, label, Icon]) => (
            <button
              key={role}
              type="button"
              onClick={() => {
                setRoleTab(role);
                if (role === "admin" && mode === "register") setMode("login");
                setError(null);
              }}
              className={`py-2 rounded-lg text-xs font-extrabold inline-flex items-center justify-center gap-1.5 transition ${
                roleTab === role ? "bg-[#0c1f3f] text-white shadow" : "text-slate-600 hover:text-slate-900"
              }`}
            >
              <Icon className="w-3.5 h-3.5" /> {label}
            </button>
          ))}
        </div>

        <div className="p-6 space-y-4">
          {/* Mode Switcher */}
          <div className="flex items-center justify-between text-xs border-b border-slate-100 pb-3">
            <button
              type="button"
              onClick={() => {
                setMode("login");
                setError(null);
              }}
              className={`font-bold inline-flex items-center gap-1 ${
                mode === "login" ? "text-[#0c1f3f] underline" : "text-slate-500"
              }`}
            >
              <LogIn className="w-3.5 h-3.5" /> Sign In
            </button>
            {roleTab !== "admin" && (
              <button
                type="button"
                onClick={() => {
                  setMode("register");
                  setError(null);
                }}
                className={`font-bold inline-flex items-center gap-1 ${
                  mode === "register" ? "text-[#0c1f3f] underline" : "text-slate-500"
                }`}
              >
                <UserPlus className="w-3.5 h-3.5" /> Create {roleTab} Account
              </button>
            )}
            <button
              type="button"
              onClick={() => {
                setMode("request-reset");
                setError(null);
              }}
              className={`font-bold inline-flex items-center gap-1 ${
                mode === "request-reset" || mode === "confirm-reset" ? "text-[#0c1f3f] underline" : "text-slate-500"
              }`}
            >
              <KeyRound className="w-3.5 h-3.5" /> Reset Password
            </button>
          </div>

          {error && (
            <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-red-800 text-xs font-semibold">
              {error}
            </div>
          )}
          {notice && (
            <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-semibold">
              {notice}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-3 text-xs">
            {mode === "register" && (
              <>
                <div>
                  <label className="block font-bold text-slate-600 mb-1">Full Name</label>
                  <input
                    type="text"
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="e.g. Ananya Rao"
                    className="w-full border border-slate-300 rounded-lg px-3 py-2"
                  />
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <label className="block font-bold text-slate-600 mb-1">Username</label>
                    <input
                      type="text"
                      required
                      value={username}
                      onChange={(e) => setUsername(e.target.value)}
                      placeholder="ananya2026"
                      className="w-full border border-slate-300 rounded-lg px-3 py-2"
                    />
                  </div>
                  <div>
                    <label className="block font-bold text-slate-600 mb-1">
                      {roleTab === "student" ? "USN / Reg No" : "Faculty ID"}
                    </label>
                    <input
                      type="text"
                      value={regNo}
                      onChange={(e) => setRegNo(e.target.value)}
                      placeholder={roleTab === "student" ? "20251CSE0101" : "FAC-PU-102"}
                      className="w-full border border-slate-300 rounded-lg px-3 py-2"
                    />
                  </div>
                </div>
                <div>
                  <label className="block font-bold text-slate-600 mb-1">University Email</label>
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="ananya@presidencyuniversity.in"
                    className="w-full border border-slate-300 rounded-lg px-3 py-2"
                  />
                </div>
                <div>
                  <label className="block font-bold text-slate-600 mb-1">School / Department</label>
                  <input
                    type="text"
                    value={department}
                    onChange={(e) => setDepartment(e.target.value)}
                    placeholder="Computer Science & Engineering"
                    className="w-full border border-slate-300 rounded-lg px-3 py-2"
                  />
                </div>
                <div>
                  <label className="block font-bold text-slate-600 mb-1">Password</label>
                  <input
                    type="password"
                    required
                    minLength={6}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="w-full border border-slate-300 rounded-lg px-3 py-2"
                  />
                </div>
              </>
            )}

            {mode === "login" && (
              <>
                <div>
                  <label className="block font-bold text-slate-600 mb-1">Username or University Email</label>
                  <input
                    type="text"
                    required
                    autoComplete="username"
                    value={identifier}
                    onChange={(e) => setIdentifier(e.target.value)}
                    placeholder={`${roleTab}@presidencyuniversity.in`}
                    className="w-full border border-slate-300 rounded-lg px-3 py-2"
                  />
                </div>
                <div>
                  <label className="block font-bold text-slate-600 mb-1">Password</label>
                  <input
                    type="password"
                    required
                    autoComplete="current-password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter password"
                    className="w-full border border-slate-300 rounded-lg px-3 py-2"
                  />
                </div>
              </>
            )}

            {mode === "request-reset" && (
              <>
                <div className="p-3 rounded-xl bg-slate-50 border border-slate-200 text-slate-600 leading-relaxed flex items-start gap-2">
                  <Mail className="w-4 h-4 text-[#0c1f3f] shrink-0 mt-0.5" />
                  <span>
                    Enter your username or registered university email to receive a single-use verification link and token.
                  </span>
                </div>
                <div>
                  <label className="block font-bold text-slate-600 mb-1">Account Username or Email</label>
                  <input
                    type="text"
                    required
                    value={identifier}
                    onChange={(e) => setIdentifier(e.target.value)}
                    placeholder="username or email@presidencyuniversity.in"
                    className="w-full border border-slate-300 rounded-lg px-3 py-2"
                  />
                </div>
              </>
            )}

            {mode === "confirm-reset" && (
              <>
                <div>
                  <label className="block font-bold text-slate-600 mb-1">Verification Reset Token</label>
                  <input
                    type="text"
                    required
                    minLength={16}
                    value={resetToken}
                    onChange={(e) => setResetToken(e.target.value)}
                    placeholder="Paste single-use token from your email"
                    className="w-full border border-slate-300 rounded-lg px-3 py-2 font-mono text-[11px]"
                  />
                </div>
                <div>
                  <label className="block font-bold text-slate-600 mb-1">New Password</label>
                  <input
                    type="password"
                    required
                    minLength={8}
                    autoComplete="new-password"
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    placeholder="Min 8 characters with letters and numbers"
                    className="w-full border border-slate-300 rounded-lg px-3 py-2"
                  />
                </div>
                <div>
                  <label className="block font-bold text-slate-600 mb-1">Confirm New Password</label>
                  <input
                    type="password"
                    required
                    minLength={8}
                    autoComplete="new-password"
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    placeholder="Re-enter new password"
                    className="w-full border border-slate-300 rounded-lg px-3 py-2"
                  />
                </div>
              </>
            )}

            <button
              type="submit"
              disabled={busy}
              className="w-full py-2.5 rounded-xl bg-[#0c1f3f] hover:bg-[#16325c] text-white font-extrabold shadow transition disabled:opacity-50"
            >
              {busy
                ? "Please wait…"
                : mode === "login"
                ? `Sign In as ${roleTab.toUpperCase()}`
                : mode === "register"
                ? `Register ${roleTab.toUpperCase()} Account`
                : mode === "request-reset"
                ? "Send Reset Verification Email"
                : "Confirm Password Reset"}
            </button>
          </form>

          {mode === "request-reset" && (
            <div className="text-center">
              <button
                type="button"
                onClick={() => {
                  setMode("confirm-reset");
                  setError(null);
                }}
                className="text-xs font-bold text-[#0c1f3f] hover:underline"
              >
                Already have a verification token? Enter it here →
              </button>
            </div>
          )}

          {mode === "confirm-reset" && (
            <div className="text-center">
              <button
                type="button"
                onClick={() => {
                  setMode("request-reset");
                  setError(null);
                }}
                className="text-xs font-bold text-[#0c1f3f] hover:underline"
              >
                Need a new reset email? Request one →
              </button>
            </div>
          )}

          <div className="text-center pt-1 border-t border-slate-100">
            <Link to="/visitor" className="text-xs font-bold text-amber-700 hover:underline">
              Just visiting campus? Continue without login →
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
};
