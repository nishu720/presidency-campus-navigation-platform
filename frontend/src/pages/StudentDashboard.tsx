import React, { useEffect, useMemo, useState } from "react";
import { Bell, Clock, Edit3, GraduationCap, History, Star, Trash2 } from "lucide-react";
import { NavigationWorkspace } from "../components/NavigationWorkspace";
import { useAuth } from "../context/AuthContext";
import { api } from "../services/api";

export const StudentDashboard: React.FC = () => {
  const { user, refreshUser } = useAuth();
  const [dash, setDash] = useState<any>(null);
  const [fromOverride, setFromOverride] = useState("L");
  const [toOverride, setToOverride] = useState("D");
  const [editing, setEditing] = useState(false);
  const [fullName, setFullName] = useState(user?.full_name || "");
  const [dept, setDept] = useState(user?.department || "");
  const [regNo, setRegNo] = useState(user?.reg_no || "");

  const loadDash = () => {
    api.getUserDashboard().then(setDash).catch(() => {});
  };

  useEffect(() => {
    loadDash();
  }, []);

  const favIds = useMemo(() => {
    const s = new Set<string>();
    (dash?.favorites || []).forEach((f: any) => s.add(f.node_id));
    return s;
  }, [dash]);

  const toggleFavorite = async (nodeId: string, label: string) => {
    if (favIds.has(nodeId)) {
      await api.removeFavorite(nodeId);
    } else {
      await api.addFavorite(nodeId, label);
    }
    loadDash();
  };

  const saveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.updateMe({ full_name: fullName, department: dept, reg_no: regNo });
    await refreshUser();
    loadDash();
    setEditing(false);
  };

  return (
    <div className="pb-10 space-y-4">
      {/* Top Student Profile + Personalized Widgets */}
      <div className="max-w-[1440px] mx-auto px-3 sm:px-6 pt-4 space-y-4">
        <div className="pu-navy-grad text-white rounded-2xl p-5 shadow flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3.5">
            <div className="w-12 h-12 rounded-xl bg-amber-500 text-[#0c1f3f] flex items-center justify-center shrink-0">
              <GraduationCap className="w-6 h-6" />
            </div>
            <div>
              <div className="text-xs font-bold uppercase text-amber-300">Student Dashboard</div>
              <h1 className="text-lg sm:text-xl font-extrabold">{user?.full_name}</h1>
              <p className="text-xs text-slate-300">
                {user?.reg_no || "Student"} · {user?.department || "Presidency University"} · {user?.email}
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => {
              setFullName(user?.full_name || "");
              setDept(user?.department || "");
              setRegNo(user?.reg_no || "");
              setEditing((v) => !v);
            }}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-white/15 hover:bg-white/25 text-xs font-bold"
          >
            <Edit3 className="w-3.5 h-3.5" /> Edit Profile
          </button>
        </div>

        {editing && (
          <form
            onSubmit={saveProfile}
            className="bg-white border border-slate-200 rounded-xl p-4 grid grid-cols-1 sm:grid-cols-4 gap-3 text-xs items-end"
          >
            <div>
              <label className="block font-bold text-slate-600 mb-1">Full Name</label>
              <input value={fullName} onChange={(e) => setFullName(e.target.value)} className="w-full border border-slate-300 rounded-lg px-2.5 py-2" />
            </div>
            <div>
              <label className="block font-bold text-slate-600 mb-1">Department</label>
              <input value={dept} onChange={(e) => setDept(e.target.value)} className="w-full border border-slate-300 rounded-lg px-2.5 py-2" />
            </div>
            <div>
              <label className="block font-bold text-slate-600 mb-1">Reg / USN</label>
              <input value={regNo} onChange={(e) => setRegNo(e.target.value)} className="w-full border border-slate-300 rounded-lg px-2.5 py-2" />
            </div>
            <button type="submit" className="py-2 px-4 rounded-lg bg-[#0c1f3f] text-white font-bold">
              Save Profile
            </button>
          </form>
        )}

        {/* Personalized 4-card strip: Favorites, Frequently Visited, History, Announcements */}
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4 text-xs">
          {/* Favourite Locations */}
          <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-xs space-y-2.5">
            <div className="font-extrabold text-[#0c1f3f] flex items-center gap-1.5">
              <Star className="w-4 h-4 text-amber-500" /> Favourite Locations
            </div>
            <div className="space-y-1.5 max-h-36 overflow-y-auto">
              {(dash?.favorites || []).length === 0 ? (
                <p className="text-slate-500">Click the ★ icon beside any destination below to save it.</p>
              ) : (
                dash.favorites.map((f: any) => (
                  <div key={f.id} className="flex items-center justify-between gap-2 bg-slate-50 px-2.5 py-1.5 rounded-lg border border-slate-200">
                    <button
                      type="button"
                      onClick={() => {
                        setFromOverride(f.node_id === "L" ? "MG" : "L");
                        setToOverride(f.node_id);
                      }}
                      className="font-bold text-[#0c1f3f] hover:underline truncate text-left"
                    >
                      {f.label}
                    </button>
                    <button
                      type="button"
                      onClick={() => toggleFavorite(f.node_id, f.label)}
                      className="text-slate-400 hover:text-red-600"
                      title="Remove"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                ))
              )}
            </div>
          </div>

          {/* Frequently Visited */}
          <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-xs space-y-2.5">
            <div className="font-extrabold text-[#0c1f3f] flex items-center gap-1.5">
              <Clock className="w-4 h-4 text-blue-600" /> Frequently Visited
            </div>
            <div className="space-y-1.5 max-h-36 overflow-y-auto">
              {(dash?.frequently_visited || []).length === 0 ? (
                <p className="text-slate-500">Frequent campus destinations appear as you navigate.</p>
              ) : (
                dash.frequently_visited.map((v: any) => (
                  <button
                    key={v.node_id}
                    type="button"
                    onClick={() => setToOverride(v.node_id)}
                    className="w-full flex items-center justify-between bg-slate-50 hover:bg-amber-50 px-2.5 py-1.5 rounded-lg border border-slate-200 text-left"
                  >
                    <span className="font-bold text-[#0c1f3f] truncate">{v.name}</span>
                    <span className="text-[10px] font-extrabold bg-blue-100 text-blue-800 px-2 py-0.5 rounded-full">
                      {v.visits} trip(s)
                    </span>
                  </button>
                ))
              )}
            </div>
          </div>

          {/* Recent History */}
          <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-xs space-y-2.5">
            <div className="flex items-center justify-between">
              <span className="font-extrabold text-[#0c1f3f] flex items-center gap-1.5">
                <History className="w-4 h-4 text-emerald-600" /> Navigation History
              </span>
              {(dash?.history || []).length > 0 && (
                <button
                  type="button"
                  onClick={async () => {
                    await api.clearHistory();
                    loadDash();
                  }}
                  className="text-[11px] font-bold text-slate-400 hover:text-red-600"
                >
                  Clear
                </button>
              )}
            </div>
            <div className="space-y-1.5 max-h-36 overflow-y-auto">
              {(dash?.history || []).slice(0, 5).map((h: any) => (
                <button
                  key={h.id}
                  type="button"
                  onClick={() => {
                    setFromOverride(h.source_id);
                    setToOverride(h.destination_id);
                  }}
                  className="w-full text-left bg-slate-50 hover:bg-slate-100 px-2.5 py-1.5 rounded-lg border border-slate-200"
                >
                  <div className="font-bold text-[#0c1f3f] truncate">
                    {h.source_name} → {h.destination_name}
                  </div>
                  <div className="text-[10px] text-slate-500">
                    {h.distance_m} m · {Math.round(h.duration_sec / 60)} min · {h.algorithm.toUpperCase()}
                  </div>
                </button>
              ))}
            </div>
          </div>

          {/* Campus Announcements */}
          <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-xs space-y-2.5">
            <div className="font-extrabold text-[#0c1f3f] flex items-center gap-1.5">
              <Bell className="w-4 h-4 text-amber-600" /> Campus Announcements
            </div>
            <div className="space-y-1.5 max-h-36 overflow-y-auto">
              {(dash?.announcements || []).map((a: any) => (
                <div key={a.id} className="p-2 rounded-lg bg-amber-50/70 border border-amber-200">
                  <div className="font-extrabold text-[#0c1f3f]">{a.title}</div>
                  <p className="text-[11px] text-slate-600 mt-0.5 line-clamp-2">{a.body}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Shared Centralized Navigation Workspace */}
      <NavigationWorkspace
        initialFrom={fromOverride}
        initialTo={toOverride}
        favoriteIds={favIds}
        onAddFavorite={toggleFavorite}
        onRouteComputed={loadDash}
      />
    </div>
  );
};
