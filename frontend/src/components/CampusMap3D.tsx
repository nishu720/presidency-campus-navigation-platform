import React, { useEffect, useRef, useState } from "react";
import {
  Building2,
  Check,
  Compass,
  Droplets,
  Footprints,
  Landmark,
  Layers,
  MapPin,
  Menu,
  Moon,
  Navigation,
  Sun,
  Sunset,
  X,
} from "lucide-react";
import type { BuildingData, CampusEdge, CampusNode, LivePosition, ParkingLotData, RouteOption } from "../types/campus";

export type TimeOfDay = "day" | "dusk" | "night";
export type CamPreset = "aerial" | "gate" | "avenue" | "front" | "fountain" | "top" | "walk" | "live";

interface CampusMap3DProps {
  nodes: CampusNode[];
  edges: CampusEdge[];
  buildings: BuildingData[];
  parkingLots: ParkingLotData[];
  routes: RouteOption[];
  activeRouteIndex: number;
  livePos: LivePosition | null;
  liveLabel?: string;
  onPickNode: (nodeId: string) => void;
  closePathMode?: boolean;
  onToggleEdge?: (edge: CampusEdge) => void;
  showGraphOverlay?: boolean;
  graphOnly?: boolean;
  showLabels?: boolean;
  useOfficialGround?: boolean;
  visitedNodes?: string[];
  paused?: boolean;
}

declare global {
  interface Window {
    __LEGACY_3D__?: {
      CampusScene3D: any;
      IndoorView: any;
      IndoorRegistry: any;
      syncCampusData: (
        config: any,
        nodesObj: Record<string, [string | null, number, number]>,
        buildingsArr: [string, number, number, number, number, number][],
        parkingArr: [string, number, number, number, number, string, number][]
      ) => void;
    };
  }
}

