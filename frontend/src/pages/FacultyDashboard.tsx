import React, { useEffect, useMemo, useState } from "react";
import { Bell, Clock, History, Star, Trash2, UserCheck } from "lucide-react";
import { NavigationWorkspace } from "../components/NavigationWorkspace";
import { useAuth } from "../context/AuthContext";
import { api } from "../services/api";

/**
 * Faculty Dashboard — modularized separately from StudentDashboard so faculty-specific
 * capabilities (office hours, lab allocation, research block directory) can be extended
 * cleanly while sharing the centralized campus navigation engine.
 */
export const FacultyDashboard: React.FC = () => {
  const { user } = useAuth();
  const [dash, setDash] = useState<any>(null);
  const [fromOverride, setFromOverride] = useState("L");
  const [toOverride, setToOverride] = useState("HR");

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

  return (
    <div className="pb-10 space-y-4">
      <div className="max-w-[1440px] mx-auto px-3 sm:px-6 pt-4 space-y-4">
        <div className="pu-navy-grad text-white rounded-2xl p-5 shadow flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3.5">
            <div className="w-12 h-12 rounded-xl bg-teal-400 text-[#0c1f3f] flex items-center justify-center shrink-0">
              <UserCheck className="w-6 h-6" />
            </div>
            <div>
              <div className="text-xs font-bold uppercase text-teal-300">Faculty Dashboard</div>
              <h1 className="text-lg sm:text-xl font-extrabold">{user?.full_name}</h1>
              <p className="text-xs text-slate-300">
                {user?.reg_no || "Faculty"} · {user?.department || "Presidency University"} · {user?.email}
              </p>
            </div>
          </div>
          <div className="flex gap-2 text-xs">
            <button
              type="button"
              onClick={() => {
                setFromOverride("F2W");
                setToOverride("HR");
              }}
              className="px-3 py-2 rounded-lg bg-white/15 hover:bg-white/25 font-bold"
            >
              F2W Parking → HR
            </button>
            <button
              type="button"
              onClick={() => {
                setFromOverride("F4W");
                setToOverride("AUD");
              }}
              className="px-3 py-2 rounded-lg bg-amber-500 text-[#0c1f3f] font-extrabold"
            >
              F4W Parking → Auditorium
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4 text-xs">
          <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-xs space-y-2.5">
            <div className="font-extrabold text-[#0c1f3f] flex items-center gap-1.5">
              <Star className="w-4 h-4 text-amber-500" /> Saved Faculty Locations
            </div>
            <div className="space-y-1.5 max-h-36 overflow-y-auto">
              {(dash?.favorites || []).map((f: any) => (
                <div key={f.id} className="flex items-center justify-between gap-2 bg-slate-50 px-2.5 py-1.5 rounded-lg border border-slate-200">
                  <button
                    type="button"
                    onClick={() => setToOverride(f.node_id)}
                    className="font-bold text-[#0c1f3f] hover:underline truncate text-left"
                  >
                    {f.label}
                  </button>
                  <button
                    type="button"
                    onClick={() => toggleFavorite(f.node_id, f.label)}
                    className="text-slate-400 hover:text-red-600"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              ))}
            </div>
          </div>

          <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-xs space-y-2.5">
            <div className="font-extrabold text-[#0c1f3f] flex items-center gap-1.5">
              <Clock className="w-4 h-4 text-teal-700" /> Frequent Destinations
            </div>
            <div className="space-y-1.5 max-h-36 overflow-y-auto">
              {(dash?.frequently_visited || []).map((v: any) => (
                <button
                  key={v.node_id}
                  type="button"
                  onClick={() => setToOverride(v.node_id)}
                  className="w-full flex items-center justify-between bg-slate-50 hover:bg-teal-50 px-2.5 py-1.5 rounded-lg border border-slate-200 text-left"
                >
                  <span className="font-bold text-[#0c1f3f] truncate">{v.name}</span>
                  <span className="text-[10px] font-extrabold bg-teal-100 text-teal-800 px-2 py-0.5 rounded-full">
                    {v.visits}x
                  </span>
                </button>
              ))}
            </div>
          </div>

          <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-xs space-y-2.5">
            <div className="flex items-center justify-between">
              <span className="font-extrabold text-[#0c1f3f] flex items-center gap-1.5">
                <History className="w-4 h-4 text-blue-600" /> Recent Trips
              </span>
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
                  <div className="text-[10px] text-slate-500">{h.distance_m} m · {h.algorithm.toUpperCase()}</div>
                </button>
              ))}
            </div>
          </div>

          <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-xs space-y-2.5">
            <div className="font-extrabold text-[#0c1f3f] flex items-center gap-1.5">
              <Bell className="w-4 h-4 text-amber-600" /> Campus Circulars
            </div>
            <div className="space-y-1.5 max-h-36 overflow-y-auto">
              {(dash?.announcements || []).map((a: any) => (
                <div key={a.id} className="p-2 rounded-lg bg-slate-50 border border-slate-200">
                  <div className="font-extrabold text-[#0c1f3f]">{a.title}</div>
                  <p className="text-[11px] text-slate-600 mt-0.5 line-clamp-2">{a.body}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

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
