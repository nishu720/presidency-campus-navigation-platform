import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Building2,
  Compass,
  Cpu,
  GraduationCap,
  Layers,
  MapPin,
  Mic,
  Navigation,
  Route,
  ShieldCheck,
  Sparkles,
  UserCheck,
  Users,
} from "lucide-react";
import { api } from "../services/api";
import type { CampusGraphSnapshot } from "../types/campus";

export const HomePage: React.FC = () => {
  const [snap, setSnap] = useState<CampusGraphSnapshot | null>(null);

  useEffect(() => {
    api.getGraph().then(setSnap).catch(() => {});
  }, []);

  const features = [
    {
      icon: Layers,
      title: "Synchronized 2D & 3D Campus Maps",
      desc: "Switch seamlessly between the Presidency University guide map, vector plan, satellite view, and an interactive Three.js 3D campus with Day/Dusk/Night lighting.",
    },
    {
      icon: Route,
      title: "Dijkstra & A* Route Optimization",
      desc: "Centralized Binary Min-Heap and Weighted Adjacency List compute Shortest Distance, Fastest AI Route, and genuinely distinct Alternative Routes.",
    },
    {
      icon: Mic,
      title: "6-Language AI Voice Assistant",
      desc: "Speak naturally and listen to turn-by-turn directions in Kannada, English, Hindi, Tamil, Telugu, and Malayalam.",
    },
    {
      icon: Sparkles,
      title: "Grounded RAG Campus Assistant",
      desc: "Ask about buildings, Food Points, Library, Medical Room, ATMs, Parking, or indoor classrooms—every answer is grounded in live campus data.",
    },
    {
      icon: Navigation,
      title: "Real-Time GPS & Walk Simulation",
      desc: "Track live on-campus GPS coordinates or preview any walkable corridor with the animated 2D/3D walk simulator.",
    },
    {
      icon: Building2,
      title: "Multi-Floor Indoor Guidance",
      desc: "Navigate inside academic blocks floor-by-floor with U-shaped staircases and animated lifts computed via indoor Dijkstra.",
    },
  ];

  const steps = [
    {
      num: "01",
      title: "Choose Origin & Destination",
      desc: "Pick any gate, parking lot, block, or facility—or speak your destination in any of 6 languages.",
    },
    {
      num: "02",
      title: "Compute Walkable Routes",
      desc: "Our central DSA engine finds Shortest, Fastest (AI Walk Time), and Alternative routes avoiding closed roads and buildings.",
    },
    {
      num: "03",
      title: "Follow Live 2D / 3D Directions",
      desc: "Explore the 3D campus model, listen to spoken turn-by-turn steps, or step inside a block to locate your classroom.",
    },
  ];

  const roleCards = [
    {
      title: "Visitor Portal",
      badge: "No Login Required",
      icon: Compass,
      to: "/visitor",
      accent: "border-amber-400 bg-amber-50/40",
      btn: "bg-amber-500 hover:bg-amber-400 text-[#0c1f3f]",
      cta: "Start Visitor Navigation",
      desc: "Instant public access to 2D/3D campus navigation, AI chatbot, 6-language voice assistant, parking, and campus facilities.",
    },
    {
      title: "Student Dashboard",
      badge: "Authenticated",
      icon: GraduationCap,
      to: "/login?role=student",
      accent: "border-blue-300 bg-white",
      btn: "bg-[#0c1f3f] hover:bg-[#16325c] text-white",
      cta: "Student Login",
      desc: "Personalized profile, saved favourite blocks, frequently visited places, navigation history, and student announcements.",
    },
    {
      title: "Faculty Dashboard",
      badge: "Authenticated",
      icon: UserCheck,
      to: "/login?role=faculty",
      accent: "border-teal-300 bg-white",
      btn: "bg-teal-700 hover:bg-teal-600 text-white",
      cta: "Faculty Login",
      desc: "Dedicated faculty dashboard sharing the central navigation engine, saved rooms, parking zones, and campus circulars.",
    },
    {
      title: "Admin Control Centre",
      badge: "Restricted RBAC",
      icon: ShieldCheck,
      to: "/login?role=admin",
      accent: "border-slate-300 bg-white",
      btn: "bg-slate-900 hover:bg-slate-800 text-white",
      cta: "Admin Login",
      desc: "Manage locations, road closures, damaged pathways, step-by-step Dijkstra/A* DSA visualizer, user accounts, and chatbot KB.",
    },
  ];

  return (
    <div>
      {/* Hero Section */}
      <section className="pu-navy-grad text-white relative overflow-hidden">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-14 sm:py-20 grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
          <div className="lg:col-span-7 space-y-6">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 border border-white/15 text-amber-300 text-xs font-bold">
              <MapPin className="w-3.5 h-3.5" />
              Presidency University · Yelahanka, Bengaluru
            </div>
            <h1 className="text-3xl sm:text-5xl font-extrabold tracking-tight leading-[1.12]">
              Presidency University{" "}
              <span className="text-amber-400">Campus Connect 3D</span>
            </h1>
            <p className="text-slate-200 text-sm sm:text-base max-w-2xl leading-relaxed">
              An intelligent, multilingual 2D &amp; 3D campus navigation platform powered by{" "}
              <b>Dijkstra &amp; A* route optimization</b>, a <b>6-language AI voice assistant</b>, and
              real-time walkable path intelligence across every block, gate, and facility.
            </p>

            {/* Prominent Action Buttons */}
            <div className="flex flex-wrap gap-3 pt-1">
              <Link
                to="/visitor"
                className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-amber-500 hover:bg-amber-400 text-[#091833] font-extrabold text-sm shadow-lg transition"
              >
                <Navigation className="w-4 h-4" />
                Start Navigation (No Login)
              </Link>
              <Link
                to="/explore"
                className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-white/10 hover:bg-white/20 border border-white/25 text-white font-bold text-sm transition"
              >
                <Compass className="w-4 h-4 text-amber-300" />
                Explore Campus
              </Link>
            </div>

            <div className="flex flex-wrap gap-2.5 pt-1 text-xs">
              <Link
                to="/login?role=student"
                className="px-3.5 py-2 rounded-lg bg-white text-[#091833] font-bold hover:bg-slate-100 transition"
              >
                Student Login
              </Link>
              <Link
                to="/login?role=faculty"
                className="px-3.5 py-2 rounded-lg bg-white/15 hover:bg-white/25 text-white font-bold border border-white/20 transition"
              >
                Faculty Login
              </Link>
              <Link
                to="/login?role=admin"
                className="px-3.5 py-2 rounded-lg bg-white/15 hover:bg-white/25 text-white font-bold border border-white/20 transition"
              >
                Admin Login
              </Link>
            </div>
          </div>

          {/* Interactive Campus Preview Card */}
          <div className="lg:col-span-5">
            <div className="bg-white/10 backdrop-blur border border-white/20 rounded-2xl p-4 shadow-2xl space-y-3">
              <div className="flex items-center justify-between text-xs">
                <span className="font-bold text-amber-300 flex items-center gap-1.5">
                  <Sparkles className="w-4 h-4" /> Live Campus Map Preview
                </span>
                <span className="text-slate-300">
                  {snap ? `${snap.nodes.length} Nodes · ${snap.edges.length} Pathways` : "755×1065 Campus Grid"}
                </span>
              </div>
              <div className="relative rounded-xl overflow-hidden border border-white/20 bg-white aspect-[4/3]">
                <img
                  src="/maps/campus_guide.jpg"
                  alt="Presidency University Official Campus Guide Map"
                  className="w-full h-full object-cover object-center"
                />
                <div className="absolute inset-0 bg-gradient-to-t from-[#091833]/85 via-transparent to-transparent flex flex-col justify-end p-4">
                  <div className="text-white text-xs font-bold mb-2">
                    Main Gate → Fountain Plaza → Academic Spine &amp; 3D Blocks
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <Link
                      to="/visitor?from=MG&to=AUD"
                      className="px-3 py-1.5 rounded-lg bg-amber-500 text-[#091833] text-xs font-extrabold inline-flex items-center gap-1"
                    >
                      Route to Auditorium <ArrowRight className="w-3.5 h-3.5" />
                    </Link>
                    <Link
                      to="/visitor?from=S2W&to=D"
                      className="px-3 py-1.5 rounded-lg bg-white/90 text-[#091833] text-xs font-bold"
                    >
                      S2W Parking → D Block
                    </Link>
                  </div>
                </div>
              </div>
              <div className="grid grid-cols-3 gap-2 text-center text-[11px]">
                <div className="bg-white/10 rounded-lg p-2">
                  <div className="font-extrabold text-amber-300">2D + 3D</div>
                  <div className="text-slate-300">Synced Views</div>
                </div>
                <div className="bg-white/10 rounded-lg p-2">
                  <div className="font-extrabold text-amber-300">6 Languages</div>
                  <div className="text-slate-300">Voice &amp; Chat</div>
                </div>
                <div className="bg-white/10 rounded-lg p-2">
                  <div className="font-extrabold text-amber-300">Dijkstra / A*</div>
                  <div className="text-slate-300">3 Route Options</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Main Features */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 py-14">
        <div className="text-center max-w-2xl mx-auto mb-10">
          <span className="text-xs font-extrabold uppercase tracking-wider text-amber-700">Platform Capabilities</span>
          <h2 className="text-2xl sm:text-3xl font-extrabold text-[#0c1f3f] mt-1">
            Built for Accuracy, Accessibility &amp; Speed
          </h2>
          <p className="text-sm text-slate-600 mt-2">
            Every role connects to a single source-of-truth campus graph, guaranteeing safe walkable paths that never cross buildings or closed zones.
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {features.map((f) => (
            <div
              key={f.title}
              className="bg-white border border-slate-200 rounded-2xl p-6 shadow-xs hover:shadow-md transition"
            >
              <div className="w-11 h-11 rounded-xl bg-[#0c1f3f] text-amber-400 flex items-center justify-center mb-4">
                <f.icon className="w-5 h-5" />
              </div>
              <h3 className="font-extrabold text-base text-[#0c1f3f] mb-2">{f.title}</h3>
              <p className="text-xs text-slate-600 leading-relaxed">{f.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* How It Works */}
      <section className="bg-white border-y border-slate-200 py-14">
        <div className="max-w-7xl mx-auto px-4 sm:px-6">
          <div className="text-center max-w-xl mx-auto mb-10">
            <span className="text-xs font-extrabold uppercase tracking-wider text-amber-700">Workflow</span>
            <h2 className="text-2xl sm:text-3xl font-extrabold text-[#0c1f3f] mt-1">How Campus Connect 3D Works</h2>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {steps.map((s) => (
              <div key={s.num} className="rounded-2xl bg-slate-50 border border-slate-200 p-6">
                <div className="text-2xl font-extrabold text-amber-600 mb-2">{s.num}</div>
                <h3 className="font-extrabold text-base text-[#0c1f3f] mb-1.5">{s.title}</h3>
                <p className="text-xs text-slate-600 leading-relaxed">{s.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Role Access Cards */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 py-14">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between mb-8 gap-2">
          <div>
            <span className="text-xs font-extrabold uppercase tracking-wider text-amber-700 flex items-center gap-1">
              <Users className="w-3.5 h-3.5" /> Role-Based Experience
            </span>
            <h2 className="text-2xl sm:text-3xl font-extrabold text-[#0c1f3f] mt-1">
              Four Dedicated User Interfaces
            </h2>
          </div>
          <Link to="/about" className="text-xs font-bold text-[#0c1f3f] hover:underline inline-flex items-center gap-1">
            <Cpu className="w-4 h-4 text-amber-600" /> View Technical Architecture →
          </Link>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-5">
          {roleCards.map((c) => (
            <div key={c.title} className={`rounded-2xl border-2 p-5 flex flex-col justify-between shadow-xs ${c.accent}`}>
              <div>
                <div className="flex items-center justify-between mb-3">
                  <div className="w-10 h-10 rounded-xl bg-[#0c1f3f] text-amber-400 flex items-center justify-center">
                    <c.icon className="w-5 h-5" />
                  </div>
                  <span className="text-[10px] font-extrabold uppercase px-2.5 py-1 rounded-full bg-slate-100 text-slate-700 border border-slate-200">
                    {c.badge}
                  </span>
                </div>
                <h3 className="font-extrabold text-base text-[#0c1f3f] mb-1.5">{c.title}</h3>
                <p className="text-xs text-slate-600 leading-relaxed mb-5">{c.desc}</p>
              </div>
              <Link
                to={c.to}
                className={`w-full text-center py-2.5 px-3 rounded-xl text-xs font-extrabold transition ${c.btn}`}
              >
                {c.cta}
              </Link>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
};
