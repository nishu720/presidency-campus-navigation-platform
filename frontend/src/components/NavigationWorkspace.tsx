import React, { useEffect, useMemo, useRef, useState } from "react";
import {
  ArrowUpDown,
  Bot,
  Building2,
  ChevronDown,
  ChevronUp,
  Clock,
  Compass,
  Footprints,
  Globe2,
  LocateFixed,
  MapPin,
  Mic,
  Navigation,
  Play,
  Route as RouteIcon,
  Search,
  ShieldAlert,
  SlidersHorizontal,
  Square,
  Star,
  Volume2,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { LANGUAGES, UI_TEXT } from "../i18n/translations";
import { api } from "../services/api";
import type {
  AlgoType,
  CampusGraphSnapshot,
  CampusNode,
  LanguageCode,
  LivePosition,
  RouteOption,
  RouteResponse,
  TimeSlotType,
  WeatherType,
  WeightMode,
} from "../types/campus";
import { CampusMap2D } from "./CampusMap2D";
import { CampusMap3D } from "./CampusMap3D";
import { ChatbotPanel } from "./ChatbotPanel";
import { Indoor3DModal } from "./Indoor3DModal";
import { VoiceAssistantWidget } from "./VoiceAssistantWidget";

interface NavigationWorkspaceProps {
  initialFrom?: string;
  initialTo?: string;
  allowIndoor?: boolean;
  onAddFavorite?: (nodeId: string, name: string) => void;
  favoriteIds?: Set<string>;
  onRouteComputed?: () => void;
  roleBanner?: React.ReactNode;
}

const ROUTE_BADGES = [
  { color: "#f97316", bg: "bg-orange-50 border-orange-300 text-orange-800" },
  { color: "#2563eb", bg: "bg-blue-50 border-blue-300 text-blue-800" },
  { color: "#7c3aed", bg: "bg-purple-50 border-purple-300 text-purple-800" },
];

export const NavigationWorkspace: React.FC<NavigationWorkspaceProps> = ({
  initialFrom = "F",
  initialTo = "AUD",
  allowIndoor = true,
  onAddFavorite,
  favoriteIds,
  onRouteComputed,
  roleBanner,
}) => {
  const { user, language, isEnglishLocked, setLanguage } = useAuth();
  const canUseIndoor = allowIndoor && Boolean(user);
  const englishOnly = isEnglishLocked;
  const activeLang: LanguageCode = englishOnly ? "en" : language;
  const ui = UI_TEXT[activeLang];

  const [graphData, setGraphData] = useState<CampusGraphSnapshot | null>(null);
  const [loadingGraph, setLoadingGraph] = useState(true);
  const [graphErr, setGraphErr] = useState<string | null>(null);

  const normalizeOrigin = (id: string) => (id.trim().toUpperCase() === "F-003" ? "F" : id);
  const [fromId, setFromId] = useState(() => normalizeOrigin(initialFrom));
  const [toId, setToId] = useState(initialTo);
  const [mapMode, setMapMode] = useState<"3d" | "2d">("3d");
  const [algo, setAlgo] = useState<AlgoType>("dijkstra");
  const [weightMode, setWeightMode] = useState<WeightMode>("distance");
  const [congestion, setCongestion] = useState(15);
  const [weather, setWeather] = useState<WeatherType>("clear");
  const [timeSlot, setTimeSlot] = useState<TimeSlotType>("offpeak");
  const [searchFilter, setSearchFilter] = useState("");

  const [routeResp, setRouteResp] = useState<RouteResponse | null>(null);
  const [activeRouteIdx, setActiveRouteIdx] = useState(0);
  const [routingBusy, setRoutingBusy] = useState(false);

  // 3D toggles
  const [showLabels, setShowLabels] = useState(true);
  const [showGraphOverlay, setShowGraphOverlay] = useState(false);
  const [useOfficialGround, setUseOfficialGround] = useState(false);

  // Live GPS & Simulation (defaults to F Block – Seminar Hall 2 across roles; visitors stay strictly outdoors)
  const [liveMode, setLiveMode] = useState<"off" | "gps" | "sim">("off");
  const [livePos, setLivePos] = useState<LivePosition | null>(null);
  const [liveStatus, setLiveStatus] = useState("You are here – F Block, Seminar Hall 2");
  const [srcIndoorExit, setSrcIndoorExit] = useState<any | null>(null);
  const [dstIndoorInfo, setDstIndoorInfo] = useState<any | null>(null);
  const [dstRoomId, setDstRoomId] = useState<string>("");
  const gpsWatchRef = useRef<number | null>(null);
  const simRafRef = useRef<number>(0);

  // Modals & Mobile-first Floating Sheets
  const [indoorState, setIndoorState] = useState<{
    open: boolean;
    bid: string;
    fromRoomId?: string;
    roomId?: string;
    mode: "auto" | "stairs" | "lift";
  }>({ open: false, bid: "D", mode: "auto" });
  const [tourOpen, setTourOpen] = useState(false);
  const [sheetExpanded, setSheetExpanded] = useState(false);
  const [mobileOverlay, setMobileOverlay] = useState<"none" | "chat" | "voice">("none");
  const [speakerEnabled, setSpeakerEnabled] = useState(true);
  const [lastSpoken, setLastSpoken] = useState<{ text: string; lang: LanguageCode }>({ text: "", lang: activeLang });
  const [botProcessing, setBotProcessing] = useState(false);
  const [externalBotQuery, setExternalBotQuery] = useState<{ text: string; ts: number } | null>(null);

  const pickStageRef = useRef<"from" | "to">("from");

  useEffect(() => {
    let active = true;
    api
      .getGraph()
      .then((snap) => {
        if (!active) return;
        setGraphData(snap);
        setLoadingGraph(false);
      })
      .catch((e) => {
        if (!active) return;
        setGraphErr(e.message || "Failed to load campus map database.");
        setLoadingGraph(false);
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    setFromId(normalizeOrigin(initialFrom));
    setToId(initialTo);
  }, [initialFrom, initialTo]);

  const nodeMap = useMemo(() => {
    const m: Record<string, CampusNode> = {};
    graphData?.nodes.forEach((n) => {
      m[n.id] = n;
    });
    return m;
  }, [graphData]);

  const mainGateId = useMemo(
    () => (nodeMap["MG"] ? "MG" : nodeMap["EX"] ? "EX" : nodeMap["G2"] ? "G2" : "AUD"),
    [nodeMap]
  );

  // Normalize missing query/default node IDs cleanly if optional gate/landmark nodes vary in DB
  useEffect(() => {
    if (!graphData || graphData.nodes.length === 0) return;
    if (!nodeMap[fromId]) {
      setFromId(nodeMap["F"] ? "F" : mainGateId);
    }
    if (!nodeMap[toId]) {
      setToId(toId === "MG" ? mainGateId : nodeMap["AUD"] ? "AUD" : graphData.nodes[0].id);
    }
  }, [graphData, nodeMap, mainGateId]);

  // Default live location anchor strictly derived from Building "F" Seminar Hall 2 (F-003) database coordinates
  const liveDefaultBuilding = useMemo(
    () => (graphData?.buildings || []).find((b) => b.id === "F") || null,
    [graphData]
  );
  const liveDefaultNode = useMemo(() => nodeMap["F"] || null, [nodeMap]);

  const effectiveLivePos: LivePosition | null = useMemo(() => {
    if (liveMode !== "off" && livePos) return livePos;
    if (canUseIndoor && liveDefaultBuilding) {
      return {
        x_px: liveDefaultBuilding.x_px + liveDefaultBuilding.width_px / 2,
        y_px: liveDefaultBuilding.y_px + liveDefaultBuilding.height_px / 2,
        buildingId: liveDefaultBuilding.id,
        floor: 0,
        indoorRoomId: "F-003",
        indoorNodeId: "C0_1",
        locationType: "indoor",
        label: "You are here – F Block, Seminar Hall 2",
      };
    }
    if (!canUseIndoor && (liveDefaultNode || liveDefaultBuilding)) {
      // Strictly outdoor anchor at F Block entrance plaza (no indoor node, floor badge, or cutaway exposed to visitors)
      return {
        x_px: liveDefaultNode?.x_px ?? (liveDefaultBuilding ? liveDefaultBuilding.x_px + liveDefaultBuilding.width_px + 10 : 188),
        y_px: liveDefaultNode?.y_px ?? (liveDefaultBuilding ? liveDefaultBuilding.y_px + liveDefaultBuilding.height_px / 2 : 795),
        locationType: "outdoor",
        label: "You are here – F Block, Seminar Hall 2",
      };
    }
    return null;
  }, [liveMode, livePos, liveDefaultBuilding, liveDefaultNode, canUseIndoor]);

  const activeLiveLabel =
    liveMode === "gps"
      ? "Live GPS"
      : liveMode === "sim"
      ? "Walk Sim"
      : effectiveLivePos?.label || (canUseIndoor ? "F Block, Seminar Hall 2 config required" : "You are here – F Block, Seminar Hall 2");

  const buildingIds = useMemo(() => new Set(graphData?.buildings.map((b) => b.id) || []), [graphData]);

  // Fetch verified indoor exit leg ONLY for authenticated non-visitor roles (F Block Sem Hall 2 or L Block 1st Floor)
  useEffect(() => {
    if (!canUseIndoor || !graphData || (fromId !== "F" && fromId !== "L") || !buildingIds.has(fromId)) {
      setSrcIndoorExit(null);
      return;
    }
    let active = true;
    const srcRoom = fromId === "F" ? "F-003" : "L-103";
    api
      .computeIndoorRoute({ building_id: fromId, from_id: srcRoom, to_id: "ENT", mode: "auto" })
      .then((res) => {
        if (active) setSrcIndoorExit(res);
      })
      .catch(() => {
        if (active) setSrcIndoorExit(null);
      });
    return () => {
      active = false;
    };
  }, [graphData, fromId, buildingIds, canUseIndoor]);

  // Reset optional destination floor/room whenever destination building changes
  useEffect(() => {
    setDstRoomId("");
  }, [toId]);

  // Fetch destination building rooms & indoor leg ONLY for authenticated non-visitor roles
  useEffect(() => {
    if (!canUseIndoor || !graphData || !buildingIds.has(toId)) {
      setDstIndoorInfo(null);
      return;
    }
    let active = true;
    const probeRoom = dstRoomId || `${toId}-101`;
    api
      .computeIndoorRoute({ building_id: toId, from_id: "ENT", to_id: probeRoom, mode: "auto" })
      .then((res) => {
        if (active) setDstIndoorInfo(res);
      })
      .catch(() => {
        if (active) setDstIndoorInfo(null);
      });
    return () => {
      active = false;
    };
  }, [graphData, toId, dstRoomId, buildingIds, canUseIndoor]);

  const groupedLocations = useMemo(() => {
    const named = (graphData?.nodes || []).filter((n) => n.name && !n.is_restricted);
    const q = searchFilter.trim().toLowerCase();
    const filtered = q
      ? named.filter((n) => n.name!.toLowerCase().includes(q) || n.id.toLowerCase().includes(q))
      : named;

    const groups: Record<string, CampusNode[]> = {
      "Gates & Entry Points": [],
      "Parking & Transport": [],
      "Academic Blocks": [],
      "Admin & Admissions": [],
      "Food, Medical & Facilities": [],
      "Sports & Grounds": [],
    };
    filtered.forEach((n) => {
      if (n.category === "gate_entry") groups["Gates & Entry Points"].push(n);
      else if (n.category === "parking" || n.category === "transport") groups["Parking & Transport"].push(n);
      else if (n.category === "academic") groups["Academic Blocks"].push(n);
      else if (n.category === "admin") groups["Admin & Admissions"].push(n);
      else if (n.category === "sports") groups["Sports & Grounds"].push(n);
      else groups["Food, Medical & Facilities"].push(n);
    });
    return groups;
  }, [graphData, searchFilter]);

  const runNavigation = async (src = fromId, dst = toId, lang = activeLang, record = true) => {
    if (!graphData || !src || !dst || src === dst) return;
    setRoutingBusy(true);
    try {
      const apiSource = !canUseIndoor && src === "F" ? "F-003" : src;
      const resp = await api.computeRoute({
        source_id: apiSource,
        destination_id: dst,
        algo,
        weight_mode: weightMode,
        congestion,
        weather,
        time_slot: timeSlot,
        language: englishOnly ? "en" : lang,
        record_history: record,
      });
      setRouteResp(resp);
      setActiveRouteIdx(0);
      if (record && onRouteComputed) onRouteComputed();
    } catch (err: any) {
      setRouteResp({
        found: false,
        source_id: src,
        source_name: nodeMap[src]?.name || src,
        destination_id: dst,
        destination_name: nodeMap[dst]?.name || dst,
        routes: [],
        message: err.message || "Routing failed.",
        ml_benchmark: graphData.ml_benchmark,
      });
    } finally {
      setRoutingBusy(false);
    }
  };

  useEffect(() => {
    if (graphData && fromId && toId && fromId !== toId) {
      runNavigation(fromId, toId, activeLang, false);
    }
  }, [graphData, fromId, toId, algo, weightMode, congestion, weather, timeSlot, activeLang]);

  const stopTracking = () => {
    if (gpsWatchRef.current !== null && navigator.geolocation) {
      navigator.geolocation.clearWatch(gpsWatchRef.current);
      gpsWatchRef.current = null;
    }
    cancelAnimationFrame(simRafRef.current);
    setLiveMode("off");
    setLivePos(null);
    setLiveStatus("You are here – F Block, Seminar Hall 2");
  };

  const startGPS = () => {
    stopTracking();
    if (!navigator.geolocation || !graphData) {
      setLiveStatus("Geolocation unavailable. Use Simulate Walk.");
      return;
    }
    setLiveMode("gps");
    setLiveStatus("Acquiring live GPS…");
    const b = graphData.config.gpsBounds;
    gpsWatchRef.current = navigator.geolocation.watchPosition(
      (pos) => {
        const u = (pos.coords.longitude - b.lonW) / (b.lonE - b.lonW);
        const v = (b.latN - pos.coords.latitude) / (b.latN - b.latS);
        let px: number, py: number, msg: string;
        if (u < -0.2 || u > 1.2 || v < -0.2 || v > 1.2) {
          if (canUseIndoor && liveDefaultBuilding) {
            px = liveDefaultBuilding.x_px + liveDefaultBuilding.width_px / 2;
            py = liveDefaultBuilding.y_px + liveDefaultBuilding.height_px / 2;
            setLivePos({
              x_px: px,
              y_px: py,
              buildingId: "F",
              floor: 0,
              indoorRoomId: "F-003",
              locationType: "indoor",
              label: "You are here – F Block, Seminar Hall 2",
            });
            setLiveStatus(`Off-campus GPS (±${Math.round(pos.coords.accuracy)}m) → F Block, Seminar Hall 2`);
          } else {
            const outdoorNode = liveDefaultNode || nodeMap["F"];
            px = outdoorNode ? outdoorNode.x_px : 188;
            py = outdoorNode ? outdoorNode.y_px : 795;
            const lbl = "You are here – F Block, Seminar Hall 2";
            setLivePos({ x_px: px, y_px: py, locationType: "outdoor", label: lbl });
            setLiveStatus(`Off-campus GPS (±${Math.round(pos.coords.accuracy)}m) → F Block, Seminar Hall 2`);
          }
          return;
        }
        px = Math.max(40, Math.min(715, u * 755));
        py = Math.max(40, Math.min(1025, v * 1065));
        msg = `Live GPS (±${Math.round(pos.coords.accuracy)}m)`;
        setLivePos({ x_px: px, y_px: py, locationType: "outdoor", label: "Live GPS" });
        setLiveStatus(msg);
      },
      (err) => {
        stopTracking();
        setLiveStatus(`GPS error: ${err.message}.`);
      },
      { enableHighAccuracy: true, maximumAge: 3000 }
    );
  };

  const startSimWalk = (routeOverride?: RouteOption) => {
    stopTracking();
    const active = routeOverride || routeResp?.routes[activeRouteIdx] || routeResp?.routes[0];
    if (!active || active.path.length < 2) return;

    const pts = active.path.map((id) => nodeMap[id]).filter(Boolean);
    if (pts.length < 2) return;
    const segLens: number[] = [];
    let totalPx = 0;
    for (let i = 0; i < pts.length - 1; i++) {
      const len = Math.hypot(pts[i + 1].x_px - pts[i].x_px, pts[i + 1].y_px - pts[i].y_px);
      segLens.push(len);
      totalPx += len;
    }

    setLiveMode("sim");
    let dist = 0;
    let lastTs = performance.now();
    const speedPxPerSec = Math.max(28, totalPx / 11);

    const step = (now: number) => {
      const dt = Math.min(0.1, (now - lastTs) / 1000);
      lastTs = now;
      dist = Math.min(totalPx, dist + dt * speedPxPerSec);

      let rem = dist, seg = 0;
      while (seg < segLens.length - 1 && rem > segLens[seg]) {
        rem -= segLens[seg];
        seg++;
      }
      const frac = segLens[seg] > 0 ? rem / segLens[seg] : 1;
      const x_px = pts[seg].x_px + (pts[seg + 1].x_px - pts[seg].x_px) * frac;
      const y_px = pts[seg].y_px + (pts[seg + 1].y_px - pts[seg].y_px) * frac;
      setLivePos({ x_px, y_px, locationType: "outdoor", label: "Walk Sim" });

      const remM = Math.max(0, Math.round((totalPx - dist) * 1.2));
      if (dist >= totalPx - 0.1) {
        setLiveStatus(`✅ Arrived at ${nodeMap[pts[pts.length - 1].id]?.name || pts[pts.length - 1].id}!`);
        return;
      }
      setLiveStatus(`Walk Sim · ${remM} m left`);
      simRafRef.current = requestAnimationFrame(step);
    };
    simRafRef.current = requestAnimationFrame(step);
  };

  useEffect(() => () => stopTracking(), []);

  const handlePickMapNode = (id: string) => {
    if (!nodeMap[id]) return;
    if (pickStageRef.current === "from") {
      setFromId(id);
      pickStageRef.current = "to";
    } else {
      if (id === fromId) return;
      setToId(id);
      pickStageRef.current = "from";
    }
  };

  const activeRoute: RouteOption | null = routeResp?.routes?.[activeRouteIdx] || routeResp?.routes?.[0] || null;

  // Reset buffered speech whenever language changes so old language audio cannot replay
  useEffect(() => {
    setLastSpoken({ text: "", lang: activeLang });
  }, [activeLang]);

  const speakCurrentDirections = () => {
    if (!activeRoute) return;
    const summary = activeRoute.speech_summary || activeRoute.summary_text;
    const stepSpeech = activeRoute.directions
      .map((d, i) => `${i + 1}. ${d.speech_text || d.localized_text}`)
      .join(". ");
    setLastSpoken({ text: `${summary} ${stepSpeech}`, lang: activeLang });
  };

  if (loadingGraph) {
    return (
      <div className="min-h-[60vh] flex items-center justify-center text-sm font-bold text-[#0c1f3f]">
        Loading Presidency University Campus Map &amp; Graph Engine…
      </div>
    );
  }

  if (graphErr || !graphData) {
    return (
      <div className="max-w-xl mx-auto my-10 p-6 rounded-xl bg-red-50 border border-red-200 text-red-800 text-sm">
        <p className="font-bold mb-1">Campus Database Connection Error</p>
        <p>{graphErr || "Unable to fetch graph."}</p>
      </div>
    );
  }

  const gateShortcutId = nodeMap["MG"] ? "MG" : nodeMap["EX"] ? "EX" : nodeMap["G2"] ? "G2" : "MG";
  const emergencyPlaces = [
    { id: "MED", label: "Medical", color: "bg-red-50 text-red-700 border-red-200" },
    { id: gateShortcutId, label: "Main Gate", color: "bg-slate-100 text-slate-800 border-slate-300" },
    { id: "ADM", label: "Admissions", color: "bg-amber-50 text-amber-800 border-amber-200" },
    { id: "LIB", label: "Library", color: "bg-indigo-50 text-indigo-800 border-indigo-200" },
    { id: "FOOD1", label: "Food", color: "bg-orange-50 text-orange-800 border-orange-200" },
    { id: "VP", label: "Parking", color: "bg-emerald-50 text-emerald-800 border-emerald-200" },
  ];

  const routeFormBlock = (
    <div className="space-y-3.5">
      {/* 1. Campus Route Finder Heading */}
      <div className="flex items-center justify-between gap-2 pb-2 border-b border-slate-100">
        <h2 className="text-sm font-extrabold text-[#0c1f3f] flex items-center gap-2">
          <Compass className="w-4 h-4 text-amber-600 shrink-0" />
          <span>Campus Route Finder</span>
        </h2>
        <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-sky-50 border border-sky-200 text-sky-800 text-[10px] font-bold shrink-0">
          <span className="w-1.5 h-1.5 rounded-full bg-sky-500 animate-pulse" />
          {!canUseIndoor
            ? "Live: F Block · Sem Hall 2 · Outdoor Only"
            : effectiveLivePos
            ? "Live: F Block · Sem Hall 2"
            : "F Block Data Missing"}
        </span>
      </div>

      {/* 2. Search / Filter Places Field */}
      <div className="relative">
        <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
        <input
          type="text"
          aria-label="Search or filter campus places"
          value={searchFilter}
          onChange={(e) => setSearchFilter(e.target.value)}
          placeholder="Search blocks, gates, parking, labs…"
          className="w-full h-9 text-xs border border-slate-300 rounded-xl pl-8 pr-8 bg-slate-50 focus:bg-white focus:border-[#0c1f3f] focus:ring-2 focus:ring-[#0c1f3f]/15 outline-none transition"
        />
        {searchFilter && (
          <button
            type="button"
            aria-label="Clear place search"
            onClick={() => setSearchFilter("")}
            className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-700"
          >
            <X className="w-3.5 h-3.5" />
          </button>
        )}
      </div>

      <div className="space-y-2.5 text-xs">
        {/* 3. Starting Location (From) */}
        <div>
          <div className="flex items-center justify-between gap-2 mb-1">
            <span className="font-bold text-slate-700">{ui.fromLabel}</span>
            {canUseIndoor && fromId === "F" ? (
              <button
                type="button"
                onClick={() => setIndoorState({ open: true, bid: "F", fromRoomId: "F-003", roomId: "ENT", mode: "auto" })}
                className="inline-flex items-center gap-1 text-[10px] font-bold text-sky-700 bg-sky-50 hover:bg-sky-100 border border-sky-200 px-2 py-0.5 rounded-full transition"
                title="View your starting location inside F Block, Seminar Hall 2 (F-003) in 3D"
              >
                <LocateFixed className="w-3 h-3" /> Indoor: Sem Hall 2 (F-003)
              </button>
            ) : canUseIndoor && fromId === "L" ? (
              <button
                type="button"
                onClick={() => setIndoorState({ open: true, bid: "L", fromRoomId: "L-103", roomId: "ENT", mode: "auto" })}
                className="inline-flex items-center gap-1 text-[10px] font-bold text-sky-700 bg-sky-50 hover:bg-sky-100 border border-sky-200 px-2 py-0.5 rounded-full transition"
                title="View your starting location inside L Block, First Floor in 3D"
              >
                <LocateFixed className="w-3 h-3" /> Indoor: 1st Floor (L-103)
              </button>
            ) : fromId !== "F" && liveDefaultNode ? (
              <button
                type="button"
                onClick={() => {
                  if (toId === "F") setToId(fromId);
                  setFromId("F");
                }}
                className="inline-flex items-center gap-1 text-[10px] font-bold text-[#0c1f3f] hover:text-sky-700 underline underline-offset-2"
              >
                Use F Block (Sem Hall 2)
              </button>
            ) : null}
          </div>
          {canUseIndoor && !liveDefaultBuilding ? (
            <div className="mb-1.5 p-2 rounded-lg bg-amber-50 border border-amber-200 text-[11px] text-amber-900">
              Building metadata for <b>F Block</b> is unavailable in the database. Configure F Block footprint to anchor Seminar Hall 2 live positioning.
            </div>
          ) : (
            <div className="mb-1.5 flex flex-wrap items-center gap-1.5 text-[10px] font-semibold text-slate-500">
              <span className="px-1.5 py-0.5 rounded bg-slate-100 text-slate-700 border border-slate-200">
                {!canUseIndoor
                  ? fromId === "F"
                    ? "Logical Origin: Seminar Hall 2 (F-003) → F Block Outdoor Entrance"
                    : `Start Type: Outdoor Campus (${nodeMap[fromId]?.category.replace("_", " ") || "entrance"})`
                  : fromId === "F"
                  ? "Start Type: Seminar Hall 2 (F-003) → Building Entrance → Campus Path"
                  : fromId === "L"
                  ? "Start Type: Indoor Floor (L-103) → Building Entrance → Campus Path"
                  : buildingIds.has(fromId)
                  ? "Start Type: Building Entrance (Ground Floor)"
                  : `Start Type: Outdoor Campus (${nodeMap[fromId]?.category.replace("_", " ") || "location"})`}
              </span>
            </div>
          )}
          <select
            aria-label={ui.fromLabel}
            value={fromId}
            onChange={(e) => setFromId(e.target.value)}
            className="w-full h-10 border border-slate-300 rounded-xl px-3 font-semibold bg-white focus:border-[#0c1f3f] focus:ring-2 focus:ring-[#0c1f3f]/15 outline-none transition"
          >
            {Object.entries(groupedLocations).map(
              ([grp, items]) =>
                items.length > 0 && (
                  <optgroup key={grp} label={grp}>
                    {items.map((n) => (
                      <option key={n.id} value={n.id}>
                        {n.id === "F"
                          ? canUseIndoor
                            ? "F Block – Seminar Hall 2 (F-003)"
                            : "F Block – Seminar Hall 2 (F-003 · Outdoor Entrance)"
                          : n.name}
                      </option>
                    ))}
                  </optgroup>
                )
            )}
          </select>
        </div>

        {/* 4. Swap Locations Button */}
        <button
          type="button"
          title={ui.swapLabel}
          onClick={() => {
            const nextFrom = toId;
            const nextTo = fromId;
            setFromId(nextFrom);
            setToId(nextTo);
          }}
          className="w-full h-9 rounded-xl border border-slate-200 bg-slate-50 hover:bg-slate-100 hover:border-slate-300 text-[#0c1f3f] font-bold text-xs flex items-center justify-center gap-1.5 transition"
        >
          <ArrowUpDown className="w-3.5 h-3.5 text-amber-600" />
          <span>{ui.swapLabel}</span>
        </button>

        {/* 5. Destination (To) */}
        <div>
          <span className="block font-bold text-slate-700 mb-1">{ui.toLabel}</span>
          <div className="flex gap-2">
            <select
              aria-label={ui.toLabel}
              value={toId}
              onChange={(e) => setToId(e.target.value)}
              className="flex-1 min-w-0 h-10 border border-slate-300 rounded-xl px-3 font-semibold bg-white focus:border-[#0c1f3f] focus:ring-2 focus:ring-[#0c1f3f]/15 outline-none transition"
            >
              {Object.entries(groupedLocations).map(
                ([grp, items]) =>
                  items.length > 0 && (
                    <optgroup key={grp} label={grp}>
                      {items.map((n) => (
                        <option key={n.id} value={n.id}>
                          {n.name}
                        </option>
                      ))}
                    </optgroup>
                  )
              )}
            </select>
            {onAddFavorite && (
              <button
                type="button"
                onClick={() => onAddFavorite(toId, nodeMap[toId]?.name || toId)}
                title="Save destination to favourites"
                className={`h-10 px-3 min-w-[44px] rounded-xl border transition flex items-center justify-center ${
                  favoriteIds?.has(toId)
                    ? "bg-amber-50 border-amber-300 text-amber-600"
                    : "bg-slate-50 border-slate-300 text-slate-500 hover:text-amber-600"
                }`}
              >
                <Star className="w-4 h-4" fill={favoriteIds?.has(toId) ? "currentColor" : "none"} />
              </button>
            )}
          </div>
        </div>

        {fromId === toId && <p className="text-xs text-red-600 font-semibold">{ui.samePlaceError}</p>}

        {/* 6. Calculate Routes Button */}
        <button
          type="button"
          disabled={routingBusy || fromId === toId}
          onClick={() => {
            runNavigation(fromId, toId, activeLang, true);
            setSheetExpanded(true);
          }}
          className="w-full h-10 rounded-xl bg-[#0c1f3f] hover:bg-[#16325c] text-white font-extrabold text-xs shadow-sm flex items-center justify-center gap-2 transition disabled:opacity-50"
        >
          <Navigation className="w-3.5 h-3.5 text-amber-400" />
          <span>{routingBusy ? "Calculating…" : ui.findRoutes}</span>
        </button>
      </div>

      {/* 7. Quick Destination Shortcuts */}
      <div className="pt-2 border-t border-slate-100 space-y-2">
        <div className="text-[11px] font-bold uppercase tracking-wide text-slate-500">
          Quick Destination Shortcuts
        </div>
        <div className="flex flex-wrap gap-1.5">
          {emergencyPlaces.map((ep) => (
            <button
              key={ep.id}
              type="button"
              onClick={() => {
                const fallbackFrom = ep.id === "F" ? gateShortcutId : (nodeMap["F"] ? "F" : gateShortcutId);
                if (fromId === ep.id) setFromId(fallbackFrom);
                setToId(ep.id);
              }}
              className={`h-7 text-[11px] font-bold px-2.5 rounded-lg border transition hover:opacity-90 ${ep.color}`}
            >
              {ep.label}
            </button>
          ))}
        </div>
      </div>

      {/* 8. Route Engine & AI Walking Time Settings */}
      <details className="rounded-xl border border-slate-200 bg-slate-50/70 p-3 text-xs">
        <summary className="cursor-pointer font-bold text-slate-800 flex items-center gap-2 select-none">
          <SlidersHorizontal className="w-3.5 h-3.5 text-amber-600 shrink-0" />
          <span>Route Engine &amp; AI Walking Time Settings</span>
        </summary>
        <div className="mt-3 space-y-2.5">
          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="block font-semibold text-slate-600 mb-1">Algorithm</label>
              <select
                value={algo}
                onChange={(e) => setAlgo(e.target.value as AlgoType)}
                className="w-full h-9 border border-slate-300 rounded-lg px-2 bg-white"
              >
                <option value="dijkstra">Dijkstra (Min-Heap)</option>
                <option value="astar">A* (Euclidean Heuristic)</option>
              </select>
            </div>
            <div>
              <label className="block font-semibold text-slate-600 mb-1">Optimize By</label>
              <select
                value={weightMode}
                onChange={(e) => setWeightMode(e.target.value as WeightMode)}
                className="w-full h-9 border border-slate-300 rounded-lg px-2 bg-white"
              >
                <option value="distance">Shortest Distance</option>
                <option value="time">Fastest (AI Walk Time)</option>
              </select>
            </div>
          </div>
          <div>
            <label className="block font-semibold text-slate-600">
              Crowd Congestion: <span className="text-[#0c1f3f] font-extrabold">{congestion}%</span>
            </label>
            <input
              type="range"
              min={0}
              max={100}
              value={congestion}
              onChange={(e) => setCongestion(Number(e.target.value))}
              className="w-full accent-[#0c1f3f]"
            />
          </div>
          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="block font-semibold text-slate-600 mb-1">Weather</label>
              <select
                value={weather}
                onChange={(e) => setWeather(e.target.value as WeatherType)}
                className="w-full h-9 border border-slate-300 rounded-lg px-2 bg-white"
              >
                <option value="clear">Clear</option>
                <option value="rain">Rain / Wet</option>
                <option value="hot">Midday Heat</option>
              </select>
            </div>
            <div>
              <label className="block font-semibold text-slate-600 mb-1">Time Slot</label>
              <select
                value={timeSlot}
                onChange={(e) => setTimeSlot(e.target.value as TimeSlotType)}
                className="w-full h-9 border border-slate-300 rounded-lg px-2 bg-white"
              >
                <option value="offpeak">Off-Peak</option>
                <option value="morning">Morning Rush</option>
                <option value="lunch">Lunch Break</option>
              </select>
            </div>
          </div>
          <div className="p-2.5 rounded-lg bg-white border border-slate-200 text-[11px] text-slate-600">
            <b>{graphData.ml_benchmark.model}:</b> MAE {graphData.ml_benchmark.rf_mae_sec}s, R² ={" "}
            {graphData.ml_benchmark.rf_r2} (evaluated on {graphData.ml_benchmark.test_samples} test samples)
          </div>
        </div>
      </details>
    </div>
  );

  const routeResultsBlock = routeResp && (
    <div className="space-y-4">
      {!routeResp.found ? (
        <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-red-800 text-xs font-semibold">
          {routeResp.message}
        </div>
      ) : (
        activeRoute && (
          <>
            {/* Route Header & Speak Button */}
            <div className="flex items-start justify-between gap-2 pb-2 border-b border-slate-100">
              <div className="min-w-0">
                <h3 className="text-sm font-extrabold text-[#0c1f3f] flex items-center gap-1.5">
                  <RouteIcon className="w-4 h-4 text-amber-600 shrink-0" />
                  <span>Route Information</span>
                </h3>
                <p className="text-[11px] text-slate-500 font-semibold truncate mt-0.5">
                  {routeResp.source_name} → {routeResp.destination_name}
                </p>
              </div>
              <button
                type="button"
                onClick={speakCurrentDirections}
                className="shrink-0 h-8 inline-flex items-center gap-1.5 text-[11px] font-bold text-[#0c1f3f] bg-amber-50 hover:bg-amber-100 border border-amber-200 px-3 rounded-lg transition"
              >
                <Volume2 className="w-3.5 h-3.5" /> Speak Route
              </button>
            </div>

            {/* Key Route Metrics: Distance, Estimated Walking Time, Number of Turns */}
            <div className="grid grid-cols-3 gap-2.5 text-center">
              <div className="p-2.5 rounded-xl bg-slate-50 border border-slate-200">
                <div className="text-[10px] uppercase font-bold text-slate-500">{ui.shortestDistance}</div>
                <div className="text-sm sm:text-base font-extrabold text-[#0c1f3f] mt-0.5">
                  {activeRoute.distance_m} m
                </div>
              </div>
              <div className="p-2.5 rounded-xl bg-amber-50 border border-amber-200">
                <div className="text-[10px] uppercase font-bold text-amber-800 flex items-center justify-center gap-1">
                  <Clock className="w-3 h-3" /> {ui.walkTime}
                </div>
                <div className="text-sm sm:text-base font-extrabold text-amber-900 mt-0.5">
                  {activeRoute.formatted_time}
                </div>
              </div>
              <div className="p-2.5 rounded-xl bg-slate-50 border border-slate-200">
                <div className="text-[10px] uppercase font-bold text-slate-500">{ui.turns}</div>
                <div className="text-sm sm:text-base font-extrabold text-[#0c1f3f] mt-0.5">
                  {activeRoute.turns_count}
                </div>
              </div>
            </div>

            {/* Available Route Options */}
            <div className="space-y-2">
              <div className="text-xs font-extrabold text-[#0c1f3f]">{ui.routeOptions}</div>
              <div className="space-y-2">
                {routeResp.routes.map((rt, idx) => {
                  const badge = ROUTE_BADGES[idx] || ROUTE_BADGES[2];
                  const selected = idx === activeRouteIdx;
                  return (
                    <button
                      key={`${rt.route_type}-${idx}`}
                      type="button"
                      onClick={() => setActiveRouteIdx(idx)}
                      className={`w-full text-left p-3 rounded-xl border transition text-xs ${
                        selected
                          ? "border-[#0c1f3f] bg-slate-50 ring-1 ring-[#0c1f3f] shadow-xs"
                          : "border-slate-200 hover:bg-slate-50"
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-extrabold text-[#0c1f3f] flex items-center gap-2">
                          <span
                            className="w-3 h-3 rounded-full inline-block shrink-0"
                            style={{ backgroundColor: badge.color }}
                          />
                          {rt.label}
                        </span>
                        <span className={`px-2 py-0.5 rounded-full text-[11px] font-bold border ${badge.bg}`}>
                          {rt.distance_m} m · {rt.formatted_time}
                        </span>
                      </div>
                      <div className="text-[11px] text-slate-500 mt-1.5 flex items-center justify-between gap-2">
                        <span className="truncate">{rt.via_summary}</span>
                        <span className="shrink-0 font-semibold">
                          {rt.footsteps} steps · {rt.turns_count} turns
                        </span>
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Leg 1 Indoor Exit (Authenticated Roles Only: F Block Sem Hall 2 or L Block 1st Floor) */}
            {canUseIndoor && (fromId === "F" || fromId === "L") && srcIndoorExit?.route && (
              <div className="p-3 rounded-xl bg-sky-50/80 border border-sky-200 space-y-1.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-[11px] font-extrabold text-sky-900 flex items-center gap-1.5">
                    <span className="px-1.5 py-0.5 rounded bg-sky-600 text-white text-[9px] uppercase">Leg 1 · Indoor</span>
                    {fromId === "F"
                      ? "F Block, Seminar Hall 2 (F-003) → Ground Entrance"
                      : "L Block, First Floor (L-103) → Ground Entrance"}
                  </span>
                  <button
                    type="button"
                    onClick={() =>
                      setIndoorState({
                        open: true,
                        bid: fromId,
                        fromRoomId: fromId === "F" ? "F-003" : "L-103",
                        roomId: "ENT",
                        mode: "auto",
                      })
                    }
                    className="shrink-0 px-2 py-1 rounded-md bg-sky-700 hover:bg-sky-800 text-white text-[10px] font-bold transition"
                  >
                    {fromId === "F" ? "Sem Hall 2 3D" : "1st Floor 3D"}
                  </button>
                </div>
                <p className="text-[11px] text-slate-700">
                  {fromId === "F" ? (
                    <>
                      Walk from <b>Seminar Hall 2 (Ground Floor)</b> along the corridor to <b>F Block Main Entrance</b> (~{Math.round(srcIndoorExit.route.dist_m)} m · {Math.round(srcIndoorExit.route.time_sec)} s), then follow Leg 2 outdoors.
                    </>
                  ) : (
                    <>
                      Walk along <b>First Floor</b> corridor &amp; take <b>{srcIndoorExit.route.mode === "lift" ? "Lift" : "Stairs"}</b> down to <b>Main Entrance</b> (~{Math.round(srcIndoorExit.route.dist_m)} m · {Math.round(srcIndoorExit.route.time_sec)} s), then follow Leg 2 outdoors.
                    </>
                  )}
                </p>
              </div>
            )}

            {canUseIndoor && buildingIds.has(toId) && (
              <div className="p-3 rounded-xl bg-blue-50 border border-blue-200 space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <div className="text-xs">
                    <div className="font-extrabold text-[#0c1f3f] flex items-center gap-1.5">
                      <Building2 className="w-4 h-4 text-blue-700" />
                      <span>
                        {(fromId === "F" || fromId === "L") ? "Leg 3 · " : ""}Inside {nodeMap[toId]?.name}
                      </span>
                    </div>
                    <p className="text-[11px] text-slate-600">
                      Entrance (Ground Floor) → Floor &amp; Room via Stairs/Lift.
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() =>
                      setIndoorState({
                        open: true,
                        bid: toId,
                        fromRoomId: "ENT",
                        roomId: dstRoomId || undefined,
                        mode: "auto",
                      })
                    }
                    className="shrink-0 px-3 py-2 rounded-lg bg-[#0c1f3f] hover:bg-[#16325c] text-white text-xs font-bold transition"
                  >
                    Enter Block
                  </button>
                </div>
                {dstIndoorInfo?.building?.rooms && (
                  <div className="space-y-1.5 pt-1 border-t border-blue-200/80">
                    <label className="block text-[10px] font-bold uppercase tracking-wide text-blue-900">
                      Optional Indoor Destination Floor / Room
                    </label>
                    <select
                      aria-label="Destination Floor and Room"
                      value={dstRoomId}
                      onChange={(e) => setDstRoomId(e.target.value)}
                      className="w-full h-8 text-[11px] font-semibold border border-blue-200 rounded-lg px-2 bg-white text-[#0c1f3f]"
                    >
                      <option value="">Main Entrance Only (Ground Floor)</option>
                      {Array.from({ length: dstIndoorInfo.building.floors }, (_, fl) => {
                        const flRooms = dstIndoorInfo.building.rooms.filter(
                          (r: any) => r.floor === fl && !r.is_entrance
                        );
                        if (flRooms.length === 0) return null;
                        const flLabel = fl === 0 ? "Ground Floor" : fl === 1 ? "1st Floor" : fl === 2 ? "2nd Floor" : `${fl}th Floor`;
                        return (
                          <optgroup key={fl} label={flLabel}>
                            {flRooms.map((r: any) => (
                              <option key={r.id} value={r.id}>
                                {r.label}
                              </option>
                            ))}
                          </optgroup>
                        );
                      })}
                    </select>
                    {dstRoomId && dstIndoorInfo.route && (
                      <p className="text-[11px] text-blue-950 font-semibold">
                        Indoor route to <b>{dstRoomId}</b>: {dstIndoorInfo.route.mode === "lift" ? "Lift" : "Stairs"} · {Math.round(dstIndoorInfo.route.dist_m)} m · {Math.round(dstIndoorInfo.route.time_sec)} s ({dstIndoorInfo.route.floors_moved} floor move)
                      </p>
                    )}
                  </div>
                )}
              </div>
            )}

            {/* Route Descriptions & Turn-by-Turn Navigation Details */}
            <div className="space-y-2 pt-1 border-t border-slate-100">
              <div className="text-xs font-extrabold text-[#0c1f3f] flex items-center gap-1.5">
                <Footprints className="w-4 h-4 text-amber-600" />
                {ui.turnByTurn} ({activeRoute.directions.length})
              </div>
              {activeRoute.summary_text && (
                <p className="text-[11px] leading-relaxed text-slate-600 bg-slate-50 border border-slate-200/80 rounded-xl px-3 py-2">
                  {activeRoute.summary_text}
                </p>
              )}
              <ol className="space-y-1.5 max-h-56 overflow-y-auto pr-1 text-xs">
                {activeRoute.directions.map((step, i) => (
                  <li key={i} className="flex items-start gap-2.5 p-2.5 rounded-xl bg-slate-50 border border-slate-200/80">
                    <span className="w-5 h-5 rounded-full bg-[#0c1f3f] text-white text-[10px] font-extrabold flex items-center justify-center shrink-0 mt-0.5">
                      {i + 1}
                    </span>
                    <div className="flex-1 min-w-0">
                      <p className="font-semibold text-slate-800">{step.localized_text}</p>
                      {step.passes.length > 0 && (
                        <p className="text-[11px] text-slate-500 mt-0.5">Passing: {step.passes.join(", ")}</p>
                      )}
                    </div>
                  </li>
                ))}
              </ol>
            </div>
          </>
        )
      )}
    </div>
  );

  return (
    <>
      {/* ==================== MOBILE PHONE-FIRST LAYOUT (< lg) ==================== */}
      <div className="lg:hidden relative flex flex-col w-full h-[calc(100dvh-4rem)] overflow-hidden bg-slate-100 select-none">
        {/* Clean Non-Overlapping Mobile Mode & Language Bar */}
        <div className="shrink-0 bg-white border-b border-slate-200 px-2.5 py-2 flex items-center justify-between gap-2 z-20">
          {!englishOnly ? (
            <div className="inline-flex items-center gap-1.5 bg-slate-100 border border-slate-200 rounded-lg px-2 py-1 text-[11px]">
              <Globe2 className="w-3.5 h-3.5 text-[#0c1f3f] shrink-0" />
              <select
                aria-label="Mobile Navigation Language"
                value={activeLang}
                onChange={(e) => setLanguage(e.target.value as LanguageCode)}
                className="bg-transparent font-bold text-[#0c1f3f] outline-none"
              >
                {LANGUAGES.map((l) => (
                  <option key={l.code} value={l.code}>
                    {l.native}
                  </option>
                ))}
              </select>
            </div>
          ) : (
            <div className="inline-flex items-center gap-1.5 bg-slate-100 border border-slate-200 rounded-lg px-2.5 py-1 text-[11px] font-bold text-[#0c1f3f]">
              <Globe2 className="w-3.5 h-3.5 text-[#0c1f3f] shrink-0" />
              <span>English</span>
            </div>
          )}

          <div className="inline-flex items-center gap-1 bg-slate-100 border border-slate-200 rounded-lg p-0.5 text-[11px]">
            <button
              type="button"
              onClick={() => setMapMode("3d")}
              className={`px-2.5 py-1 rounded-md font-extrabold transition ${
                mapMode === "3d" ? "bg-[#0c1f3f] text-white shadow-xs" : "text-slate-700"
              }`}
            >
              3D
            </button>
            <button
              type="button"
              onClick={() => setMapMode("2d")}
              className={`px-2.5 py-1 rounded-md font-extrabold transition ${
                mapMode === "2d" ? "bg-[#0c1f3f] text-white shadow-xs" : "text-slate-700"
              }`}
            >
              2D
            </button>
            <button
              type="button"
              onClick={() => setTourOpen(true)}
              className="px-2.5 py-1 rounded-md bg-amber-500 text-[#0c1f3f] font-extrabold"
            >
              360°
            </button>
          </div>
        </div>

        {/* Unobstructed Map Viewport (includes docked 3D Menu Bar at top) */}
        <div className="relative flex-1 min-h-0 w-full">
          {mapMode === "3d" ? (
            <CampusMap3D
              nodes={graphData.nodes}
              edges={graphData.edges}
              buildings={graphData.buildings}
              parkingLots={graphData.parking_lots}
              routes={routeResp?.routes || []}
              activeRouteIndex={activeRouteIdx}
              livePos={effectiveLivePos}
              liveLabel={activeLiveLabel}
              onPickNode={handlePickMapNode}
              showGraphOverlay={showGraphOverlay}
              showLabels={showLabels}
              useOfficialGround={useOfficialGround}
              paused={indoorState.open || tourOpen}
            />
          ) : (
            <CampusMap2D
              nodes={graphData.nodes}
              edges={graphData.edges}
              buildings={graphData.buildings}
              parkingLots={graphData.parking_lots}
              routes={routeResp?.routes || []}
              activeRouteIndex={activeRouteIdx}
              livePos={effectiveLivePos}
              liveLabel={activeLiveLabel}
              sourceId={fromId}
              destinationId={toId}
              onPickNode={handlePickMapNode}
            />
          )}

          {/* Floating Voice & Chatbot Action Buttons cleanly tucked in bottom-right of map */}
          <div className="absolute bottom-3 right-3 z-20 flex flex-col gap-2">
            <button
              type="button"
              onClick={() => setMobileOverlay((m) => (m === "voice" ? "none" : "voice"))}
              aria-label="Open Multilingual Voice Assistant"
              className="w-12 h-12 rounded-full bg-amber-500 hover:bg-amber-400 text-[#0c1f3f] shadow-xl border-2 border-white flex items-center justify-center transition"
              title={ui.voiceAssistant}
            >
              <Mic className="w-5 h-5" />
            </button>
            <button
              type="button"
              onClick={() => setMobileOverlay((m) => (m === "chat" ? "none" : "chat"))}
              aria-label="Open Campus AI Chatbot"
              className="w-12 h-12 rounded-full bg-[#0c1f3f] hover:bg-[#16325c] text-white shadow-xl border-2 border-white flex items-center justify-center transition"
              title={ui.campusChatbot}
            >
              <Bot className="w-5 h-5 text-amber-400" />
            </button>
          </div>
        </div>

        {/* Bottom Route Bar / Expandable Route Drawer */}
        <div
          className={`shrink-0 z-30 bg-white border-t border-slate-200 shadow-[0_-8px_28px_rgba(12,31,63,0.14)] flex flex-col transition-all duration-200 ${
            sheetExpanded ? "absolute inset-x-0 bottom-0 h-[72dvh] rounded-t-2xl" : "h-auto"
          }`}
        >
          {/* Sheet Drag/Tap Header */}
          <div className="px-3.5 pt-2 pb-2.5 border-b border-slate-100 shrink-0">
            <button
              type="button"
              onClick={() => setSheetExpanded((v) => !v)}
              className="w-full flex flex-col items-center gap-1.5 text-left"
            >
              <span className="w-10 h-1 rounded-full bg-slate-300" />
              <div className="w-full flex items-center justify-between gap-2">
                <div className="min-w-0">
                  <div className="text-xs font-extrabold text-[#0c1f3f] truncate flex items-center gap-1">
                    <Navigation className="w-3.5 h-3.5 text-amber-600 shrink-0" />
                    {nodeMap[fromId]?.name || fromId} → {nodeMap[toId]?.name || toId}
                  </div>
                  <div className="text-[11px] text-slate-600 font-semibold truncate">
                    {activeRoute
                      ? `${activeRoute.distance_m} m · ${activeRoute.formatted_time} · ${activeRoute.turns_count} turns`
                      : "Tap to select route & directions"}
                  </div>
                </div>
                <span className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-full bg-[#0c1f3f] text-white text-[11px] font-bold shrink-0">
                  {sheetExpanded ? (
                    <>
                      Map <ChevronDown className="w-3.5 h-3.5" />
                    </>
                  ) : (
                    <>
                      Route <ChevronUp className="w-3.5 h-3.5" />
                    </>
                  )}
                </span>
              </div>
            </button>

            {/* Quick Live GPS / Walk Sim Pill Strip */}
            <div className="mt-2 flex items-center gap-1.5 overflow-x-auto text-[11px]">
              <button
                type="button"
                onClick={liveMode === "gps" ? stopTracking : startGPS}
                className={`shrink-0 inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg font-bold border ${
                  liveMode === "gps" ? "bg-sky-600 text-white border-sky-700" : "bg-sky-50 text-sky-900 border-sky-200"
                }`}
              >
                <MapPin className="w-3 h-3" /> {liveMode === "gps" ? "Stop GPS" : "GPS"}
              </button>
              <button
                type="button"
                onClick={() => (liveMode === "sim" ? stopTracking() : startSimWalk())}
                className={`shrink-0 inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg font-bold border ${
                  liveMode === "sim" ? "bg-amber-600 text-white border-amber-700" : "bg-amber-50 text-amber-900 border-amber-200"
                }`}
              >
                {liveMode === "sim" ? <Square className="w-3 h-3" /> : <Play className="w-3 h-3" />}
                {liveMode === "sim" ? "Stop Sim" : "Sim Walk"}
              </button>
              {activeRoute && (
                <button
                  type="button"
                  onClick={speakCurrentDirections}
                  className="shrink-0 inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg font-bold bg-slate-100 text-[#0c1f3f] border border-slate-200"
                >
                  <Volume2 className="w-3 h-3" /> Speak
                </button>
              )}
              <span className="text-[10px] text-slate-500 truncate">{liveStatus}</span>
            </div>
          </div>

          {/* Expandable Content */}
          {sheetExpanded && (
            <div className="flex-1 overflow-y-auto p-3.5 space-y-4">
              {routeFormBlock}
              {routeResultsBlock}
            </div>
          )}
        </div>

        {/* Mobile Floating Chatbot Drawer */}
        {mobileOverlay === "chat" && (
          <div className="fixed inset-0 z-40 bg-slate-900/60 backdrop-blur-xs flex items-end sm:items-center justify-center p-2">
            <div className="w-full max-w-md bg-white rounded-2xl overflow-hidden shadow-2xl">
              <div className="flex justify-end bg-[#091833] px-3 py-2 border-b border-white/10">
                <button
                  type="button"
                  onClick={() => setMobileOverlay("none")}
                  className="text-xs font-bold text-white inline-flex items-center gap-1 px-2 py-1 rounded bg-white/10"
                >
                  <X className="w-3.5 h-3.5" /> Close Assistant
                </button>
              </div>
              <ChatbotPanel
                language={activeLang}
                englishOnly={englishOnly}
                onLanguageChange={setLanguage}
                currentSource={fromId === "F" ? "F-003" : fromId}
                algo={algo}
                weightMode={weightMode}
                congestion={congestion}
                weather={weather}
                timeSlot={timeSlot}
                onNavigateFromBot={(src, dst, nav) => {
                  setFromId(src);
                  setToId(dst);
                  if (nav) {
                    setRouteResp(nav);
                    setActiveRouteIdx(0);
                  } else {
                    runNavigation(src, dst, activeLang, true);
                  }
                  setMobileOverlay("none");
                  setSheetExpanded(true);
                }}
                onOpenTour={() => {
                  setMobileOverlay("none");
                  setTourOpen(true);
                }}
                onSimulateWalk={() => {
                  setMobileOverlay("none");
                  startSimWalk();
                }}
                onOpenIndoor={(bid, rid, md) => {
                  if (!canUseIndoor) return;
                  setMobileOverlay("none");
                  setIndoorState({ open: true, bid, roomId: rid, mode: md || "auto" });
                }}
                onSpeakReply={(txt, msgLang) => setLastSpoken({ text: txt, lang: englishOnly ? "en" : msgLang })}
                onBusyChange={setBotProcessing}
                externalQuery={externalBotQuery}
              />
            </div>
          </div>
        )}

        {/* Mobile Floating Voice Assistant Modal */}
        {mobileOverlay === "voice" && (
          <div className="fixed inset-0 z-40 bg-slate-900/60 backdrop-blur-xs flex items-end sm:items-center justify-center p-2">
            <div className="w-full max-w-md bg-white rounded-2xl p-3 shadow-2xl space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-extrabold text-[#0c1f3f]">Voice Assistant</span>
                <button
                  type="button"
                  onClick={() => setMobileOverlay("none")}
                  className="p-1.5 rounded-lg bg-slate-100 text-slate-700"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
              <VoiceAssistantWidget
                language={activeLang}
                englishOnly={englishOnly}
                onLanguageChange={setLanguage}
                onTranscript={(txt) => {
                  setExternalBotQuery({ text: txt, ts: Date.now() });
                  setMobileOverlay("chat");
                }}
                lastSpokenText={lastSpoken.text}
                spokenLanguage={lastSpoken.lang}
                processing={botProcessing}
                speakerEnabled={speakerEnabled}
                onToggleSpeaker={() => setSpeakerEnabled((s) => !s)}
              />
            </div>
          </div>
        )}
      </div>

      {/* ==================== DESKTOP & TABLET LAYOUT (lg+) ==================== */}
      <div className="hidden lg:block max-w-[1440px] mx-auto px-6 py-4 space-y-4">
        {roleBanner}

        {/* Arranged Top Navigation Controls Bar */}
        <div className="bg-white border border-slate-200 rounded-2xl px-4 py-2.5 shadow-xs flex flex-wrap items-center justify-between gap-3">
          {/* Quick Go Shortcuts */}
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs font-extrabold text-[#0c1f3f] inline-flex items-center gap-1.5 pr-1 border-r border-slate-200">
              <ShieldAlert className="w-4 h-4 text-red-600 shrink-0" />
              <span>Quick Go</span>
            </span>
            {emergencyPlaces.map((ep) => (
              <button
                key={ep.id}
                type="button"
                onClick={() => {
                  const fallbackFrom = ep.id === "F" ? gateShortcutId : (nodeMap["F"] ? "F" : gateShortcutId);
                  if (fromId === ep.id) setFromId(fallbackFrom);
                  setToId(ep.id);
                }}
                className={`h-8 text-[11px] font-bold px-3 rounded-lg border transition hover:opacity-90 ${ep.color}`}
              >
                {ep.label}
              </button>
            ))}
          </div>

          {/* Language, 3D Campus / 2D Map, and 360° Tour */}
          <div className="flex flex-wrap items-center gap-2.5">
            {!englishOnly && (
              <div className="h-9 inline-flex items-center gap-1.5 bg-slate-50 px-3 rounded-xl border border-slate-200">
                <Globe2 className="w-3.5 h-3.5 text-[#0c1f3f] shrink-0" />
                <select
                  aria-label="Navigation Language"
                  value={activeLang}
                  onChange={(e) => setLanguage(e.target.value as LanguageCode)}
                  className="bg-transparent text-xs font-bold text-[#0c1f3f] outline-none cursor-pointer"
                >
                  {LANGUAGES.map((l) => (
                    <option key={l.code} value={l.code}>
                      {l.native} ({l.name})
                    </option>
                  ))}
                </select>
              </div>
            )}

            <div className="h-9 inline-flex items-center rounded-xl bg-slate-100 p-1 border border-slate-200 gap-0.5">
              <button
                type="button"
                onClick={() => setMapMode("3d")}
                className={`h-7 px-3 rounded-lg text-xs font-extrabold transition ${
                  mapMode === "3d" ? "bg-[#0c1f3f] text-white shadow-xs" : "text-slate-600 hover:text-slate-900"
                }`}
              >
                {ui.map3D}
              </button>
              <button
                type="button"
                onClick={() => setMapMode("2d")}
                className={`h-7 px-3 rounded-lg text-xs font-extrabold transition ${
                  mapMode === "2d" ? "bg-[#0c1f3f] text-white shadow-xs" : "text-slate-600 hover:text-slate-900"
                }`}
              >
                {ui.map2D}
              </button>
            </div>

            <button
              type="button"
              onClick={() => setTourOpen(true)}
              className="h-9 px-3.5 rounded-xl bg-amber-500 hover:bg-amber-400 text-[#0c1f3f] text-xs font-extrabold inline-flex items-center gap-1.5 shadow-xs transition"
            >
              🌐 360° Tour
            </button>
          </div>
        </div>

        <div className="grid grid-cols-12 gap-5 items-start">
          {/* Primary Campus Map Viewport */}
          <div className="col-span-7 xl:col-span-8 flex flex-col gap-3">
            <div className="h-[660px] w-full rounded-2xl overflow-hidden shadow-sm">
              {mapMode === "3d" ? (
                <CampusMap3D
                  nodes={graphData.nodes}
                  edges={graphData.edges}
                  buildings={graphData.buildings}
                  parkingLots={graphData.parking_lots}
                  routes={routeResp?.routes || []}
                  activeRouteIndex={activeRouteIdx}
                  livePos={effectiveLivePos}
                  liveLabel={activeLiveLabel}
                  onPickNode={handlePickMapNode}
                  showGraphOverlay={showGraphOverlay}
                  showLabels={showLabels}
                  useOfficialGround={useOfficialGround}
                  paused={indoorState.open || tourOpen}
                />
              ) : (
                <CampusMap2D
                  nodes={graphData.nodes}
                  edges={graphData.edges}
                  buildings={graphData.buildings}
                  parkingLots={graphData.parking_lots}
                  routes={routeResp?.routes || []}
                  activeRouteIndex={activeRouteIdx}
                  livePos={effectiveLivePos}
                  sourceId={fromId}
                  destinationId={toId}
                  onPickNode={handlePickMapNode}
                />
              )}
            </div>

            {/* Map Utility Toolbar (Live Location, Walk Sim, & Layer Toggles) */}
            <div className="bg-white border border-slate-200 rounded-2xl px-3.5 py-2.5 shadow-xs flex flex-wrap items-center justify-between gap-3 text-xs">
              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  onClick={liveMode === "gps" ? stopTracking : startGPS}
                  className={`h-8 inline-flex items-center gap-1.5 px-3 rounded-lg font-bold border transition ${
                    liveMode === "gps"
                      ? "bg-sky-600 text-white border-sky-700"
                      : "bg-sky-50 text-sky-900 border-sky-200 hover:bg-sky-100"
                  }`}
                >
                  <MapPin className="w-3.5 h-3.5" />
                  {liveMode === "gps" ? "Stop GPS" : "Track Live GPS"}
                </button>
                <button
                  type="button"
                  onClick={() => (liveMode === "sim" ? stopTracking() : startSimWalk())}
                  className={`h-8 inline-flex items-center gap-1.5 px-3 rounded-lg font-bold border transition ${
                    liveMode === "sim"
                      ? "bg-amber-600 text-white border-amber-700"
                      : "bg-amber-50 text-amber-900 border-amber-200 hover:bg-amber-100"
                  }`}
                >
                  {liveMode === "sim" ? <Square className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
                  {liveMode === "sim" ? "Stop Walk Sim" : "Simulate Walk"}
                </button>
                <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-slate-50 border border-slate-200 text-[11px] font-semibold text-slate-700">
                  <span className="w-2 h-2 rounded-full bg-sky-500 animate-pulse" />
                  {liveStatus}
                </span>
              </div>

              {mapMode === "3d" && (
                <div className="flex flex-wrap items-center gap-2.5 text-[11px] font-semibold text-slate-700">
                  <span className="hidden xl:inline text-slate-400 pr-2 border-r border-slate-200">
                    Orbit: Drag · Zoom: Scroll · Click 2 blocks
                  </span>
                  <label className="inline-flex items-center gap-1.5 px-2 py-1 rounded-lg hover:bg-slate-50 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={showLabels}
                      onChange={(e) => setShowLabels(e.target.checked)}
                      className="accent-[#0c1f3f]"
                    />
                    Labels
                  </label>
                  <label className="inline-flex items-center gap-1.5 px-2 py-1 rounded-lg hover:bg-slate-50 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={showGraphOverlay}
                      onChange={(e) => setShowGraphOverlay(e.target.checked)}
                      className="accent-[#0c1f3f]"
                    />
                    Path Graph
                  </label>
                  <label className="inline-flex items-center gap-1.5 px-2 py-1 rounded-lg hover:bg-slate-50 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={useOfficialGround}
                      onChange={(e) => setUseOfficialGround(e.target.checked)}
                      className="accent-[#0c1f3f]"
                    />
                    Guide Map Ground
                  </label>
                </div>
              )}
            </div>
          </div>

          <div className="col-span-5 xl:col-span-4 space-y-4">
            <div className="bg-white border border-slate-200 rounded-2xl p-4 shadow-sm">
              {routeFormBlock}
            </div>
            {routeResp && (
              <div className="bg-white border border-slate-200 rounded-2xl p-4 shadow-sm">
                {routeResultsBlock}
              </div>
            )}
            <VoiceAssistantWidget
              language={activeLang}
              englishOnly={englishOnly}
              onLanguageChange={setLanguage}
              onTranscript={(txt) => setExternalBotQuery({ text: txt, ts: Date.now() })}
              lastSpokenText={lastSpoken.text}
              spokenLanguage={lastSpoken.lang}
              processing={botProcessing}
              speakerEnabled={speakerEnabled}
              onToggleSpeaker={() => setSpeakerEnabled((s) => !s)}
            />
            <ChatbotPanel
              language={activeLang}
              englishOnly={englishOnly}
              onLanguageChange={setLanguage}
              currentSource={fromId === "F" ? "F-003" : fromId}
              algo={algo}
              weightMode={weightMode}
              congestion={congestion}
              weather={weather}
              timeSlot={timeSlot}
              onNavigateFromBot={(src, dst, nav) => {
                setFromId(src);
                setToId(dst);
                if (nav) {
                  setRouteResp(nav);
                  setActiveRouteIdx(0);
                } else {
                  runNavigation(src, dst, activeLang, true);
                }
              }}
              onOpenTour={() => setTourOpen(true)}
              onSimulateWalk={() => startSimWalk()}
              onOpenIndoor={(bid, rid, md) => {
                if (!canUseIndoor) return;
                setIndoorState({ open: true, bid, roomId: rid, mode: md || "auto" });
              }}
              onSpeakReply={(txt, msgLang) => setLastSpoken({ text: txt, lang: englishOnly ? "en" : msgLang })}
              onBusyChange={setBotProcessing}
              externalQuery={externalBotQuery}
            />
          </div>
        </div>
      </div>

      {/* Indoor 3D Building Modal (Authenticated Roles Only) */}
      {canUseIndoor && (
        <Indoor3DModal
          open={indoorState.open}
          buildingId={indoorState.bid}
          initialFromId={indoorState.fromRoomId}
          initialRoomId={indoorState.roomId}
          initialMode={indoorState.mode}
          buildings={graphData.buildings}
          onClose={() => setIndoorState((s) => ({ ...s, open: false }))}
        />
      )}

      {/* 360° Campus Tour Modal */}
      {tourOpen && (
        <div className="fixed inset-0 z-50 bg-slate-900/75 backdrop-blur-sm flex items-center justify-center p-3">
          <div className="bg-white rounded-2xl w-full max-w-5xl overflow-hidden shadow-2xl border border-slate-200">
            <div className="px-4 py-3 bg-[#0c1f3f] text-white flex items-center justify-between">
              <span className="font-extrabold text-sm">Presidency University – 360° Immersive Campus Tour</span>
              <button
                type="button"
                onClick={() => setTourOpen(false)}
                className="p-1.5 rounded-lg bg-white/10 hover:bg-white/20"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <iframe
              src={graphData.config.tourUrl}
              title="Presidency University 360° Virtual Tour"
              className="w-full h-[70vh] border-0 bg-slate-900"
              allow="accelerometer; gyroscope; fullscreen; xr-spatial-tracking"
              allowFullScreen
            />
            <div className="px-4 py-2.5 bg-slate-50 border-t border-slate-200 flex items-center justify-between text-xs text-slate-600">
              <span>Interactive 360° Campus Reference View</span>
              <a
                href={graphData.config.tourUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="font-bold text-[#0c1f3f] hover:underline"
              >
                Open in new tab ↗
              </a>
            </div>
          </div>
        </div>
      )}
    </>
  );
};
