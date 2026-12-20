import React, { useMemo, useRef, useState } from "react";
import { Layers, Maximize2, ZoomIn, ZoomOut } from "lucide-react";
import type { BuildingData, CampusEdge, CampusNode, LivePosition, ParkingLotData, RouteOption } from "../types/campus";

export type Map2DStyle = "guide" | "schematic" | "satellite";

interface CampusMap2DProps {
  nodes: CampusNode[];
  edges: CampusEdge[];
  buildings: BuildingData[];
  parkingLots: ParkingLotData[];
  routes: RouteOption[];
  activeRouteIndex: number;
  livePos: LivePosition | null;
  liveLabel?: string;
  sourceId: string;
  destinationId: string;
  onPickNode: (nodeId: string) => void;
  closePathMode?: boolean;
  onToggleEdge?: (edge: CampusEdge) => void;
  visitedNodes?: string[];
}

const ROUTE_COLORS = ["#f97316", "#2563eb", "#7c3aed"];

export const CampusMap2D: React.FC<CampusMap2DProps> = ({
  nodes,
  edges,
  buildings,
  parkingLots,
  routes,
  activeRouteIndex,
  livePos,
  liveLabel,
  sourceId,
  destinationId,
  onPickNode,
  closePathMode = false,
  onToggleEdge,
  visitedNodes = [],
}) => {
  const [mapStyle, setMapStyle] = useState<Map2DStyle>("guide");
  const [zoom, setZoom] = useState(1);
  const [pan, setPan] = useState({ x: 0, y: 0 });
  const dragRef = useRef<{ x: number; y: number; px: number; py: number } | null>(null);
  const [hoveredId, setHoveredId] = useState<string | null>(null);

  const nodeMap = useMemo(() => {
    const m: Record<string, CampusNode> = {};
    nodes.forEach((n) => {
      m[n.id] = n;
    });
    return m;
  }, [nodes]);

  const activeRoute = routes[activeRouteIndex] || routes[0] || null;
  const visitedSet = useMemo(() => new Set(visitedNodes), [visitedNodes]);

  const viewBox = useMemo(() => {
    const w = 755 / zoom;
    const h = 1065 / zoom;
    const cx = 377.5 - pan.x;
    const cy = 532.5 - pan.y;
    const vx = Math.max(-100, Math.min(755 - w + 100, cx - w / 2));
    const vy = Math.max(-100, Math.min(1065 - h + 100, cy - h / 2));
    return `${vx} ${vy} ${w} ${h}`;
  }, [zoom, pan]);

  const handlePointerDown = (e: React.PointerEvent<SVGSVGElement>) => {
    if ((e.target as HTMLElement).dataset.clickable) return;
    dragRef.current = { x: e.clientX, y: e.clientY, px: pan.x, py: pan.y };
  };

  const handlePointerMove = (e: React.PointerEvent<SVGSVGElement>) => {
    if (!dragRef.current) return;
    const dx = (e.clientX - dragRef.current.x) / zoom;
    const dy = (e.clientY - dragRef.current.y) / zoom;
    setPan({ x: dragRef.current.px + dx, y: dragRef.current.py + dy });
  };

  const handlePointerUp = () => {
    dragRef.current = null;
  };

  const treePositions = useMemo(() => {
    const pts: [number, number][] = [];
    // Tree rows flanking Main Avenue (y: 295 -> 580)
    for (let y = 295; y <= 575; y += 28) {
      const t = (y - 275) / (599 - 275);
      const cx = 420 + (352 - 420) * t;
      pts.push([cx - 21, y], [cx + 21, y]);
    }
    return pts;
  }, []);

  return (
    <div className="relative w-full h-full bg-slate-100 rounded-xl overflow-hidden border border-slate-200 flex flex-col">
      {/* Top 2D Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-2 px-3 py-2 bg-white border-b border-slate-200 z-10">
        <div className="flex items-center gap-1.5">
          <Layers className="w-4 h-4 text-[#0c1f3f]" />
          <div className="inline-flex rounded-lg bg-slate-100 p-0.5 text-xs font-semibold">
            {(
              [
                ["guide", "Official Guide"],
                ["schematic", "Campus Plan"],
                ["satellite", "Satellite"],
              ] as [Map2DStyle, string][]
            ).map(([key, label]) => (
              <button
                key={key}
                type="button"
                onClick={() => setMapStyle(key)}
                className={`px-2.5 py-1 rounded-md transition ${
                  mapStyle === key ? "bg-[#0c1f3f] text-white shadow-sm" : "text-slate-600 hover:text-slate-900"
                }`}
              >
                {label}
              </button>
            ))}
          </div>
        </div>

        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={() => setZoom((z) => Math.min(3.5, +(z + 0.35).toFixed(2)))}
            className="p-1.5 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-slate-700"
            title="Zoom in"
          >
            <ZoomIn className="w-4 h-4" />
          </button>
          <button
            type="button"
            onClick={() => setZoom((z) => Math.max(0.85, +(z - 0.35).toFixed(2)))}
            className="p-1.5 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-slate-700"
            title="Zoom out"
          >
            <ZoomOut className="w-4 h-4" />
          </button>
          <button
            type="button"
            onClick={() => {
              setZoom(1);
              setPan({ x: 0, y: 0 });
            }}
            className="p-1.5 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-slate-700"
            title="Reset view"
          >
            <Maximize2 className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Map SVG */}
      <div className="relative flex-1 min-h-0 flex items-center justify-center bg-slate-100">
        <svg
          viewBox={viewBox}
          className="w-full h-full touch-none select-none cursor-grab active:cursor-grabbing"
          onPointerDown={handlePointerDown}
          onPointerMove={handlePointerMove}
          onPointerUp={handlePointerUp}
          onPointerLeave={handlePointerUp}
          role="img"
          aria-label="Presidency University 2D Interactive Campus Map"
        >
          {/* Background Layer */}
          <rect width="755" height="1065" fill="#f3f5f8" />
          {mapStyle === "guide" && (
            <>
              <image href="/maps/campus_guide.jpg" width="755" height="1065" />
              <rect width="755" height="1065" fill="#ffffff" opacity="0.22" />
            </>
          )}
          {mapStyle === "satellite" && (
            <>
              <image
                href="/maps/campus_satellite.jpg"
                x="15"
                y="120"
                width="725"
                height="910"
                preserveAspectRatio="xMidYMid slice"
              />
              <rect width="755" height="1065" fill="#0c1f3f" opacity="0.18" />
            </>
          )}
          {mapStyle === "schematic" && (
            <g>
              {/* Campus Boundary */}
              <rect
                x="18"
                y="18"
                width="719"
                height="1029"
                rx="18"
                fill="#f8fafc"
                stroke="#0c1f3f"
                strokeWidth="3.5"
                strokeDasharray="12 6"
              />
              {/* Main External Road */}
              <path
                d="M 35 270 L 386 232 L 555 204 L 745 196 M 395 212 L 398 105 L 445 78"
                fill="none"
                stroke="#94a3b8"
                strokeWidth="18"
                strokeLinecap="round"
              />
              {/* Main Lawn & Central Green */}
              <polygon
                points="440,282 518,300 508,470 472,600 425,622 392,600 400,500 410,400"
                fill="#bbf7d0"
                stroke="#16a34a"
                strokeWidth="1.5"
              />
              <polygon points="395,600 470,600 480,640 440,662 395,640" fill="#bbf7d0" />
              {/* Football Court */}
              <rect x="264" y="343" width="68" height="126" rx="4" fill="#15803d" stroke="#fff" strokeWidth="1.5" />
              <line x1="264" y1="406" x2="332" y2="406" stroke="#fff" strokeWidth="1.2" />
              <circle cx="298" cy="406" r="10" fill="none" stroke="#fff" strokeWidth="1.2" />
              {/* Sports Courts */}
              <polygon
                points="130,540 205,540 205,480 250,480 250,570 268,570 268,618 130,618"
                fill="#dcfce7"
                stroke="#16a34a"
                strokeWidth="1.2"
              />
              <rect x="138" y="560" width="58" height="46" fill="#1d4ed8" stroke="#fff" strokeWidth="1.2" />
              {/* Fountain Circle */}
              <circle cx="352" cy="630" r="32" fill="#e2e8f0" stroke="#64748b" strokeWidth="2" />
              <circle cx="352" cy="630" r="16" fill="#0ea5e9" stroke="#fff" strokeWidth="2" />
              {/* Bus Boarding Pads */}
              <rect x="366" y="485" width="12" height="70" rx="3" fill="#7c3aed" opacity="0.7" />
              <rect x="565" y="222" width="12" height="75" rx="3" fill="#7c3aed" opacity="0.7" />
              {/* Parking Lots */}
              {parkingLots.map((p) => (
                <g key={p.id}>
                  <rect
                    x={p.x_px}
                    y={p.y_px}
                    width={p.width_px}
                    height={p.height_px}
                    rx="4"
                    fill="#cbd5e1"
                    stroke="#475569"
                    strokeWidth="1.5"
                  />
                  <text
                    x={p.x_px + p.width_px / 2}
                    y={p.y_px + p.height_px / 2 + 3}
                    textAnchor="middle"
                    fontSize="8.5"
                    fontWeight="700"
                    fill="#1e293b"
                  >
                    {p.id}
                  </text>
                </g>
              ))}
              {/* Tree Rows */}
              {treePositions.map(([tx, ty], i) => (
                <circle key={i} cx={tx} cy={ty} r="5.5" fill="#22c55e" opacity="0.75" />
              ))}
              {/* Academic & Admin Building Footprints */}
              {buildings.map((b) => (
                <g key={b.id}>
                  <rect
                    x={b.x_px}
                    y={b.y_px}
                    width={b.width_px}
                    height={b.height_px}
                    rx="3"
                    fill="#fef3c7"
                    stroke="#b45309"
                    strokeWidth="1.6"
                    data-clickable="true"
                    className="cursor-pointer hover:fill-amber-200 transition"
                    onClick={() => onPickNode(b.id)}
                  />
                  <text
                    x={b.x_px + b.width_px / 2}
                    y={b.y_px + b.height_px / 2 + 3}
                    textAnchor="middle"
                    fontSize="8.5"
                    fontWeight="800"
                    fill="#0c1f3f"
                    pointerEvents="none"
                  >
                    {b.id}
                  </text>
                </g>
              ))}
            </g>
          )}

          {/* Graph Edges Layer */}
          <g>
            {edges.map((e) => {
              const a = nodeMap[e.source_id];
              const b = nodeMap[e.target_id];
              if (!a || !b) return null;
              const isBad = e.is_closed || !e.is_accessible || e.maintenance_status !== "open";
              return (
                <g key={e.id}>
                  <line
                    x1={a.x_px}
                    y1={a.y_px}
                    x2={b.x_px}
                    y2={b.y_px}
                    stroke={isBad ? "#dc2626" : e.pathway_type === "ave" ? "#0f766e" : "#0284c7"}
                    strokeWidth={isBad ? 5.5 : e.pathway_type === "ave" ? 3.5 : 2.1}
                    strokeOpacity={isBad ? 0.95 : mapStyle === "schematic" ? 0.65 : 0.45}
                    strokeDasharray={isBad ? "7 5" : undefined}
                    data-clickable={closePathMode ? "true" : undefined}
                    className={closePathMode ? "cursor-pointer hover:stroke-amber-500" : undefined}
                    onClick={() => {
                      if (closePathMode && onToggleEdge) onToggleEdge(e);
                    }}
                  />
                  {isBad && (
                    <circle
                      cx={(a.x_px + b.x_px) / 2}
                      cy={(a.y_px + b.y_px) / 2}
                      r="7"
                      fill="#dc2626"
                      stroke="#fff"
                      strokeWidth="1.5"
                    />
                  )}
                </g>
              );
            })}
          </g>

          {/* Visited Nodes Highlight (Admin DSA / Algorithm Exploration) */}
          {visitedNodes.length > 0 && (
            <g>
              {visitedNodes.map((nid) => {
                const n = nodeMap[nid];
                if (!n) return null;
                return (
                  <circle
                    key={`vis-${nid}`}
                    cx={n.x_px}
                    cy={n.y_px}
                    r="9"
                    fill="#eab308"
                    opacity="0.45"
                  />
                );
              })}
            </g>
          )}

          {/* Non-active Alternative Routes */}
          {routes.map((rt, idx) => {
            if (rt === activeRoute) return null;
            const pts = rt.path
              .map((id) => nodeMap[id])
              .filter(Boolean)
              .map((n) => `${n.x_px},${n.y_px}`)
              .join(" ");
            return (
              <polyline
                key={`alt-${idx}`}
                points={pts}
                fill="none"
                stroke={ROUTE_COLORS[idx] || "#2563eb"}
                strokeWidth="5"
                strokeOpacity="0.6"
                strokeDasharray={idx === 1 ? "9 5" : "4 4"}
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            );
          })}

          {/* Active Route Highlight */}
          {activeRoute && (
            <g>
              <polyline
                points={activeRoute.path
                  .map((id) => nodeMap[id])
                  .filter(Boolean)
                  .map((n) => `${n.x_px},${n.y_px}`)
                  .join(" ")}
                fill="none"
                stroke="#ffffff"
                strokeWidth="12"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
              <polyline
                points={activeRoute.path
                  .map((id) => nodeMap[id])
                  .filter(Boolean)
                  .map((n) => `${n.x_px},${n.y_px}`)
                  .join(" ")}
                fill="none"
                stroke={ROUTE_COLORS[activeRouteIndex] || "#f97316"}
                strokeWidth="7"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </g>
          )}

          {/* Named Landmarks & Interactive Dots */}
          <g>
            {nodes
              .filter((n) => n.name)
              .map((n) => {
                const isSrc = n.id === sourceId;
                const isDst = n.id === destinationId;
                const isHover = hoveredId === n.id;
                const fill = isSrc
                  ? "#0f766e"
                  : isDst
                  ? "#dc2626"
                  : n.is_restricted
                  ? "#64748b"
                  : "#ffffff";
                const r = isSrc || isDst ? 11 : isHover ? 8 : 5.5;
                return (
                  <g
                    key={n.id}
                    data-clickable="true"
                    className="cursor-pointer"
                    onClick={() => onPickNode(n.id)}
                    onMouseEnter={() => setHoveredId(n.id)}
                    onMouseLeave={() => setHoveredId(null)}
                  >
                    <circle
                      cx={n.x_px}
                      cy={n.y_px}
                      r={r}
                      fill={fill}
                      stroke="#0c1f3f"
                      strokeWidth={isSrc || isDst ? 2.5 : 1.7}
                    />
                    {(isSrc || isDst) && (
                      <text
                        x={n.x_px}
                        y={n.y_px + 4}
                        textAnchor="middle"
                        fontSize="11"
                        fontWeight="800"
                        fill="#ffffff"
                        pointerEvents="none"
                      >
                        {isSrc ? "A" : "B"}
                      </text>
                    )}
                    {(isHover || isSrc || isDst || mapStyle === "schematic" || visitedSet.has(n.id)) && (
                      <g pointerEvents="none">
                        <rect
                          x={n.x_px + 9}
                          y={n.y_px - 10}
                          width={Math.min(180, (n.name?.length || 4) * 5.8 + 14)}
                          height="17"
                          rx="4"
                          fill="#0c1f3f"
                          opacity="0.9"
                        />
                        <text x={n.x_px + 15} y={n.y_px + 1.5} fontSize="9.5" fontWeight="700" fill="#ffffff">
                          {n.name}
                        </text>
                      </g>
                    )}
                  </g>
                );
              })}
          </g>

          {/* Live GPS / L Block First Floor / Simulate Walk Beacon */}
          {livePos && (() => {
            const liveBld = livePos.buildingId
              ? buildings.find((b) => b.id === livePos.buildingId)
              : null;
            const pillText = livePos.label || liveLabel || "YOU";
            const isDetailed = pillText.length > 8;
            const pillW = isDetailed ? Math.max(150, Math.min(235, pillText.length * 5.3 + 20)) : 38;
            const pillX = Math.max(8, Math.min(755 - pillW - 8, livePos.x_px - pillW / 2));
            const pillY = liveBld ? liveBld.y_px - 24 : livePos.y_px - 36;
            const floorBadge = typeof livePos.floor === "number" ? (livePos.floor === 0 ? "GF" : `${livePos.floor}F`) : null;

            return (
              <g pointerEvents="none">
                {/* Highlight exact building interior & floor outline when inside a building */}
                {liveBld && (
                  <g>
                    <rect
                      x={liveBld.x_px}
                      y={liveBld.y_px}
                      width={liveBld.width_px}
                      height={liveBld.height_px}
                      rx="4"
                      fill="#0284c7"
                      fillOpacity="0.16"
                      stroke="#0284c7"
                      strokeWidth="2.5"
                    />
                    <rect
                      x={liveBld.x_px + 3.5}
                      y={liveBld.y_px + 3.5}
                      width={Math.max(8, liveBld.width_px - 7)}
                      height={Math.max(8, liveBld.height_px - 7)}
                      rx="2"
                      fill="none"
                      stroke="#38bdf8"
                      strokeWidth="1.4"
                      strokeDasharray="3 2"
                    />
                    {floorBadge && (
                      <g>
                        <rect
                          x={liveBld.x_px + liveBld.width_px - 17}
                          y={liveBld.y_px + 2}
                          width="15"
                          height="11"
                          rx="3"
                          fill="#0c1f3f"
                        />
                        <text
                          x={liveBld.x_px + liveBld.width_px - 9.5}
                          y={liveBld.y_px + 9.5}
                          textAnchor="middle"
                          fontSize="7"
                          fontWeight="800"
                          fill="#fbbf24"
                        >
                          {floorBadge}
                        </text>
                      </g>
                    )}
                  </g>
                )}

                <circle cx={livePos.x_px} cy={livePos.y_px} r="22" fill="#0284c7" opacity="0.24">
                  <animate attributeName="r" values="13;26;13" dur="2.1s" repeatCount="indefinite" />
                  <animate attributeName="opacity" values="0.42;0.08;0.42" dur="2.1s" repeatCount="indefinite" />
                </circle>
                <circle cx={livePos.x_px} cy={livePos.y_px} r="7.5" fill="#0284c7" stroke="#ffffff" strokeWidth="2.5" />
                <line
                  x1={livePos.x_px}
                  y1={livePos.y_px - 7}
                  x2={livePos.x_px}
                  y2={pillY + 18}
                  stroke="#0284c7"
                  strokeWidth="1.5"
                />
                <rect
                  x={pillX}
                  y={pillY}
                  width={pillW}
                  height="18"
                  rx="6"
                  fill="#0284c7"
                  stroke="#ffffff"
                  strokeWidth="1.4"
                />
                <text
                  x={pillX + pillW / 2}
                  y={pillY + 12}
                  textAnchor="middle"
                  fontSize="8.8"
                  fontWeight="800"
                  fill="#ffffff"
                >
                  {pillText}
                </text>
              </g>
            );
          })()}
        </svg>

        {/* Legend Overlay */}
        <div className="hidden sm:flex absolute bottom-32 lg:bottom-2.5 left-2.5 bg-white/95 backdrop-blur border border-slate-200 rounded-lg px-2.5 py-1 text-[10px] sm:text-[11px] font-medium text-slate-700 shadow-sm flex-wrap items-center gap-2.5">
          <span className="inline-flex items-center gap-1">
            <span className="w-3 h-1.5 rounded bg-[#f97316] inline-block" /> Shortest
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="w-3 h-1.5 rounded bg-[#2563eb] inline-block" /> Fastest / Alt 1
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="w-3 h-1.5 rounded bg-[#7c3aed] inline-block" /> Alt 2
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="w-3 h-1.5 rounded bg-[#dc2626] inline-block" /> Closed / Damaged
          </span>
        </div>
      </div>
    </div>
  );
};
