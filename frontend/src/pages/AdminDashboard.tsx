import React, { useEffect, useMemo, useState } from "react";
import {
  Activity,
  AlertTriangle,
  BarChart3,
  Bot,
  CheckCircle2,
  Cpu,
  GitBranch,
  MapPin,
  Pause,
  Play,
  Plus,
  Route,
  Shield,
  SkipBack,
  SkipForward,
  Trash2,
  Users,
  Wrench,
} from "lucide-react";
import { CampusMap2D } from "../components/CampusMap2D";
import { api } from "../services/api";
import type { AlgoType, AuthUser, CampusEdge, CampusGraphSnapshot, WeightMode } from "../types/campus";

type AdminTab = "monitoring" | "locations" | "roads" | "damage" | "dsa" | "users" | "chatbot";

export const AdminDashboard: React.FC = () => {
  const [tab, setTab] = useState<AdminTab>("monitoring");
  const [graph, setGraph] = useState<CampusGraphSnapshot | null>(null);
  const [mon, setMon] = useState<any>(null);
  const [damageReports, setDamageReports] = useState<any[]>([]);
  const [users, setUsers] = useState<AuthUser[]>([]);
  const [kbEntries, setKbEntries] = useState<any[]>([]);
  const [unanswered, setUnanswered] = useState<any[]>([]);
  const [toast, setToast] = useState<string | null>(null);

  // Campus Locations Form
  const [newNode, setNewNode] = useState({
    id: "", name: "", category: "facility", x_px: 380, y_px: 520, description: "", is_restricted: false,
  });
  const [editingNodeId, setEditingNodeId] = useState<string | null>(null);
  const [editNodeForm, setEditNodeForm] = useState<any>({});

  // Roads & Pathways Form
  const [newEdge, setNewEdge] = useState({
    source_id: "MG", target_id: "VP", pathway_type: "f" as "ave" | "r" | "f", road_name: "Campus Footpath", is_one_way: false,
  });
  const [edgeFilter, setEdgeFilter] = useState("");
  const [closeMode, setCloseMode] = useState(true);

  // Damage Report Form
  const [dmgForm, setDmgForm] = useState({
    edge_id: 1, severity: "moderate", status: "under_repair", description: "", expected_reopen_date: "2026-12-20", restrict_access: true,
  });

  // DSA Control Centre State
  const [dsaSrc, setDsaSrc] = useState("MG");
  const [dsaDst, setDsaDst] = useState("AUD");
  const [dsaAlgo, setDsaAlgo] = useState<AlgoType>("dijkstra");
  const [dsaWeight, setDsaWeight] = useState<WeightMode>("distance");
  const [dsaTrace, setDsaTrace] = useState<any>(null);
  const [stepIdx, setStepIdx] = useState(0);
  const [playingTrace, setPlayingTrace] = useState(false);
  const [adjSearch, setAdjSearch] = useState("");

  // User Management Form
  const [newUser, setNewUser] = useState({
    username: "", email: "", full_name: "", role: "student" as "student" | "faculty" | "admin",
    password: "", department: "", reg_no: "",
  });

  // Chatbot KB & Announcement Form
  const [newKb, setNewKb] = useState({
    topic_key: "", node_id: "", category: "facility", title: "", content_en: "", keywords: "",
  });
  const [annForm, setAnnForm] = useState({ title: "", body: "", target_role: "all", priority: "normal" });

  const notify = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(null), 3500);
  };

  const refreshAll = async () => {
    try {
      const [g, m, d, u, k, un] = await Promise.all([
        api.getGraph(),
        api.getMonitoring(),
        api.getDamageReports(),
        api.getAdminUsers(),
        api.getAdminKnowledge(),
        api.getUnanswered(),
      ]);
      setGraph(g);
      setMon(m);
      setDamageReports(d.reports || []);
      setUsers(u.users || []);
      setKbEntries(k.entries || []);
      setUnanswered(un.queries || []);
      if (g.edges.length && !dmgForm.edge_id) {
        setDmgForm((f) => ({ ...f, edge_id: g.edges[0].id }));
      }
    } catch (e: any) {
      notify(e.message || "Error loading admin data");
    }
  };

  useEffect(() => {
    refreshAll();
  }, []);

  const runDsaTrace = async () => {
    try {
      const res = await api.getDsaTrace({
        source_id: dsaSrc,
        destination_id: dsaDst,
        algo: dsaAlgo,
        weight_mode: dsaWeight,
        congestion: 20,
        weather: "clear",
        time_slot: "offpeak",
      });
      setDsaTrace(res);
      setStepIdx(res.result?.trace_steps?.length ? res.result.trace_steps.length - 1 : 0);
      setPlayingTrace(false);
    } catch (e: any) {
      notify(e.message || "DSA trace error");
    }
  };

  useEffect(() => {
    if (tab === "dsa" && graph && !dsaTrace) {
      runDsaTrace();
    }
  }, [tab, graph]);

  useEffect(() => {
    if (!playingTrace || !dsaTrace?.result?.trace_steps?.length) return;
    const total = dsaTrace.result.trace_steps.length;
    const timer = setInterval(() => {
      setStepIdx((prev) => {
        if (prev + 1 >= total) {
          setPlayingTrace(false);
          return prev;
        }
        return prev + 1;
      });
    }, 450);
    return () => clearInterval(timer);
  }, [playingTrace, dsaTrace]);

  const nodeMap = useMemo(() => {
    const m: Record<string, string> = {};
    graph?.nodes.forEach((n) => {
      m[n.id] = n.name || n.id;
    });
    return m;
  }, [graph]);

  const handleToggleEdgeMap = async (edge: CampusEdge) => {
    const nextClosed = !edge.is_closed;
    await api.updateEdge(edge.id, {
      is_closed: nextClosed,
      maintenance_status: nextClosed ? "restricted" : "open",
    });
    notify(`Pathway ${edge.edge_code} ${nextClosed ? "CLOSED" : "REOPENED"}`);
    await refreshAll();
    if (tab === "dsa") runDsaTrace();
  };

  if (!graph || !mon) {
    return (
      <div className="min-h-[60vh] flex items-center justify-center font-bold text-sm text-[#0c1f3f]">
        Loading Admin Control Centre…
      </div>
    );
  }

  const tabs: { id: AdminTab; label: string; icon: any }[] = [
    { id: "monitoring", label: "System Monitoring", icon: Activity },
    { id: "locations", label: "Campus Locations", icon: MapPin },
    { id: "roads", label: "Roads & Pathways", icon: Route },
    { id: "damage", label: "Damaged Roads", icon: Wrench },
    { id: "dsa", label: "DSA Control Centre", icon: Cpu },
    { id: "users", label: "User Management", icon: Users },
    { id: "chatbot", label: "Chatbot KB", icon: Bot },
  ];

  const curStep = dsaTrace?.result?.trace_steps?.[stepIdx] || null;
  const visibleVisited = curStep
    ? dsaTrace.result.visited_order.slice(0, stepIdx + 1)
    : dsaTrace?.result?.visited_order || [];

  const traceRouteOverlay = dsaTrace?.result
    ? [
        {
          index: 0,
          route_type: "shortest",
          label: dsaAlgo.toUpperCase(),
          algorithm: dsaAlgo,
          via_summary: "",
          path: dsaTrace.result.path,
          edge_ids: dsaTrace.result.edge_ids,
          edge_codes: dsaTrace.result.edge_codes,
          cost: dsaTrace.result.cost,
          distance_m: dsaTrace.result.distance_m,
          time_sec: dsaTrace.result.time_sec,
          formatted_time: "",
          footsteps: dsaTrace.result.footsteps,
          turns_count: dsaTrace.result.turns_count,
          visited_order: dsaTrace.result.visited_order,
          visited_count: dsaTrace.result.visited_count,
          relaxations: dsaTrace.result.relaxations,
          directions: [],
          summary_text: "",
        },
      ]
    : [];

  return (
    <div className="max-w-[1440px] mx-auto px-3 sm:px-6 py-5 space-y-5 pb-12">
      {/* Admin Header */}
      <div className="bg-slate-950 text-white rounded-2xl p-5 shadow-lg border border-slate-800 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="w-11 h-11 rounded-xl bg-amber-500 text-slate-950 flex items-center justify-center shrink-0">
            <Shield className="w-6 h-6" />
          </div>
          <div>
            <div className="text-[11px] font-extrabold uppercase tracking-wider text-amber-400">
              Restricted RBAC Control Centre
            </div>
            <h1 className="text-lg sm:text-xl font-extrabold">
              Presidency University Campus Operations &amp; DSA Console
            </h1>
          </div>
        </div>
        <div className="flex flex-wrap gap-2 text-xs">
          <span className="px-3 py-1.5 rounded-lg bg-emerald-500/20 text-emerald-300 font-bold border border-emerald-500/30">
            ● Status: {mon.system_status.toUpperCase()}
          </span>
          <span className="px-3 py-1.5 rounded-lg bg-white/10 font-bold">
            {mon.total_nodes} Nodes · {mon.total_edges} Pathways
          </span>
          <span className="px-3 py-1.5 rounded-lg bg-red-500/20 text-red-300 font-bold border border-red-500/30">
            {mon.closed_pathways} Closed · {mon.damaged_pathways} Damaged
          </span>
        </div>
      </div>

      {toast && (
        <div className="fixed bottom-5 right-5 z-50 bg-[#0c1f3f] text-white text-xs font-bold px-4 py-3 rounded-xl shadow-xl border border-amber-400">
          {toast}
        </div>
      )}

      {/* Admin Tab Bar */}
      <div className="flex gap-1.5 overflow-x-auto pb-1">
        {tabs.map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => setTab(t.id)}
            className={`shrink-0 inline-flex items-center gap-1.5 px-3.5 py-2.5 rounded-xl text-xs font-extrabold border transition ${
              tab === t.id
                ? "bg-[#0c1f3f] text-white border-[#0c1f3f] shadow"
                : "bg-white text-slate-700 border-slate-200 hover:bg-slate-50"
            }`}
          >
            <t.icon className="w-4 h-4 text-amber-500" />
            {t.label}
          </button>
        ))}
      </div>

      {/* TAB 1: SYSTEM MONITORING */}
      {tab === "monitoring" && (
        <div className="space-y-5">
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 text-xs">
            {[
              ["Registered Users", mon.total_users, "bg-white"],
              ["Navigation Requests", mon.navigation_requests, "bg-white"],
              ["Named Locations", mon.named_locations, "bg-white"],
              ["Closed Pathways", mon.closed_pathways, mon.closed_pathways ? "bg-red-50 border-red-200" : "bg-white"],
              ["Open Damage Reports", mon.open_damage_reports, mon.open_damage_reports ? "bg-amber-50 border-amber-200" : "bg-white"],
              ["Chatbot Queries", mon.chatbot_usage, "bg-white"],
            ].map(([lbl, val, cls]) => (
              <div key={String(lbl)} className={`border border-slate-200 rounded-xl p-4 shadow-xs ${cls}`}>
                <div className="text-[11px] font-bold text-slate-500">{lbl}</div>
                <div className="text-2xl font-extrabold text-[#0c1f3f] mt-1">{val}</div>
              </div>
            ))}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            <div className="lg:col-span-6 bg-white border border-slate-200 rounded-xl p-5 space-y-3 text-xs">
              <h2 className="font-extrabold text-sm text-[#0c1f3f] flex items-center gap-1.5">
                <BarChart3 className="w-4 h-4 text-amber-600" /> Popular Destinations (Live Database)
              </h2>
              {mon.popular_destinations.length === 0 ? (
                <p className="text-slate-500">No navigation history recorded yet.</p>
              ) : (
                <div className="space-y-2">
                  {mon.popular_destinations.map((p: any) => {
                    const max = mon.popular_destinations[0]?.count || 1;
                    return (
                      <div key={p.node_id} className="space-y-1">
                        <div className="flex justify-between font-bold">
                          <span>{p.name} ({p.node_id})</span>
                          <span>{p.count} trips</span>
                        </div>
                        <div className="w-full h-2 bg-slate-100 rounded-full overflow-hidden">
                          <div
                            className="h-full bg-[#0c1f3f]"
                            style={{ width: `${Math.round((p.count / max) * 100)}%` }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>

            <div className="lg:col-span-6 bg-white border border-slate-200 rounded-xl p-5 space-y-3 text-xs">
              <h2 className="font-extrabold text-sm text-[#0c1f3f]">Publish Campus Announcement</h2>
              <form
                onSubmit={async (e) => {
                  e.preventDefault();
                  await api.createAnnouncement(annForm);
                  setAnnForm({ title: "", body: "", target_role: "all", priority: "normal" });
                  notify("Announcement published to dashboards");
                  refreshAll();
                }}
                className="space-y-2.5"
              >
                <input
                  required
                  value={annForm.title}
                  onChange={(e) => setAnnForm({ ...annForm, title: e.target.value })}
                  placeholder="Announcement title"
                  className="w-full border border-slate-300 rounded-lg px-3 py-2"
                />
                <textarea
                  required
                  rows={2}
                  value={annForm.body}
                  onChange={(e) => setAnnForm({ ...annForm, body: e.target.value })}
                  placeholder="Details for students/faculty…"
                  className="w-full border border-slate-300 rounded-lg px-3 py-2"
                />
                <div className="flex gap-2">
                  <select
                    value={annForm.target_role}
                    onChange={(e) => setAnnForm({ ...annForm, target_role: e.target.value })}
                    className="border border-slate-300 rounded-lg px-2.5 py-2"
                  >
                    <option value="all">All (Student &amp; Faculty)</option>
                    <option value="student">Students Only</option>
                    <option value="faculty">Faculty Only</option>
                  </select>
                  <button type="submit" className="px-4 py-2 rounded-lg bg-[#0c1f3f] text-white font-bold">
                    Publish
                  </button>
                </div>
              </form>
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: CAMPUS LOCATIONS CRUD */}
      {tab === "locations" && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 text-xs">
          <div className="lg:col-span-4 bg-white border border-slate-200 rounded-xl p-4 space-y-3">
            <h2 className="font-extrabold text-sm text-[#0c1f3f] flex items-center gap-1.5">
              <Plus className="w-4 h-4 text-amber-600" /> Add Campus Location
            </h2>
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                await api.createNode(newNode);
                setNewNode({ id: "", name: "", category: "facility", x_px: 380, y_px: 520, description: "", is_restricted: false });
                notify("Campus location added");
                refreshAll();
              }}
              className="space-y-2"
            >
              <div className="grid grid-cols-2 gap-2">
                <input required placeholder="ID (e.g. LAB1)" value={newNode.id} onChange={(e) => setNewNode({ ...newNode, id: e.target.value })} className="border border-slate-300 rounded-lg px-2.5 py-2" />
                <select value={newNode.category} onChange={(e) => setNewNode({ ...newNode, category: e.target.value })} className="border border-slate-300 rounded-lg px-2 py-2">
                  <option value="academic">Academic</option>
                  <option value="admin">Admin</option>
                  <option value="facility">Facility</option>
                  <option value="food">Food</option>
                  <option value="parking">Parking</option>
                  <option value="gate_entry">Gate / Entry</option>
                  <option value="sports">Sports</option>
                  <option value="medical">Medical</option>
                </select>
              </div>
              <input required placeholder="Display Name" value={newNode.name} onChange={(e) => setNewNode({ ...newNode, name: e.target.value })} className="w-full border border-slate-300 rounded-lg px-2.5 py-2" />
              <div className="grid grid-cols-2 gap-2">
                <input type="number" placeholder="X px (0-755)" value={newNode.x_px} onChange={(e) => setNewNode({ ...newNode, x_px: Number(e.target.value) })} className="border border-slate-300 rounded-lg px-2.5 py-2" />
                <input type="number" placeholder="Y px (0-1065)" value={newNode.y_px} onChange={(e) => setNewNode({ ...newNode, y_px: Number(e.target.value) })} className="border border-slate-300 rounded-lg px-2.5 py-2" />
              </div>
              <textarea rows={2} placeholder="Description & accessibility info" value={newNode.description} onChange={(e) => setNewNode({ ...newNode, description: e.target.value })} className="w-full border border-slate-300 rounded-lg px-2.5 py-2" />
              <label className="inline-flex items-center gap-2">
                <input type="checkbox" checked={newNode.is_restricted} onChange={(e) => setNewNode({ ...newNode, is_restricted: e.target.checked })} />
                Restricted / Inaccessible zone
              </label>
              <button type="submit" className="w-full py-2 rounded-lg bg-[#0c1f3f] text-white font-bold">
                Create Location
              </button>
            </form>
          </div>

          <div className="lg:col-span-8 bg-white border border-slate-200 rounded-xl p-4 overflow-x-auto">
            <h2 className="font-extrabold text-sm text-[#0c1f3f] mb-3">
              Campus Landmarks ({graph.nodes.filter((n) => n.name).length})
            </h2>
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-slate-100 text-slate-600">
                  <th className="p-2 border">ID</th>
                  <th className="p-2 border">Name</th>
                  <th className="p-2 border">Category</th>
                  <th className="p-2 border">Coords (px)</th>
                  <th className="p-2 border">Status</th>
                  <th className="p-2 border">Actions</th>
                </tr>
              </thead>
              <tbody>
                {graph.nodes
                  .filter((n) => n.name)
                  .map((n) => (
                    <tr key={n.id} className="hover:bg-slate-50">
                      <td className="p-2 border font-bold">{n.id}</td>
                      <td className="p-2 border">
                        {editingNodeId === n.id ? (
                          <input
                            value={editNodeForm.name ?? n.name ?? ""}
                            onChange={(e) => setEditNodeForm({ ...editNodeForm, name: e.target.value })}
                            className="border px-1.5 py-1 rounded w-full"
                          />
                        ) : (
                          n.name
                        )}
                      </td>
                      <td className="p-2 border">{n.category}</td>
                      <td className="p-2 border">{Math.round(n.x_px)}, {Math.round(n.y_px)}</td>
                      <td className="p-2 border">
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${n.is_restricted ? "bg-red-100 text-red-700" : "bg-emerald-100 text-emerald-700"}`}>
                          {n.is_restricted ? "Restricted" : "Open"}
                        </span>
                      </td>
                      <td className="p-2 border space-x-2 whitespace-nowrap">
                        {editingNodeId === n.id ? (
                          <button
                            type="button"
                            onClick={async () => {
                              await api.updateNode(n.id, editNodeForm);
                              setEditingNodeId(null);
                              notify(`Saved ${n.id}`);
                              refreshAll();
                            }}
                            className="text-emerald-700 font-bold"
                          >
                            Save
                          </button>
                        ) : (
                          <button
                            type="button"
                            onClick={() => {
                              setEditingNodeId(n.id);
                              setEditNodeForm({ name: n.name, is_restricted: n.is_restricted });
                            }}
                            className="text-blue-700 font-bold"
                          >
                            Edit
                          </button>
                        )}
                        <button
                          type="button"
                          onClick={async () => {
                            await api.updateNode(n.id, { is_restricted: !n.is_restricted });
                            notify(`Updated access for ${n.id}`);
                            refreshAll();
                          }}
                          className="text-amber-700 font-bold"
                        >
                          {n.is_restricted ? "Unrestrict" : "Restrict"}
                        </button>
                        <button
                          type="button"
                          onClick={async () => {
                            await api.deleteNode(n.id);
                            notify(`Deleted ${n.id}`);
                            refreshAll();
                          }}
                          className="text-red-600 font-bold"
                        >
                          <Trash2 className="w-3.5 h-3.5 inline" />
                        </button>
                      </td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 3: ROADS & PATHWAY MANAGEMENT */}
      {tab === "roads" && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 text-xs">
          <div className="lg:col-span-5 h-[520px]">
            <div className="mb-2 flex items-center justify-between bg-amber-50 border border-amber-200 rounded-xl px-3 py-2">
              <label className="font-bold text-amber-900 inline-flex items-center gap-2 cursor-pointer">
                <input type="checkbox" checked={closeMode} onChange={(e) => setCloseMode(e.target.checked)} />
                Interactive Close-Path Mode (click any line on map to toggle closure)
              </label>
            </div>
            <div className="h-[465px]">
              <CampusMap2D
                nodes={graph.nodes}
                edges={graph.edges}
                buildings={graph.buildings}
                parkingLots={graph.parking_lots}
                routes={[]}
                activeRouteIndex={0}
                livePos={null}
                sourceId="MG"
                destinationId="AUD"
                onPickNode={() => {}}
                closePathMode={closeMode}
                onToggleEdge={handleToggleEdgeMap}
              />
            </div>
          </div>

          <div className="lg:col-span-7 space-y-4">
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                await api.createEdge(newEdge);
                notify("Added new pathway");
                refreshAll();
              }}
              className="bg-white border border-slate-200 rounded-xl p-4 grid grid-cols-2 sm:grid-cols-5 gap-2 items-end"
            >
              <div>
                <label className="block font-bold mb-1">From Node</label>
                <select value={newEdge.source_id} onChange={(e) => setNewEdge({ ...newEdge, source_id: e.target.value })} className="w-full border rounded-lg p-1.5">
                  {graph.nodes.map((n) => <option key={n.id} value={n.id}>{n.name || n.id}</option>)}
                </select>
              </div>
              <div>
                <label className="block font-bold mb-1">To Node</label>
                <select value={newEdge.target_id} onChange={(e) => setNewEdge({ ...newEdge, target_id: e.target.value })} className="w-full border rounded-lg p-1.5">
                  {graph.nodes.map((n) => <option key={n.id} value={n.id}>{n.name || n.id}</option>)}
                </select>
              </div>
              <div>
                <label className="block font-bold mb-1">Type</label>
                <select value={newEdge.pathway_type} onChange={(e) => setNewEdge({ ...newEdge, pathway_type: e.target.value as any })} className="w-full border rounded-lg p-1.5">
                  <option value="r">Road</option>
                  <option value="f">Footpath</option>
                  <option value="ave">Main Avenue</option>
                </select>
              </div>
              <div>
                <label className="block font-bold mb-1">Road Name</label>
                <input value={newEdge.road_name} onChange={(e) => setNewEdge({ ...newEdge, road_name: e.target.value })} className="w-full border rounded-lg p-1.5" />
              </div>
              <button type="submit" className="py-2 px-3 rounded-lg bg-[#0c1f3f] text-white font-bold">
                + Add Edge
              </button>
            </form>

            <div className="bg-white border border-slate-200 rounded-xl p-4">
              <div className="flex items-center justify-between mb-2">
                <h2 className="font-extrabold text-sm text-[#0c1f3f]">Edge Table ({graph.edges.length})</h2>
                <input
                  placeholder="Filter by road or node…"
                  value={edgeFilter}
                  onChange={(e) => setEdgeFilter(e.target.value)}
                  className="border border-slate-300 rounded-lg px-2.5 py-1 w-48"
                />
              </div>
              <div className="max-h-96 overflow-y-auto">
                <table className="w-full text-left border-collapse">
                  <thead>
                    <tr className="bg-slate-100">
                      <th className="p-2 border">Code</th>
                      <th className="p-2 border">Connection</th>
                      <th className="p-2 border">Dist</th>
                      <th className="p-2 border">Status</th>
                      <th className="p-2 border">Controls</th>
                    </tr>
                  </thead>
                  <tbody>
                    {graph.edges
                      .filter(
                        (e) =>
                          !edgeFilter ||
                          e.edge_code.toLowerCase().includes(edgeFilter.toLowerCase()) ||
                          e.road_name.toLowerCase().includes(edgeFilter.toLowerCase()) ||
                          (nodeMap[e.source_id] || "").toLowerCase().includes(edgeFilter.toLowerCase()) ||
                          (nodeMap[e.target_id] || "").toLowerCase().includes(edgeFilter.toLowerCase())
                      )
                      .map((e) => (
                        <tr key={e.id} className={e.is_closed ? "bg-red-50" : "hover:bg-slate-50"}>
                          <td className="p-2 border font-bold">{e.edge_code}</td>
                          <td className="p-2 border">
                            {nodeMap[e.source_id]} ↔ {nodeMap[e.target_id]}
                            <div className="text-[10px] text-slate-500">{e.road_name} ({e.pathway_type})</div>
                          </td>
                          <td className="p-2 border">{e.distance_m} m</td>
                          <td className="p-2 border">
                            <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${e.is_closed ? "bg-red-100 text-red-700" : "bg-emerald-100 text-emerald-700"}`}>
                              {e.is_closed ? e.maintenance_status.toUpperCase() : "OPEN"}
                            </span>
                          </td>
                          <td className="p-2 border space-x-2 whitespace-nowrap">
                            <button
                              type="button"
                              onClick={() => handleToggleEdgeMap(e)}
                              className={`font-bold ${e.is_closed ? "text-emerald-700" : "text-red-700"}`}
                            >
                              {e.is_closed ? "Reopen" : "Close"}
                            </button>
                            <button
                              type="button"
                              onClick={async () => {
                                await api.updateEdge(e.id, { is_one_way: !e.is_one_way });
                                refreshAll();
                              }}
                              className="text-blue-700 font-bold"
                            >
                              {e.is_one_way ? "1-Way" : "2-Way"}
                            </button>
                            <button
                              type="button"
                              onClick={async () => {
                                await api.deleteEdge(e.id);
                                refreshAll();
                              }}
                              className="text-slate-400 hover:text-red-600"
                            >
                              Delete
                            </button>
                          </td>
                        </tr>
                      ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* TAB 4: DAMAGED ROAD MANAGEMENT */}
      {tab === "damage" && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 text-xs">
          <div className="lg:col-span-4 bg-white border border-slate-200 rounded-xl p-4 space-y-3">
            <h2 className="font-extrabold text-sm text-[#0c1f3f] flex items-center gap-1.5">
              <AlertTriangle className="w-4 h-4 text-red-600" /> Report Damaged Road / Maintenance
            </h2>
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                await api.createDamageReport(dmgForm);
                setDmgForm({ ...dmgForm, description: "" });
                notify("Damage report filed & navigation rerouting updated");
                refreshAll();
              }}
              className="space-y-2.5"
            >
              <div>
                <label className="block font-bold mb-1">Affected Pathway</label>
                <select value={dmgForm.edge_id} onChange={(e) => setDmgForm({ ...dmgForm, edge_id: Number(e.target.value) })} className="w-full border rounded-lg p-2">
                  {graph.edges.map((e) => (
                    <option key={e.id} value={e.id}>
                      {e.edge_code}: {nodeMap[e.source_id]} ↔ {nodeMap[e.target_id]} ({e.road_name})
                    </option>
                  ))}
                </select>
              </div>
              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="block font-bold mb-1">Severity</label>
                  <select value={dmgForm.severity} onChange={(e) => setDmgForm({ ...dmgForm, severity: e.target.value })} className="w-full border rounded-lg p-2">
                    <option value="minor">Minor</option>
                    <option value="moderate">Moderate</option>
                    <option value="severe">Severe</option>
                  </select>
                </div>
                <div>
                  <label className="block font-bold mb-1">Expected Reopen</label>
                  <input type="date" value={dmgForm.expected_reopen_date} onChange={(e) => setDmgForm({ ...dmgForm, expected_reopen_date: e.target.value })} className="w-full border rounded-lg p-2" />
                </div>
              </div>
              <textarea required rows={3} placeholder="Repair description (e.g. Waterline excavation / resurfacing)" value={dmgForm.description} onChange={(e) => setDmgForm({ ...dmgForm, description: e.target.value })} className="w-full border rounded-lg p-2" />
              <label className="inline-flex items-center gap-2 font-semibold">
                <input type="checkbox" checked={dmgForm.restrict_access} onChange={(e) => setDmgForm({ ...dmgForm, restrict_access: e.target.checked })} />
                Immediately block &amp; reroute navigation around this path
              </label>
              <button type="submit" className="w-full py-2.5 rounded-lg bg-red-600 hover:bg-red-700 text-white font-extrabold">
                Report Damaged Pathway
              </button>
            </form>
          </div>

          <div className="lg:col-span-8 bg-white border border-slate-200 rounded-xl p-4 space-y-3">
            <h2 className="font-extrabold text-sm text-[#0c1f3f]">Active &amp; Past Road Maintenance Log</h2>
            {damageReports.length === 0 ? (
              <p className="text-slate-500">All campus pathways are currently clear with zero damage reports.</p>
            ) : (
              <div className="space-y-2.5">
                {damageReports.map((r) => (
                  <div key={r.id} className="p-3.5 rounded-xl border border-slate-200 bg-slate-50 flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <div className="font-extrabold text-[#0c1f3f]">
                        [{r.edge_code}] {r.segment_label} · <span className="uppercase text-red-700">{r.severity}</span>
                      </div>
                      <p className="text-slate-600 mt-0.5">{r.description}</p>
                      <p className="text-[11px] text-slate-500 mt-1">
                        Status: <b>{r.status}</b> · Expected reopen: <b>{r.expected_reopen_date || "TBD"}</b>
                      </p>
                    </div>
                    {r.status !== "repaired" ? (
                      <button
                        type="button"
                        onClick={async () => {
                          await api.updateDamageReport(r.id, { status: "repaired", reopen_pathway: true });
                          notify(`Pathway ${r.edge_code} marked repaired and reopened`);
                          refreshAll();
                        }}
                        className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white font-bold"
                      >
                        <CheckCircle2 className="w-4 h-4" /> Mark Repaired &amp; Reopen
                      </button>
                    ) : (
                      <span className="px-3 py-1 rounded-full bg-emerald-100 text-emerald-800 font-bold">
                        Repaired &amp; Open
                      </span>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 5: DSA CONTROL CENTRE */}
      {tab === "dsa" && (
        <div className="space-y-5 text-xs">
          <div className="bg-white border border-slate-200 rounded-xl p-4 flex flex-wrap items-end gap-3">
            <div>
              <label className="block font-bold text-slate-600 mb-1">Source</label>
              <select value={dsaSrc} onChange={(e) => setDsaSrc(e.target.value)} className="border rounded-lg px-2.5 py-2 font-semibold">
                {graph.nodes.filter((n) => n.name).map((n) => <option key={n.id} value={n.id}>{n.name}</option>)}
              </select>
            </div>
            <div>
              <label className="block font-bold text-slate-600 mb-1">Destination</label>
              <select value={dsaDst} onChange={(e) => setDsaDst(e.target.value)} className="border rounded-lg px-2.5 py-2 font-semibold">
                {graph.nodes.filter((n) => n.name).map((n) => <option key={n.id} value={n.id}>{n.name}</option>)}
              </select>
            </div>
            <div>
              <label className="block font-bold text-slate-600 mb-1">Algorithm</label>
              <select value={dsaAlgo} onChange={(e) => setDsaAlgo(e.target.value as AlgoType)} className="border rounded-lg px-2.5 py-2 font-semibold">
                <option value="dijkstra">Dijkstra (Min-Heap)</option>
                <option value="astar">A* (Euclidean Heuristic)</option>
              </select>
            </div>
            <div>
              <label className="block font-bold text-slate-600 mb-1">Edge Weight</label>
              <select value={dsaWeight} onChange={(e) => setDsaWeight(e.target.value as WeightMode)} className="border rounded-lg px-2.5 py-2 font-semibold">
                <option value="distance">Physical Distance (m)</option>
                <option value="time">AI Walk Time (sec)</option>
              </select>
            </div>
            <button type="button" onClick={runDsaTrace} className="px-4 py-2 rounded-lg bg-[#0c1f3f] text-white font-extrabold">
              Execute Trace
            </button>
          </div>

          {dsaTrace && (
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
              {/* Map with live exploration step */}
              <div className="lg:col-span-6 h-[540px]">
                <CampusMap2D
                  nodes={graph.nodes}
                  edges={graph.edges}
                  buildings={graph.buildings}
                  parkingLots={graph.parking_lots}
                  routes={traceRouteOverlay as any}
                  activeRouteIndex={0}
                  livePos={null}
                  sourceId={dsaSrc}
                  destinationId={dsaDst}
                  onPickNode={() => {}}
                  visitedNodes={visibleVisited}
                />
              </div>

              {/* Step-by-step MinHeap & Relaxation Telemetry */}
              <div className="lg:col-span-6 space-y-4">
                <div className="bg-white border border-slate-200 rounded-xl p-4 space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h2 className="font-extrabold text-sm text-[#0c1f3f] flex items-center gap-1.5">
                      <GitBranch className="w-4 h-4 text-amber-600" />
                      Step-by-Step {dsaAlgo.toUpperCase()} Execution
                    </h2>
                    <div className="flex items-center gap-1.5">
                      <button type="button" onClick={() => setStepIdx(0)} className="p-1.5 border rounded-lg">
                        <SkipBack className="w-3.5 h-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={() => {
                          if (!playingTrace && stepIdx >= (dsaTrace.result?.trace_steps?.length || 1) - 1) setStepIdx(0);
                          setPlayingTrace((v) => !v);
                        }}
                        className="px-3 py-1.5 rounded-lg bg-amber-500 text-[#0c1f3f] font-extrabold inline-flex items-center gap-1"
                      >
                        {playingTrace ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
                        {playingTrace ? "Pause" : "Animate"}
                      </button>
                      <button
                        type="button"
                        onClick={() =>
                          setStepIdx((i) => Math.min((dsaTrace.result?.trace_steps?.length || 1) - 1, i + 1))
                        }
                        className="p-1.5 border rounded-lg"
                      >
                        <SkipForward className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>

                  {dsaTrace.result?.trace_steps?.length > 0 && curStep && (
                    <>
                      <input
                        type="range"
                        min={0}
                        max={dsaTrace.result.trace_steps.length - 1}
                        value={stepIdx}
                        onChange={(e) => setStepIdx(Number(e.target.value))}
                        className="w-full accent-[#0c1f3f]"
                      />
                      <div className="grid grid-cols-4 gap-2 text-center">
                        <div className="p-2 rounded-lg bg-slate-50 border">
                          <div className="text-[10px] text-slate-500 font-bold">STEP</div>
                          <div className="font-extrabold text-[#0c1f3f]">{curStep.step}/{dsaTrace.result.trace_steps.length}</div>
                        </div>
                        <div className="p-2 rounded-lg bg-amber-50 border border-amber-200">
                          <div className="text-[10px] text-amber-800 font-bold">POPPED</div>
                          <div className="font-extrabold text-[#0c1f3f] truncate">{curStep.current_node}</div>
                        </div>
                        <div className="p-2 rounded-lg bg-slate-50 border">
                          <div className="text-[10px] text-slate-500 font-bold">VISITED</div>
                          <div className="font-extrabold text-emerald-700">{curStep.visited_count}</div>
                        </div>
                        <div className="p-2 rounded-lg bg-slate-50 border">
                          <div className="text-[10px] text-slate-500 font-bold">UNVISITED</div>
                          <div className="font-extrabold text-slate-700">{curStep.unvisited_count}</div>
                        </div>
                      </div>

                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                        <div className="p-3 rounded-lg bg-slate-50 border">
                          <div className="font-extrabold text-[#0c1f3f] mb-1.5">Binary Min-Heap Queue</div>
                          <div className="space-y-1 max-h-36 overflow-y-auto">
                            {curStep.heap_snapshot.length === 0 ? (
                              <span className="text-slate-400">Heap empty</span>
                            ) : (
                              curStep.heap_snapshot.map((h: any, idx: number) => (
                                <div key={idx} className="flex justify-between bg-white px-2 py-1 rounded border">
                                  <span className="font-bold">{h.node}</span>
                                  <span className="text-amber-700 font-mono">{h.priority}</span>
                                </div>
                              ))
                            )}
                          </div>
                        </div>
                        <div className="p-3 rounded-lg bg-slate-50 border">
                          <div className="font-extrabold text-[#0c1f3f] mb-1.5">Edge Relaxations This Step</div>
                          <div className="space-y-1 max-h-36 overflow-y-auto">
                            {curStep.relaxed_neighbors.length === 0 ? (
                              <span className="text-slate-400">No improvements</span>
                            ) : (
                              curStep.relaxed_neighbors.map((r: any, idx: number) => (
                                <div key={idx} className="bg-white px-2 py-1 rounded border">
                                  <b>{r.to}</b> ({r.edge_code}): +{r.edge_weight} → <b>{r.new_g_cost}</b>
                                </div>
                              ))
                            )}
                          </div>
                        </div>
                      </div>
                    </>
                  )}
                </div>

                {/* Weighted Adjacency List */}
                <div className="bg-white border border-slate-200 rounded-xl p-4 space-y-2">
                  <div className="flex items-center justify-between">
                    <h3 className="font-extrabold text-[#0c1f3f]">Weighted Adjacency List O(V+E)</h3>
                    <input
                      placeholder="Filter node…"
                      value={adjSearch}
                      onChange={(e) => setAdjSearch(e.target.value)}
                      className="border rounded-lg px-2 py-1 w-40"
                    />
                  </div>
                  <div className="max-h-52 overflow-y-auto space-y-1 font-mono text-[11px]">
                    {(dsaTrace.adjacency_list || [])
                      .filter((row: any) => !adjSearch || row.name.toLowerCase().includes(adjSearch.toLowerCase()) || row.id.toLowerCase().includes(adjSearch.toLowerCase()))
                      .map((row: any) => (
                        <div key={row.id} className="p-1.5 bg-slate-50 rounded border">
                          <b className="text-[#0c1f3f]">{row.id}</b> ({row.name}):{" "}
                          {row.neighbors.map((nb: any) => `${nb.to_id}(${nb.distance_m}m${nb.is_closed ? ",CLOSED" : ""})`).join(" → ")}
                        </div>
                      ))}
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 6: USER MANAGEMENT */}
      {tab === "users" && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 text-xs">
          <div className="lg:col-span-4 bg-white border border-slate-200 rounded-xl p-4 space-y-3">
            <h2 className="font-extrabold text-sm text-[#0c1f3f]">Create Account</h2>
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                await api.createAdminUser(newUser);
                setNewUser({ username: "", email: "", full_name: "", role: "student", password: "", department: "", reg_no: "" });
                notify("Account created");
                refreshAll();
              }}
              className="space-y-2"
            >
              <input required placeholder="Full Name" value={newUser.full_name} onChange={(e) => setNewUser({ ...newUser, full_name: e.target.value })} className="w-full border rounded-lg p-2" />
              <div className="grid grid-cols-2 gap-2">
                <input required placeholder="Username" value={newUser.username} onChange={(e) => setNewUser({ ...newUser, username: e.target.value })} className="border rounded-lg p-2" />
                <select value={newUser.role} onChange={(e) => setNewUser({ ...newUser, role: e.target.value as any })} className="border rounded-lg p-2">
                  <option value="student">Student</option>
                  <option value="faculty">Faculty</option>
                  <option value="admin">Admin</option>
                </select>
              </div>
              <input required type="email" placeholder="Email" value={newUser.email} onChange={(e) => setNewUser({ ...newUser, email: e.target.value })} className="w-full border rounded-lg p-2" />
              <div className="grid grid-cols-2 gap-2">
                <input placeholder="Department" value={newUser.department} onChange={(e) => setNewUser({ ...newUser, department: e.target.value })} className="border rounded-lg p-2" />
                <input placeholder="Reg / Emp ID" value={newUser.reg_no} onChange={(e) => setNewUser({ ...newUser, reg_no: e.target.value })} className="border rounded-lg p-2" />
              </div>
              <input required type="password" minLength={6} placeholder="Password" value={newUser.password} onChange={(e) => setNewUser({ ...newUser, password: e.target.value })} className="w-full border rounded-lg p-2" />
              <button type="submit" className="w-full py-2 rounded-lg bg-[#0c1f3f] text-white font-bold">
                Create Account
              </button>
            </form>
          </div>

          <div className="lg:col-span-8 bg-white border border-slate-200 rounded-xl p-4 overflow-x-auto">
            <h2 className="font-extrabold text-sm text-[#0c1f3f] mb-3">Registered Accounts ({users.length})</h2>
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-slate-100">
                  <th className="p-2 border">User</th>
                  <th className="p-2 border">Email</th>
                  <th className="p-2 border">Role</th>
                  <th className="p-2 border">Status</th>
                  <th className="p-2 border">Controls</th>
                </tr>
              </thead>
              <tbody>
                {users.map((u) => (
                  <tr key={u.id}>
                    <td className="p-2 border">
                      <b>{u.full_name}</b>
                      <div className="text-[10px] text-slate-500">@{u.username} · {u.reg_no}</div>
                    </td>
                    <td className="p-2 border">{u.email}</td>
                    <td className="p-2 border">
                      <select
                        value={u.role}
                        onChange={async (e) => {
                          await api.updateAdminUser(u.id, { role: e.target.value });
                          notify(`Role updated for ${u.username}`);
                          refreshAll();
                        }}
                        className="border rounded px-1.5 py-1 font-bold"
                      >
                        <option value="student">student</option>
                        <option value="faculty">faculty</option>
                        <option value="admin">admin</option>
                      </select>
                    </td>
                    <td className="p-2 border">
                      <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${u.is_active ? "bg-emerald-100 text-emerald-700" : "bg-red-100 text-red-700"}`}>
                        {u.is_active ? "Active" : "Disabled"}
                      </span>
                    </td>
                    <td className="p-2 border">
                      <button
                        type="button"
                        onClick={async () => {
                          await api.updateAdminUser(u.id, { is_active: !u.is_active });
                          notify(`${u.username} ${u.is_active ? "disabled" : "enabled"}`);
                          refreshAll();
                        }}
                        className={`font-bold ${u.is_active ? "text-red-600" : "text-emerald-700"}`}
                      >
                        {u.is_active ? "Disable" : "Enable"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 7: CHATBOT KB & UNANSWERED */}
      {tab === "chatbot" && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 text-xs">
          <div className="lg:col-span-5 space-y-4">
            <div className="bg-white border border-slate-200 rounded-xl p-4 space-y-3">
              <h2 className="font-extrabold text-sm text-[#0c1f3f]">Add Knowledge Base / FAQ Entry</h2>
              <form
                onSubmit={async (e) => {
                  e.preventDefault();
                  await api.createKnowledge({ ...newKb, node_id: newKb.node_id || null });
                  setNewKb({ topic_key: "", node_id: "", category: "facility", title: "", content_en: "", keywords: "" });
                  notify("Added knowledge base entry");
                  refreshAll();
                }}
                className="space-y-2"
              >
                <div className="grid grid-cols-2 gap-2">
                  <input required placeholder="Topic Key (e.g. EXAM_CELL)" value={newKb.topic_key} onChange={(e) => setNewKb({ ...newKb, topic_key: e.target.value })} className="border rounded-lg p-2" />
                  <select value={newKb.node_id} onChange={(e) => setNewKb({ ...newKb, node_id: e.target.value })} className="border rounded-lg p-2">
                    <option value="">No Linked Node</option>
                    {graph.nodes.filter((n) => n.name).map((n) => <option key={n.id} value={n.id}>{n.name}</option>)}
                  </select>
                </div>
                <input required placeholder="Title" value={newKb.title} onChange={(e) => setNewKb({ ...newKb, title: e.target.value })} className="w-full border rounded-lg p-2" />
                <textarea required rows={3} placeholder="Verified factual answer…" value={newKb.content_en} onChange={(e) => setNewKb({ ...newKb, content_en: e.target.value })} className="w-full border rounded-lg p-2" />
                <input placeholder="Keywords (comma-separated)" value={newKb.keywords} onChange={(e) => setNewKb({ ...newKb, keywords: e.target.value })} className="w-full border rounded-lg p-2" />
                <button type="submit" className="w-full py-2 rounded-lg bg-[#0c1f3f] text-white font-bold">
                  Save to Knowledge Base
                </button>
              </form>
            </div>

            <div className="bg-white border border-slate-200 rounded-xl p-4 space-y-2.5">
              <h2 className="font-extrabold text-sm text-[#0c1f3f]">Unanswered Questions ({unanswered.length})</h2>
              {unanswered.length === 0 ? (
                <p className="text-slate-500">No unanswered queries logged yet.</p>
              ) : (
                unanswered.map((uq) => (
                  <div key={uq.id} className="p-2.5 rounded-lg bg-slate-50 border flex items-center justify-between gap-2">
                    <div>
                      <div className="font-bold text-[#0c1f3f]">[{uq.language}] {uq.query_text}</div>
                      <div className="text-[10px] text-slate-500">{uq.resolved ? "Resolved" : "Pending review"}</div>
                    </div>
                    {!uq.resolved && (
                      <button
                        type="button"
                        onClick={async () => {
                          await api.resolveUnanswered(uq.id, { resolved: true, admin_notes: "Reviewed by admin" });
                          refreshAll();
                        }}
                        className="px-2.5 py-1 rounded bg-emerald-600 text-white font-bold shrink-0"
                      >
                        Resolve
                      </button>
                    )}
                  </div>
                ))
              )}
            </div>
          </div>

          <div className="lg:col-span-7 bg-white border border-slate-200 rounded-xl p-4 space-y-3">
            <h2 className="font-extrabold text-sm text-[#0c1f3f]">Campus Knowledge Base ({kbEntries.length})</h2>
            <div className="space-y-2.5 max-h-[600px] overflow-y-auto pr-1">
              {kbEntries.map((k) => (
                <div key={k.id} className="p-3 rounded-xl border border-slate-200 bg-slate-50 space-y-1">
                  <div className="flex items-center justify-between">
                    <span className="font-extrabold text-[#0c1f3f]">{k.title} ({k.topic_key})</span>
                    <button
                      type="button"
                      onClick={async () => {
                        await api.deleteKnowledge(k.id);
                        refreshAll();
                      }}
                      className="text-red-600 font-bold"
                    >
                      Delete
                    </button>
                  </div>
                  <p className="text-slate-600">{k.content_en}</p>
                  <div className="text-[10px] text-slate-500">
                    Node: {k.node_id || "General"} · Keywords: {k.keywords}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
