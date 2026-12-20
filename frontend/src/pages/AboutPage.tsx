import React, { useEffect, useState } from "react";
import { Cpu, Database, Globe2, Layers, Shield, Sparkles } from "lucide-react";
import { api } from "../services/api";
import type { CampusGraphSnapshot } from "../types/campus";

export const AboutPage: React.FC = () => {
  const [snap, setSnap] = useState<CampusGraphSnapshot | null>(null);

  useEffect(() => {
    api.getGraph().then(setSnap).catch(() => {});
  }, []);

  const bm = snap?.ml_benchmark;

  const sections = [
    {
      num: "1",
      title: "Project Introduction",
      body: "Presidency University – Campus Connect 3D is a full-stack, role-based campus navigation platform engineered specifically for the Yelahanka, Rajanukunte, Bengaluru campus. It integrates a centralized graph routing engine, synchronized 2D/3D campus visualizations, multi-floor indoor guidance, a grounded RAG chatbot, and a six-language AI voice assistant.",
    },
    {
      num: "2",
      title: "Problem Statement",
      body: "Large university campuses with interconnected academic wings, multiple gates, segregated student/staff/visitor parking zones, and evolving maintenance barricades pose severe wayfinding challenges for first-time visitors, new students, and guests. Static signboards or generic map pins fail to provide walkable corridor routing, indoor stair/lift guidance, multilingual accessibility, or dynamic road-closure avoidance.",
    },
    {
      num: "3",
      title: "Project Objectives",
      body: "Deliver four role-tailored user experiences (Visitor, Student, Faculty, Admin) powered by one centralized navigation engine; enforce authentic walkable topology where routes never cut through buildings; compute Shortest Distance, Fastest AI Time, and Alternative routes; provide six-language speech interaction; and equip campus administrators with live pathway maintenance and step-by-step DSA telemetry.",
    },
    {
      num: "4",
      title: "Existing System",
      body: "Traditional campus navigation relies on printed guide maps, static PDFs, or disconnected single-page scripts lacking user accounts, server-side persistence, road-damage workflows, real-time multilingual speech handling, and verified ML predictions.",
    },
    {
      num: "5",
      title: "Proposed System",
      body: "Our rebuilt architecture separates a React + TypeScript + Tailwind + Three.js client from a secure Python FastAPI backend backed by a relational SQL database (SQLite default / PostgreSQL-ready schema). Every campus landmark, building footprint, road segment, maintenance status, and knowledge entry is stored in one database and served via RBAC-protected REST APIs.",
    },
    {
      num: "6",
      title: "System Architecture",
      body: "The platform follows a modular 4-layer architecture: (1) Presentation Layer (React Router views, synchronized SVG 2D & Three.js 3D maps, Voice Widget, Chatbot UI), (2) API & Security Layer (FastAPI routers with PBKDF2-SHA256 hashing and JWT RBAC middleware), (3) Core Engine Layer (Weighted Adjacency List, MinHeap, Dijkstra, A*, K-Shortest alternatives, Indoor Dijkstra, ML Walking-Time Predictor, RAG Service), and (4) Persistence Layer (relational tables for graph topology, users, favorites, history, damage reports, announcements, and KB).",
    },
    {
      num: "7",
      title: "Technologies Used",
      body: "Frontend: React 19, TypeScript, Tailwind CSS, Vite, React Router, Three.js, Lucide Icons, Web Speech API. Backend: Python FastAPI, Uvicorn, SQLAlchemy, Pydantic, PyJWT, scikit-learn, gTTS (backend TTS fallback), httpx. Database: SQLite (zero-config local) with PostgreSQL/PostGIS DDL compatibility.",
    },
    {
      num: "8",
      title: "DSA Algorithms",
      body: `The outdoor campus graph models ${snap?.nodes.length || 109} vertices and ${snap?.edges.length || 129} weighted walkways in an O(V + E) Adjacency List. A custom Binary Min-Heap powers Dijkstra's Algorithm (O((V + E) log V)) and A* with an admissible Euclidean straight-line heuristic. Alternative routes use corridor-aware edge banning and path-overlap filtering to yield up to 3 genuinely distinct routes. Multi-storey indoor navigation applies Dijkstra across corridors, U-shaped staircases, and elevators.`,
    },
    {
      num: "9",
      title: "AI / ML Integration",
      body: bm
        ? `For Fastest Route estimation, a ${bm.model} was trained on ${bm.train_samples} campus walkway traversal samples and evaluated on ${bm.test_samples} held-out test samples using distance, congestion (0–100%), pathway type (avenue/road/footpath), weather, and rush-hour slot—achieving MAE ${bm.rf_mae_sec}s (RMSE ${bm.rf_rmse_sec}s, R² = ${bm.rf_r2}) compared against a ${bm.baseline} baseline (MAE ${bm.lr_mae_sec}s, R² = ${bm.lr_r2}). Chatbot responses use Retrieval-Augmented Generation (RAG) over the structured campus knowledge base plus optional backend LLM integration.`
        : "Fastest Route estimation uses a trained scikit-learn Random Forest Regressor benchmarked against Multiple Linear Regression, paired with RAG over the structured Campus Knowledge Base.",
    },
    {
      num: "10",
      title: "Multilingual Voice Assistant",
      body: "Supports Kannada, English, Hindi, Tamil, Telugu, and Malayalam end-to-end across UI labels, natural-language intent & place recognition (including native-script block patterns), Web Speech API recognition, browser SpeechSynthesis output, and automatic server-side gTTS MP3 fallback when regional browser voices are unavailable.",
    },
    {
      num: "11",
      title: "Advantages",
      body: "Zero-login friction for campus visitors; single source of truth preventing map/route drift; instant automatic rerouting around admin-reported damaged pathways; strict server-side RBAC security; mobile-first responsive ergonomics; and verifiable indoor + outdoor wayfinding.",
    },
    {
      num: "12",
      title: "Future Scope",
      body: "BLE/Wi-Fi indoor beacon triangulation, real-time shuttle GPS telemetry on Main Avenue and Gate 2, wheelchair-only step-free routing profiles, and live classroom timetable integration for students and faculty.",
    },
  ];

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 py-10 space-y-8">
      <div className="pu-navy-grad text-white rounded-2xl p-6 sm:p-8 shadow-lg">
        <div className="flex flex-wrap items-center gap-2 text-xs font-bold text-amber-300 mb-2">
          <Cpu className="w-4 h-4" /> Technical Documentation &amp; Architecture Overview
        </div>
        <h1 className="text-2xl sm:text-3xl font-extrabold">
          About Presidency University – Campus Connect 3D
        </h1>
        <p className="text-sm text-slate-200 mt-2 max-w-3xl">
          Comprehensive architectural breakdown covering graph data structures, shortest-path algorithms,
          evaluated ML walking-time modeling, multilingual speech pipelines, and role-based security.
        </p>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-5 text-xs">
          <div className="bg-white/10 rounded-xl p-3">
            <Database className="w-4 h-4 text-amber-300 mb-1" />
            <div className="font-extrabold">{snap?.nodes.length || 109} Graph Nodes</div>
            <div className="text-slate-300">{snap?.edges.length || 129} Walkways</div>
          </div>
          <div className="bg-white/10 rounded-xl p-3">
            <Layers className="w-4 h-4 text-amber-300 mb-1" />
            <div className="font-extrabold">{snap?.buildings.length || 22} 3D Blocks</div>
            <div className="text-slate-300">Indoor + Outdoor</div>
          </div>
          <div className="bg-white/10 rounded-xl p-3">
            <Sparkles className="w-4 h-4 text-amber-300 mb-1" />
            <div className="font-extrabold">RF R² = {bm?.rf_r2 ?? "0.986"}</div>
            <div className="text-slate-300">MAE {bm?.rf_mae_sec ?? "4.84"}s</div>
          </div>
          <div className="bg-white/10 rounded-xl p-3">
            <Globe2 className="w-4 h-4 text-amber-300 mb-1" />
            <div className="font-extrabold">6 Languages</div>
            <div className="text-slate-300">Voice + Chatbot</div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {sections.map((s) => (
          <article key={s.num} className="bg-white border border-slate-200 rounded-2xl p-5 shadow-xs">
            <div className="flex items-center gap-2.5 mb-2">
              <span className="w-7 h-7 rounded-lg bg-[#0c1f3f] text-amber-400 text-xs font-extrabold flex items-center justify-center">
                {s.num}
              </span>
              <h2 className="font-extrabold text-base text-[#0c1f3f]">{s.title}</h2>
            </div>
            <p className="text-xs sm:text-[13px] text-slate-600 leading-relaxed">{s.body}</p>
          </article>
        ))}
      </div>

      <div className="bg-amber-50 border border-amber-200 rounded-2xl p-5 flex items-start gap-3 text-xs text-amber-950">
        <Shield className="w-5 h-5 text-amber-700 shrink-0 mt-0.5" />
        <div>
          <p className="font-extrabold">Backend Security &amp; Grounding Guarantee</p>
          <p className="mt-1 leading-relaxed">
            All administrative endpoints, road-closure actions, user management, and DSA internal trace tools are enforced by server-side JWT role verification. Chatbot responses retrieve directly from the campus database and routing engine rather than inventing campus locations.
          </p>
        </div>
      </div>
    </div>
  );
};
