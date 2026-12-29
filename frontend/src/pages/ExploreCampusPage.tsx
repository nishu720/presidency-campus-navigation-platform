import React, { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { Building2, Compass, Navigation, Search } from "lucide-react";
import { CampusMap2D } from "../components/CampusMap2D";
import { CampusMap3D } from "../components/CampusMap3D";
import { api } from "../services/api";
import type { CampusGraphSnapshot } from "../types/campus";

export const ExploreCampusPage: React.FC = () => {
  const [snap, setSnap] = useState<CampusGraphSnapshot | null>(null);
  const [mode, setMode] = useState<"3d" | "2d">("3d");
  const [query, setQuery] = useState("");
  const [cat, setCat] = useState("all");
  const [selectedId, setSelectedId] = useState("FT");

  useEffect(() => {
    api.getGraph().then(setSnap).catch(() => {});
  }, []);

  const filtered = useMemo(() => {
    if (!snap) return [];
    const q = query.trim().toLowerCase();
    return snap.nodes.filter((n) => {
      if (!n.name) return false;
      if (cat !== "all" && n.category !== cat) return false;
      if (!q) return true;
      return n.name.toLowerCase().includes(q) || n.id.toLowerCase().includes(q) || n.description.toLowerCase().includes(q);
    });
  }, [snap, query, cat]);

  const selectedNode = snap?.nodes.find((n) => n.id === selectedId);
  const selectedBld = snap?.buildings.find((b) => b.id === selectedId);

  if (!snap) {
    return <div className="p-10 text-center text-sm font-bold text-[#0c1f3f]">Loading Campus Explorer…</div>;
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-6 space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-[#0c1f3f] flex items-center gap-2">
            <Compass className="w-6 h-6 text-amber-600" /> Explore Presidency University Campus
          </h1>
          <p className="text-xs text-slate-600 mt-0.5">
            Inspect every academic wing, gate, parking zone, fountain plaza, and sports facility in interactive 2D or 3D.
          </p>
        </div>
        <div className="inline-flex rounded-xl bg-white p-1 border border-slate-200 shadow-xs">
          <button
            type="button"
            onClick={() => setMode("3d")}
            className={`px-3.5 py-1.5 rounded-lg text-xs font-extrabold ${
              mode === "3d" ? "bg-[#0c1f3f] text-white" : "text-slate-600"
            }`}
          >
            3D Campus Model
          </button>
          <button
            type="button"
            onClick={() => setMode("2d")}
            className={`px-3.5 py-1.5 rounded-lg text-xs font-extrabold ${
              mode === "2d" ? "bg-[#0c1f3f] text-white" : "text-slate-600"
            }`}
          >
            2D Campus Map
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-8 h-[480px] sm:h-[580px]">
          {mode === "3d" ? (
            <CampusMap3D
              nodes={snap.nodes}
              edges={snap.edges}
              buildings={snap.buildings}
              parkingLots={snap.parking_lots}
              routes={[]}
              activeRouteIndex={0}
              livePos={null}
              onPickNode={setSelectedId}
            />
          ) : (
            <CampusMap2D
              nodes={snap.nodes}
              edges={snap.edges}
              buildings={snap.buildings}
              parkingLots={snap.parking_lots}
              routes={[]}
              activeRouteIndex={0}
              livePos={null}
              sourceId="F"
              destinationId={selectedId}
              onPickNode={setSelectedId}
            />
          )}
        </div>

        <div className="lg:col-span-4 space-y-4">
          {selectedNode && (
            <div className="bg-white border-2 border-amber-400 rounded-xl p-4 shadow-sm space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-[10px] font-extrabold uppercase px-2 py-0.5 rounded bg-[#0c1f3f] text-white">
                  {selectedNode.category.replace("_", " ")}
                </span>
                <span className="text-xs font-bold text-slate-400">Node #{selectedNode.node_num}</span>
              </div>
              <h2 className="font-extrabold text-base text-[#0c1f3f]">{selectedNode.name || selectedNode.id}</h2>
              <p className="text-xs text-slate-600">{selectedNode.description || selectedNode.accessibility_info}</p>
              {selectedBld && (
                <div className="text-[11px] font-semibold text-slate-700 flex items-center gap-2 pt-1">
                  <Building2 className="w-4 h-4 text-amber-600" />
                  {selectedBld.floors} Floors · {selectedBld.has_lift ? "Lift + Stairs" : "Stairs"} · Ramp Access
                </div>
              )}
              <Link
                to={selectedNode.id === "F" ? "/visitor?from=MG&to=F" : `/visitor?to=${encodeURIComponent(selectedNode.id)}`}
                className="mt-2 w-full inline-flex items-center justify-center gap-1.5 py-2 rounded-lg bg-[#0c1f3f] hover:bg-[#16325c] text-white text-xs font-extrabold"
              >
                <Navigation className="w-3.5 h-3.5" />{" "}
                {selectedNode.id === "F"
                  ? "Navigate Here from Main Gate"
                  : "Navigate Here from F Block (Sem Hall 2)"}
              </Link>
            </div>
          )}

          <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-xs space-y-3">
            <div className="flex gap-2">
              <div className="relative flex-1">
                <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-2.5" />
                <input
                  type="text"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder="Search blocks, food, parking…"
                  className="w-full pl-8 pr-2 py-1.5 text-xs border border-slate-300 rounded-lg"
                />
              </div>
              <select
                value={cat}
                onChange={(e) => setCat(e.target.value)}
                className="text-xs border border-slate-300 rounded-lg px-2 py-1.5 font-semibold"
              >
                <option value="all">All</option>
                <option value="academic">Academic</option>
                <option value="admin">Admin</option>
                <option value="food">Food &amp; Mess</option>
                <option value="parking">Parking</option>
                <option value="gate_entry">Gates &amp; Entry</option>
                <option value="sports">Sports</option>
                <option value="medical">Medical</option>
                <option value="facility">Facilities</option>
              </select>
            </div>

            <div className="max-h-72 overflow-y-auto space-y-1.5 pr-1">
              {filtered.map((n) => (
                <button
                  key={n.id}
                  type="button"
                  onClick={() => setSelectedId(n.id)}
                  className={`w-full text-left px-3 py-2 rounded-lg border text-xs transition flex items-center justify-between ${
                    selectedId === n.id
                      ? "bg-amber-50 border-amber-400 font-bold text-[#0c1f3f]"
                      : "bg-slate-50 border-slate-200 hover:bg-slate-100 text-slate-700"
                  }`}
                >
                  <span>{n.name}</span>
                  <span className="text-[10px] font-bold text-slate-400">{n.id}</span>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
