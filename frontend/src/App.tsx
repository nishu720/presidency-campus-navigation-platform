import React, { useState } from "react";
import { BrowserRouter, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { Monitor, Smartphone } from "lucide-react";
import { Footer } from "./components/Footer";
import { Navbar } from "./components/Navbar";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { AuthProvider } from "./context/AuthContext";
import { AboutPage } from "./pages/AboutPage";
import { AdminDashboard } from "./pages/AdminDashboard";
import { ExploreCampusPage } from "./pages/ExploreCampusPage";
import { FacilitiesPage } from "./pages/FacilitiesPage";
import { FacultyDashboard } from "./pages/FacultyDashboard";
import { HelpPage } from "./pages/HelpPage";
import { HomePage } from "./pages/HomePage";
import { LoginPage } from "./pages/LoginPage";
import { StudentDashboard } from "./pages/StudentDashboard";
import { VisitorDashboard } from "./pages/VisitorDashboard";

function AppShell() {
  const location = useLocation();
  const isEmbeddedPhone =
    typeof window !== "undefined" &&
    (window.self !== window.top || new URLSearchParams(window.location.search).get("phoneFrame") === "1");

  const [phonePreview, setPhonePreview] = useState<boolean>(() => {
    if (typeof window === "undefined") return false;
    return !isEmbeddedPhone && new URLSearchParams(window.location.search).get("layout") === "phone";
  });
  const [frameSrc, setFrameSrc] = useState<string>("/visitor?phoneFrame=1");

  const openPhonePreview = () => {
    const current = `${location.pathname}${location.search ? `${location.search}&` : "?"}phoneFrame=1`;
    setFrameSrc(current);
    setPhonePreview(true);
  };

  if (phonePreview && !isEmbeddedPhone) {
    return (
      <div className="min-h-screen bg-slate-900 text-white flex flex-col items-center justify-center p-4 gap-3">
        <div className="w-full max-w-2xl flex flex-wrap items-center justify-between gap-2 bg-slate-800 border border-slate-700 rounded-2xl px-4 py-2.5 text-xs">
          <div className="flex items-center gap-2 font-extrabold text-amber-400">
            <Smartphone className="w-4 h-4" />
            Mobile Phone Layout (390 × 844)
          </div>
          <div className="flex flex-wrap items-center gap-1.5">
            {[
              ["Visitor Map", "/visitor?phoneFrame=1"],
              ["Home", "/?phoneFrame=1"],
              ["Facilities", "/facilities?phoneFrame=1"],
              ["Login", "/login?phoneFrame=1"],
              ["Admin", "/admin?phoneFrame=1"],
            ].map(([label, url]) => (
              <button
                key={label}
                type="button"
                onClick={() => setFrameSrc(url)}
                className={`px-2.5 py-1 rounded-lg font-bold transition ${
                  frameSrc === url ? "bg-amber-500 text-slate-950" : "bg-slate-700 hover:bg-slate-600 text-slate-200"
                }`}
              >
                {label}
              </button>
            ))}
            <button
              type="button"
              onClick={() => setPhonePreview(false)}
              className="ml-1 inline-flex items-center gap-1 px-3 py-1 rounded-lg bg-white text-slate-950 font-extrabold hover:bg-slate-200"
            >
              <Monitor className="w-3.5 h-3.5" /> Desktop View
            </button>
          </div>
        </div>

        {/* Realistic Phone Bezel */}
        <div className="relative rounded-[42px] p-3 bg-slate-950 border-4 border-slate-700 shadow-2xl">
          <div className="w-24 h-4 bg-slate-900 rounded-full mx-auto mb-2" />
          <div className="w-[390px] h-[780px] max-h-[80vh] rounded-[28px] overflow-hidden bg-white">
            <iframe
              key={frameSrc}
              src={frameSrc}
              title="Campus Connect 3D Mobile Phone Layout"
              className="w-full h-full border-0"
            />
          </div>
          <div className="w-28 h-1 bg-slate-700 rounded-full mx-auto mt-2.5" />
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex flex-col bg-[#f4f7fb]">
      <Navbar showPhoneToggle={!isEmbeddedPhone} onOpenPhonePreview={openPhonePreview} />
      <main className="flex-1">
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/about" element={<AboutPage />} />
          <Route path="/explore" element={<ExploreCampusPage />} />
          <Route path="/visitor" element={<VisitorDashboard />} />
          <Route path="/facilities" element={<FacilitiesPage />} />
          <Route path="/help" element={<HelpPage />} />
          <Route path="/login" element={<LoginPage />} />

          <Route
            path="/student"
            element={
              <ProtectedRoute allowedRoles={["student", "admin"]}>
                <StudentDashboard />
              </ProtectedRoute>
            }
          />
          <Route
            path="/faculty"
            element={
              <ProtectedRoute allowedRoles={["faculty", "admin"]}>
                <FacultyDashboard />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin"
            element={
              <ProtectedRoute allowedRoles={["admin"]}>
                <AdminDashboard />
              </ProtectedRoute>
            }
          />

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
      <div className={location.pathname === "/visitor" ? "hidden lg:block" : ""}>
        <Footer />
      </div>
    </div>
  );
}

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <AppShell />
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
