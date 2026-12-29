import React from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Compass, Info } from "lucide-react";
import { NavigationWorkspace } from "../components/NavigationWorkspace";

export const VisitorDashboard: React.FC = () => {
  const [params] = useSearchParams();
  const to = params.get("to") || "AUD";
  const rawFrom = params.get("from");
  const normalizedFrom = rawFrom && rawFrom.toUpperCase() === "F-003" ? "F" : rawFrom;
  const from = normalizedFrom || (to === "F" ? "AUD" : "F");

  return (
    <div className="lg:pb-10">
      <NavigationWorkspace
        initialFrom={from}
        initialTo={to}
        allowIndoor={false}
        roleBanner={
          <div className="pu-navy-grad text-white rounded-xl px-4 py-3 flex flex-wrap items-center justify-between gap-3 shadow-sm">
            <div className="flex items-center gap-2.5">
              <div className="w-9 h-9 rounded-lg bg-amber-500 text-[#0c1f3f] flex items-center justify-center shrink-0">
                <Compass className="w-5 h-5" />
              </div>
              <div>
                <h1 className="font-extrabold text-sm sm:text-base">
                  Visitor Campus Navigation Dashboard
                </h1>
                <p className="text-[11px] text-slate-300">
                  Public Access (No Login Required) · 2D/3D Sync · 6-Language Voice &amp; AI Assistant
                </p>
              </div>
            </div>
            <div className="flex items-center gap-2 text-xs">
              <Link
                to="/facilities"
                className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-white/10 hover:bg-white/20 font-semibold"
              >
                <Info className="w-3.5 h-3.5 text-amber-300" /> Campus Facilities
              </Link>
              <Link
                to="/login"
                className="px-3 py-1.5 rounded-lg bg-amber-500 hover:bg-amber-400 text-[#0c1f3f] font-extrabold"
              >
                Student / Faculty Login
              </Link>
            </div>
          </div>
        }
      />
    </div>
  );
};
