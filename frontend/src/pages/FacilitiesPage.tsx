import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { BookOpen, Bus, Car, Cross, Landmark, Navigation, Trophy, Utensils } from "lucide-react";
import { api } from "../services/api";

const CATEGORY_ICONS: Record<string, any> = {
  academic: Landmark,
  admin: Landmark,
  food: Utensils,
  medical: Cross,
  parking: Car,
  transport: Bus,
  sports: Trophy,
  facility: BookOpen,
  gate_entry: Navigation,
};

export const FacilitiesPage: React.FC = () => {
  const [entries, setEntries] = useState<any[]>([]);
  const [filter, setFilter] = useState("all");

  useEffect(() => {
    api.getKnowledge("all").then((r) => setEntries(r.entries || [])).catch(() => {});
  }, []);

  const visible = entries.filter((e) => e.category !== "system" && (filter === "all" || e.category === filter));

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-10 space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <span className="text-xs font-extrabold uppercase tracking-wider text-amber-700">Directory</span>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-[#0c1f3f] mt-1">Campus Facilities &amp; Services</h1>
          <p className="text-xs sm:text-sm text-slate-600 mt-1">
            Official Presidency University campus amenities synced with the navigation database.
          </p>
        </div>
        <div className="flex flex-wrap gap-1.5 text-xs">
          {[
            ["all", "All"],
            ["academic", "Academic"],
            ["admin", "Admissions & Admin"],
            ["food", "Food & Mess"],
            ["parking", "Parking"],
            ["medical", "Medical"],
            ["sports", "Sports"],
            ["facility", "Library & ATMs"],
            ["transport", "Buses"],
          ].map(([k, lbl]) => (
            <button
              key={k}
              type="button"
              onClick={() => setFilter(k)}
              className={`px-3 py-1.5 rounded-full font-bold border transition ${
                filter === k
                  ? "bg-[#0c1f3f] text-white border-[#0c1f3f]"
                  : "bg-white text-slate-700 border-slate-200 hover:bg-slate-50"
              }`}
            >
              {lbl}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
        {visible.map((e) => {
          const Icon = CATEGORY_ICONS[e.category] || Landmark;
          return (
            <div key={e.id} className="bg-white border border-slate-200 rounded-2xl p-5 shadow-xs flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between mb-3">
                  <div className="w-10 h-10 rounded-xl bg-amber-50 border border-amber-200 text-[#0c1f3f] flex items-center justify-center">
                    <Icon className="w-5 h-5" />
                  </div>
                  <span className="text-[10px] font-extrabold uppercase px-2.5 py-1 rounded-full bg-slate-100 text-slate-600">
                    {e.category.replace("_", " ")}
                  </span>
                </div>
                <h2 className="font-extrabold text-base text-[#0c1f3f] mb-2">{e.title}</h2>
                <p className="text-xs text-slate-600 leading-relaxed mb-4">{e.content_en}</p>
              </div>
              {e.node_id && (
                <Link
                  to={`/visitor?to=${encodeURIComponent(e.node_id)}`}
                  className="inline-flex items-center justify-center gap-1.5 py-2.5 px-3 rounded-xl bg-[#0c1f3f] hover:bg-[#16325c] text-white text-xs font-extrabold transition"
                >
                  <Navigation className="w-3.5 h-3.5" /> Navigate Here ({e.node_id})
                </Link>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};