export const CampusMap3D: React.FC<CampusMap3DProps> = ({
  nodes,
  edges,
  buildings,
  parkingLots,
  routes,
  activeRouteIndex,
  livePos,
  liveLabel = "L Block",
  onPickNode,
  closePathMode = false,
  onToggleEdge,
  showGraphOverlay = false,
  graphOnly = false,
  showLabels = true,
  useOfficialGround = false,
  paused = false,
}) => {
  const hostRef = useRef<HTMLDivElement | null>(null);
  const sceneRef = useRef<any>(null);
  const menuRef = useRef<HTMLDivElement | null>(null);
  const [tod, setTod] = useState<TimeOfDay>("day");
  const [camPreset, setCamPreset] = useState<CamPreset>("aerial");
  const [menuOpen, setMenuOpen] = useState(false);
  const [webglError, setWebglError] = useState<string | null>(null);

  const callbacksRef = useRef({ onPickNode, onToggleEdge, closePathMode });
  callbacksRef.current = { onPickNode, onToggleEdge, closePathMode };

  const edgesRef = useRef<CampusEdge[]>(edges);
  edgesRef.current = edges;

  const buildLegacyGraphAdapter = (curNodes: CampusNode[], curEdges: CampusEdge[]) => {
    const nodesMap: Record<string, [string | null, number, number]> = {};
    const adj: Record<string, { to: string; edgeIdx: number }[]> = {};
    const nodeNum: Record<string, number> = {};

    curNodes.forEach((n) => {
      if (!n || !n.id) return;
      const x = Number(n.x_px);
      const y = Number(n.y_px);
      if (!Number.isFinite(x) || !Number.isFinite(y)) return;
      nodesMap[n.id] = [n.name, x, y];
      adj[n.id] = [];
      nodeNum[n.id] = n.node_num;
    });

    const mappedEdges = curEdges
      .map((e, rawIdx) => ({ e, rawIdx }))
      .filter(({ e }) => e && nodesMap[e.source_id] && nodesMap[e.target_id])
      .map(({ e, rawIdx }, idx) => {
        if (adj[e.source_id]) adj[e.source_id].push({ to: e.target_id, edgeIdx: idx });
        if (!e.is_one_way && adj[e.target_id]) adj[e.target_id].push({ to: e.source_id, edgeIdx: idx });
        return {
          i: idx,
          rawIdx,
          edgeId: e.id,
          a: e.source_id,
          b: e.target_id,
          d: e.distance_m,
          kind: e.pathway_type === "f" ? "f" : "r",
          isAve: e.pathway_type === "ave",
          road: e.road_name,
          closed: e.is_closed || !e.is_accessible || e.maintenance_status !== "open",
        };
      });

    return {
      nodesMap,
      graph: {
        edges: mappedEdges,
        adj,
        nodeNum,
        nameOf: (id: string) => (nodesMap[id] && nodesMap[id][0] ? nodesMap[id][0]! : id),
      },
    };
  };

  useEffect(() => {
    const container = hostRef.current;
    const legacy = window.__LEGACY_3D__;
    if (!container || !legacy || nodes.length === 0) return;

    const { nodesMap, graph } = buildLegacyGraphAdapter(nodes, edges);
    const bArr: [string, number, number, number, number, number][] = buildings.map((b) => [
      b.id,
      b.x_px,
      b.y_px,
      b.width_px,
      b.height_px,
      b.floors,
    ]);
    const pArr: [string, number, number, number, number, string, number][] = parkingLots.map((p) => [
      p.id,
      p.x_px,
      p.y_px,
      p.width_px,
      p.height_px,
      p.vehicle_kind,
      p.fill_ratio,
    ]);

    legacy.syncCampusData(null, nodesMap, bArr, pArr);
    container.innerHTML = "";

    setWebglError(null);
    let sceneInstance: any;
    try {
      sceneInstance = new legacy.CampusScene3D(container, graph, {
        isCloseMode: () => callbacksRef.current.closePathMode,
        onToggleEdge: (edgeIdx: number) => {
          const mapped = graph.edges[edgeIdx];
          const edgeObj = mapped ? (edgesRef.current.find((ed) => ed.id === mapped.edgeId) || edgesRef.current[mapped.rawIdx]) : edgesRef.current[edgeIdx];
          if (edgeObj && callbacksRef.current.onToggleEdge) {
            callbacksRef.current.onToggleEdge(edgeObj);
          }
        },
        onPickBuilding: (id: string) => {
          if (callbacksRef.current.onPickNode) {
            callbacksRef.current.onPickNode(id);
          }
        },
      });
    } catch (err: any) {
      console.error("[CampusMap3D] Initialization error:", err);
      setWebglError(err?.message || "WebGL 3D context unavailable in this browser.");
      return;
    }

    sceneRef.current = sceneInstance;

    const ro = new ResizeObserver(() => {
      sceneInstance._resize();
    });
    ro.observe(container);

    return () => {
      ro.disconnect();
      try {
        sceneInstance.setPaused(true);
        sceneInstance.ctl?.dispose?.();
        sceneInstance.renderer?.forceContextLoss?.();
        sceneInstance.renderer?.dispose?.();
      } catch {
        // ignore cleanup errors
      }
      sceneRef.current = null;
      container.innerHTML = "";
    };
  }, [nodes, buildings, parkingLots]);

  // Sync dynamic edge closures
  useEffect(() => {
    const s = sceneRef.current;
    if (!s) return;
    const { graph } = buildLegacyGraphAdapter(nodes, edges);
    s.graph.edges = graph.edges;
    s.graph.adj = graph.adj;
    s.rebuildGraphOverlay(true);
  }, [edges]);

  // Sync calculated routes (adapting backend visited_order -> legacy visitedOrder)
  useEffect(() => {
    const s = sceneRef.current;
    if (!s) return;
    if (!routes || routes.length === 0) {
      s.drawRoutes(null, [], false);
      return;
    }
    const adapted = routes.map((rt) => ({
      ...rt,
      visitedOrder: rt.visited_order || [],
    }));
    const active = adapted[activeRouteIndex] || adapted[0];
    s.drawRoutes(active, adapted, false);
  }, [routes, activeRouteIndex]);

  useEffect(() => {
    sceneRef.current?.setGraphVisible(showGraphOverlay);
  }, [showGraphOverlay]);

  useEffect(() => {
    sceneRef.current?.setGraphOnly(graphOnly);
  }, [graphOnly]);

  useEffect(() => {
    sceneRef.current?.setLabelsVisible(showLabels);
  }, [showLabels]);

  useEffect(() => {
    sceneRef.current?.setOfficialMapGround(useOfficialGround);
  }, [useOfficialGround]);

  useEffect(() => {
    const s = sceneRef.current;
    if (!s) return;
    if (livePos) {
      s.setLiveBeacon(livePos.x_px, livePos.y_px, true, {
        floor: livePos.floor,
        buildingId: livePos.buildingId,
        label: livePos.label || liveLabel,
      });
    } else {
      s.setLiveBeacon(0, 0, false);
    }
  }, [livePos, liveLabel]);

  // Close collapsible corner menu on outside click or Escape key
  useEffect(() => {
    if (!menuOpen) return;
    const handleOutside = (e: MouseEvent | TouchEvent) => {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
        setMenuOpen(false);
      }
    };
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setMenuOpen(false);
    };
    document.addEventListener("mousedown", handleOutside);
    document.addEventListener("touchstart", handleOutside);
    document.addEventListener("keydown", handleKey);
    return () => {
      document.removeEventListener("mousedown", handleOutside);
      document.removeEventListener("touchstart", handleOutside);
      document.removeEventListener("keydown", handleKey);
    };
  }, [menuOpen]);

  useEffect(() => {
    sceneRef.current?.setPaused(paused);
  }, [paused]);

  if (webglError) {
    return (
      <div className="w-full h-full flex items-center justify-center bg-slate-900 text-white p-6 rounded-xl text-center">
        <div>
          <p className="font-bold text-base mb-1">3D WebGL Unavailable</p>
          <p className="text-xs text-slate-300">{webglError}</p>
        </div>
      </div>
    );
  }

  const camViews: { id: CamPreset; label: string; icon: React.ReactNode; disabled?: boolean }[] = [
    { id: "aerial", label: "Aerial", icon: <Compass className="w-3.5 h-3.5 shrink-0" /> },
    { id: "gate", label: "Main Gate", icon: <Landmark className="w-3.5 h-3.5 shrink-0" /> },
    { id: "avenue", label: "360° Avenue", icon: <Navigation className="w-3.5 h-3.5 shrink-0" /> },
    { id: "front", label: "HR Plaza", icon: <Building2 className="w-3.5 h-3.5 shrink-0" /> },
    { id: "fountain", label: "Fountain", icon: <Droplets className="w-3.5 h-3.5 shrink-0" /> },
    { id: "top", label: "Top View", icon: <Layers className="w-3.5 h-3.5 shrink-0" /> },
    {
      id: "walk",
      label: "Follow Walker",
      icon: <Footprints className="w-3.5 h-3.5 shrink-0" />,
      disabled: routes.length === 0,
    },
  ];

  const todModes: { key: TimeOfDay; label: string; icon: React.ReactNode }[] = [
    { key: "day", label: "Day", icon: <Sun className="w-3.5 h-3.5 shrink-0" /> },
    { key: "dusk", label: "Dusk", icon: <Sunset className="w-3.5 h-3.5 shrink-0" /> },
    { key: "night", label: "Night", icon: <Moon className="w-3.5 h-3.5 shrink-0" /> },
  ];

  const activeControlLabel = camViews.find((v) => v.id === camPreset)?.label || "Aerial";

  return (
    <div className="relative w-full h-full rounded-none lg:rounded-2xl overflow-hidden bg-[#8fb8d6] border-0 lg:border lg:border-slate-200 shadow-sm">
      {/* 3D WebGL Canvas Area */}
      <div ref={hostRef} className="w-full h-full" />

      {/* Top-Left Clickable Live Location Indicator Pill */}
      {livePos && (
        <button
          type="button"
          onClick={() => {
            setCamPreset("live");
            sceneRef.current?.setCameraPreset("live");
          }}
          title={`Center 3D camera on ${livePos.label || liveLabel}`}
          className={`absolute top-3 left-3 z-20 max-w-[calc(100%-8.5rem)] h-9 px-3 rounded-xl border inline-flex items-center gap-2 text-[11px] font-bold shadow-md backdrop-blur-md transition-all duration-200 ${
            camPreset === "live"
              ? "bg-sky-500 text-white border-sky-200"
              : "bg-[#0c1f3f]/90 hover:bg-[#0c1f3f] text-white border-white/20"
          }`}
        >
          <span className="relative flex h-2.5 w-2.5 shrink-0">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-sky-300 opacity-80" />
            <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-sky-400 border border-white/80" />
          </span>
          <MapPin className="w-3.5 h-3.5 shrink-0 text-sky-300" />
          <span className="truncate">{livePos.label || liveLabel}</span>
        </button>
      )}

      {/* Top-Right Collapsible 3D Map Controls Menu (bounded strictly inside map container) */}
      <div ref={menuRef} className="absolute top-3 right-3 z-30 flex flex-col items-end max-w-[calc(100%-1.5rem)]">
        <button
          type="button"
          aria-expanded={menuOpen}
          aria-haspopup="menu"
          aria-controls="campus-3d-map-controls-menu"
          aria-label="Toggle 3D Map Controls Menu"
          onClick={() => setMenuOpen((o) => !o)}
          className={`h-9 px-3 rounded-xl border inline-flex items-center gap-2 text-xs font-bold shadow-lg backdrop-blur-md transition-all duration-200 ${
            menuOpen
              ? "bg-amber-400 text-[#0c1f3f] border-amber-300"
              : "bg-[#0c1f3f]/92 hover:bg-[#16325c] text-white border-white/20"
          }`}
          title={`Map Controls (${activeControlLabel})`}
        >
          {menuOpen ? <X className="w-4 h-4 shrink-0" /> : <Menu className="w-4 h-4 shrink-0" />}
          <span className="hidden sm:inline">Map Controls</span>
        </button>

        {/* Vertical Dropdown Menu with Smooth Open/Close Transition */}
        <div
          id="campus-3d-map-controls-menu"
          role="menu"
          aria-hidden={!menuOpen}
          className={`mt-2 w-52 max-w-[calc(100vw-2rem)] max-h-[calc(100dvh-11rem)] overflow-y-auto rounded-2xl bg-white/95 backdrop-blur-md border border-slate-200 shadow-2xl origin-top-right transition-all duration-200 ${
            menuOpen
              ? "opacity-100 scale-100 translate-y-0 pointer-events-auto"
              : "opacity-0 scale-95 -translate-y-1.5 pointer-events-none"
          }`}
        >
          <div className="px-3.5 py-2.5 bg-[#0c1f3f] text-white flex items-center justify-between border-b border-slate-200/80 rounded-t-2xl">
            <span className="text-xs font-extrabold tracking-wide">Map Controls</span>
            <button
              type="button"
              aria-label="Close Map Controls"
              onClick={() => setMenuOpen(false)}
              className="p-1 rounded-lg hover:bg-white/15 text-slate-200 hover:text-white transition"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          </div>

          <div className="p-1.5 flex flex-col gap-0.5">
            {camViews.map(({ id, label, icon, disabled }) => {
              const active = camPreset === id;
              return (
                <button
                  key={id}
                  role="menuitem"
                  type="button"
                  disabled={disabled}
                  onClick={() => {
                    setCamPreset(id);
                    sceneRef.current?.setCameraPreset(id);
                    setMenuOpen(false);
                  }}
                  className={`w-full h-9 px-3 rounded-xl inline-flex items-center justify-between gap-2 text-xs font-bold transition-all duration-150 disabled:opacity-40 disabled:cursor-not-allowed ${
                    active
                      ? "bg-[#0c1f3f] text-white shadow-xs"
                      : "text-slate-700 hover:bg-slate-100 hover:text-[#0c1f3f]"
                  }`}
                >
                  <span className="inline-flex items-center gap-2.5 min-w-0">
                    <span className={active ? "text-amber-400" : "text-slate-500"}>{icon}</span>
                    <span className="truncate">{label}</span>
                  </span>
                  {active && <Check className="w-3.5 h-3.5 text-amber-400 shrink-0" />}
                </button>
              );
            })}
          </div>
        </div>
      </div>

      {/* Bottom-Left Compact Time-of-Day Switcher */}
      <div
        role="group"
        aria-label="Lighting Mode"
        className="absolute bottom-3 left-3 z-20 flex items-center gap-0.5 p-1 rounded-xl bg-[#0c1f3f]/90 backdrop-blur-md border border-white/15 shadow-md"
      >
        {todModes.map(({ key, label, icon }) => {
          const active = tod === key;
          return (
            <button
              key={key}
              type="button"
              onClick={() => {
                setTod(key);
                sceneRef.current?.setTimeOfDay(key);
              }}
              title={`${label} lighting`}
              className={`h-7 px-2 rounded-lg inline-flex items-center gap-1 text-[11px] font-bold whitespace-nowrap transition-all duration-150 ${
                active
                  ? "bg-amber-400 text-[#0c1f3f] shadow-xs"
                  : "text-slate-100 hover:bg-white/15 hover:text-white"
              }`}
            >
              {icon}
              <span className="hidden sm:inline">{label}</span>
            </button>
          );
        })}
      </div>
    </div>
  );
};
