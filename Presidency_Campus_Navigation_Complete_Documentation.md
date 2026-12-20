# Presidency University – Campus Connect 3D
## Complete Technical Architecture, System Analysis, DSA/AI Engineering & Admin Panel Reference Documentation

| Document Attribute | Verified Value |
|---|---|
| **Platform Name** | Presidency University – Campus Connect 3D (`v2.0.0`) |
| **Target Campus** | Presidency University, Itgalpur, Rajanukunte, Yelahanka, Bengaluru, Karnataka 560119 |
| **Source Repository** | `C:\Users\user\.gemini\antigravity\scratch\presidency-campus-connect-platform` |
| **Backend Stack** | Python 3.10+, FastAPI, Uvicorn, SQLAlchemy 2.0, SQLite (`campus_connect.db`), PyJWT, scikit-learn, gTTS |
| **Frontend Stack** | React 19.1, TypeScript ~5.8, Vite 6.3/6.4, Tailwind CSS v4.1, React Router 7.6, Three.js r128 + `0.176.0`, Lucide Icons |
| **Graph Scale (Seeded)** | `109` Campus Nodes (`52` named + `57` unnamed junctions), `129` Pathway Edges, `22` 3D Buildings, `6` Parking Lots |
| **ML Model Performance** | Random Forest Regressor (`90` trees): MAE `4.84s`, RMSE `6.77s`, R² `0.986` (`2,400` synthetic samples) |
| **Supported Voice Languages** | 6 Languages: English (`en-IN`), Kannada (`kn-IN`), Hindi (`hi-IN`), Tamil (`ta-IN`), Telugu (`te-IN`), Malayalam (`ml-IN`) |
| **Audit Scope Note** | Every endpoint, schema, UI field, database column, and workflow is documented strictly from inspected source code. Unimplemented/partial features are explicitly flagged. |

---

## Table of Contents

1. [Project Overview](#chapter-1-project-overview)
2. [Technology Stack – Detailed Explanation](#chapter-2-technology-stack--detailed-explanation)
3. [Complete Frontend Explanation](#chapter-3-complete-frontend-explanation)
4. [Complete Backend Explanation & Full API Catalog](#chapter-4-complete-backend-explanation--full-api-catalog)
5. [Database Structure and Relationships](#chapter-5-database-structure-and-relationships)
6. [DSA and Campus Navigation – Detailed Working](#chapter-6-dsa-and-campus-navigation--detailed-working)
7. [AI and Machine Learning Implementation](#chapter-7-ai-and-machine-learning-implementation)
8. [Admin Dashboard – Complete Field-by-Field Specification](#chapter-8-admin-dashboard--complete-field-by-field-specification)
   - [8.1 Admin Dashboard Overview (`monitoring` Tab)](#81-admin-dashboard-overview-monitoring-tab)
   - [8.2 Campus Nodes & Locations Management (`locations` Tab)](#82-campus-nodes--locations-management-locations-tab)
   - [8.3 Buildings Management (Backend API vs UI Audit)](#83-buildings-management-backend-api-vs-ui-audit)
   - [8.4 Pathways & Campus Edges Management (`roads` Tab)](#84-pathways--campus-edges-management-roads-tab)
   - [8.5 Damaged Road Reports (`damage` Tab)](#85-damaged-road-reports-damage-tab)
   - [8.6 User Management (`users` Tab)](#86-user-management-users-tab)
   - [8.7 Chatbot Knowledge Base Management (`chatbot` Tab)](#87-chatbot-knowledge-base-management-chatbot-tab)
   - [8.8 Unanswered Questions Management (`chatbot` Tab)](#88-unanswered-questions-management-chatbot-tab)
   - [8.9 Announcements Management (`monitoring` Tab + Backend API Audit)](#89-announcements-management-monitoring-tab--backend-api-audit)
   - [8.10 DSA Visualization and Control Centre (`dsa` Tab)](#810-dsa-visualization-and-control-centre-dsa-tab)
   - [8.11 Other Admin Features & Unexposed Endpoint Audit](#811-other-admin-features--unexposed-endpoint-audit)
9. [Authentication, Security and Permissions](#chapter-9-authentication-security-and-permissions)
10. [Complete User Workflows](#chapter-10-complete-user-workflows)
11. [API and Component Relationship Diagrams](#chapter-11-api-and-component-relationship-diagrams)
12. [Project Limitations and Future Improvements](#chapter-12-project-limitations-and-future-improvements)

---

## Chapter 1: Project Overview

### 1.1 What the Project Is
**Presidency University – Campus Connect 3D** is an interactive, role-based, multilingual web platform built for navigating and administering the Presidency University campus in Bengaluru. Unlike static campus maps or disconnected 3D viewer prototypes, the platform combines a centralized Python FastAPI + SQLAlchemy backend, an SQLite relational graph database (`campus_connect.db`), a custom Data Structures and Algorithms (DSA) pathfinding engine (`Dijkstra`, `A*`, and `Binary MinHeap`), a `scikit-learn` Random Forest walking-time estimator, synchronized 2D SVG and Three.js 3D exterior/indoor visualizations, a Retrieval-Augmented Generation (RAG) campus chatbot, and a six-language speech interface.

### 1.2 Why It Was Developed & Problems It Solves
Large multi-wing university campuses with interconnected academic blocks (`D`, `E`, `F`, `H`, `J`, `K`, `L`, `N`, `P`, `Q`, `R`, `S`, `U`, `HR`, `MBA`, `COE`, `DSA`, `ADM`, `REG`, `LIB`, `AUD`), multiple entry gates (`MG`, `G2`, `EX`, `TRE`, `MR3`, `TW2`), vehicle-segregated parking zones (`MSP`, `VP`, `S2W`, `P4W`, `F2W`, `F4W`), and periodic construction blockages create persistent wayfinding friction:
- First-time visitors and parents struggle to locate Admissions, Registrar, Fee Counters, Medical Room, Parking lots, or Auditorium without manual directions.
- Generic GPS apps draw straight lines or miss internal pedestrian walkways, courtyards, restricted corridors, and multi-storey staircases/lifts.
- Static campus PDFs cannot dynamically avoid temporarily damaged or barricaded paths.
- Multilingual visitors speaking Kannada, Hindi, Tamil, Telugu, or Malayalam frequently face English-only signage.

### 1.3 Main Objectives
1. Serve **four user experiences** — **Visitor** (public, zero login), **Student**, **Faculty**, and **Administrator** — over a **single centralized campus graph and routing engine**.
2. Enforce **walkable topology** (`109` vertices, `129` edges mapped onto `755 × 1065` pixel campus geometry at `1.2 m/px`), preventing routes from cutting across buildings or closed edges.
3. Compute up to **three distinct route options** per query (**Shortest Distance**, **Fastest Route**, **Alternative Route**) using `Dijkstra` and `A*` backed by a `Binary MinHeap`.
4. Provide **indoor floor-by-floor navigation** (stairs vs. lifts across ground and upper floors, including the default live anchor inside **L Block, First Floor**, room `L-103`).
5. Deliver a **grounded six-language AI chatbot and voice assistant** validated against Unicode script-mixing leaks.
6. Equip campus administrators with a server-protected **Control Centre** for graph CRUD, interactive map path closures, damage reporting, live step-by-step DSA telemetry visualization, user governance, announcements, and KB management.

### 1.4 Target Users
- **Campus Visitors & Parents (`/visitor`):** Zero-authentication navigation, AI Q&A, voice guidance, emergency facilities, and 360° campus tour.
- **Students (`/student`):** Authenticated portal sharing the same routing engine plus personal profile editor, favourite locations, frequent destinations, trip history, and student circulars.
- **Faculty Members (`/faculty`):** Separate modular dashboard (`FacultyDashboard.tsx`) with dedicated faculty parking shortcuts (`F2W -> HR`, `F4W -> AUD`), saved spots, history, and faculty announcements.
- **Campus Operations Administrators (`/admin`):** Restricted Control Centre managing physical topology, road closures, damage logs, DSA step traces, user access, KB entries, and broadcasts.

### 1.5 Overall System Architecture & Communication Workflow
<!-- DIAGRAM:01_system_architecture.png -->

The platform executes in a strict **4-layer architecture**:
1. **Website Load (`GET /`, `/visitor`):** FastAPI (`backend/app/main.py`) runs `lifespan()` on startup to create schema tables (`Base.metadata.create_all`), seed data (`seed_database()`), warm up `WalkingTimePredictor`, and serve the compiled Vite SPA (`frontend/dist/index.html`) or REST routes (`/api/*`).
2. **Graph Hydration (`GET /api/campus/graph`):** On mounting `NavigationWorkspace`, React fetches the live snapshot (`config`, `ml_benchmark`, `109` nodes, `129` edges, `22` buildings, `6` parking lots, and role-filtered `announcements`) and calls `window.__LEGACY_3D__.syncCampusData()` so Three.js uses database coordinates as its single source of truth.
3. **Route Calculation (`POST /api/navigation/route` + `POST /api/navigation/indoor`):** Selecting origins/destinations triggers FastAPI `calculate_routes()`, which builds `CampusGraphEngine` from live SQLAlchemy rows, runs `Dijkstra` or `A*` with ML edge weights, formats localized step-by-step instructions and phonetic speech text, logs `NavigationHistory` (if `record_history=True`), and returns polylines synchronized across 2D SVG and 3D WebGL.
4. **Chatbot & Voice (`POST /api/chatbot/ask` + `GET /api/chatbot/tts`):** User queries (typed or Web Speech recognized) run through campus phonetic normalization, intent & place extraction, shared route calculation or KB retrieval, optional LLM polish, strict script-isolation validation, and hybrid browser/gTTS speech playback.
5. **Admin Governance (`/api/admin/*`, `/api/navigation/dsa-trace`):** Requests carrying a `Bearer` JWT are verified by `require_roles("admin")`; edge closures or damage reports mutate `campus_edges` in SQLite so subsequent Visitor/Student/Faculty routes immediately reroute around closed corridors.

---

## Chapter 2: Technology Stack – Detailed Explanation

### 2.1 Primary Technologies Specification

| Technology | What It Is & Why Used | Where Implemented | Component Interaction & Practical Example |
|---|---|---|---|
| **React (`^19.1.0`)** | Component-based UI library driving declarative views and interactive state across public pages and dashboards. Chosen for modular component reuse (`NavigationWorkspace` shared across Visitor, Student, Faculty). | `frontend/src/App.tsx`, `pages/*.tsx`, `components/*.tsx`, `context/AuthContext.tsx` | `AuthProvider` wraps `BrowserRouter`; `NavigationWorkspace` coordinates `CampusMap3D`, `CampusMap2D`, `VoiceAssistantWidget`, and `ChatbotPanel` via React hooks (`useState`, `useEffect`, `useMemo`, `useRef`). Example: toggling `mapMode` switches `3D` and `2D` maps while keeping `fromId="L"`, `toId="AUD"`, and `effectiveLivePos` synchronized. |
| **TypeScript (`~5.8.0`)** | Statically typed superset of JavaScript catching interface mismatches between backend JSON payloads and UI components at compile time. | `frontend/src/types/campus.ts`, `frontend/tsconfig.json`, all `.ts`/`.tsx` files | Strictly types `CampusNode`, `CampusEdge`, `BuildingData`, `LivePosition`, `RouteResponse`, `ChatbotResponse`, `LanguageCode`, and `AuthUser`. Checked via `npx tsc --noEmit` and `tsc -b` inside `npm run build`. Example: `LivePosition` guarantees `floor?: number` and `buildingId?: string` stay consistent between `NavigationWorkspace`, `CampusMap3D`, and `CampusMap2D`. |
| **Vite (`^6.3.0`)** | High-speed ESM dev server and Rollup production bundler compiling JSX/TSX and Tailwind into hashed static bundles (`frontend/dist/`). | `frontend/vite.config.ts`, `frontend/package.json` | During dev (`npm run dev` on port `5173`), Vite proxies `/api/*` requests directly to `http://127.0.0.1:8000` (`vite.config.ts:10`). In production (`npm run build`), builds `dist/assets/index-*.js` served by FastAPI `StaticFiles` at port `8000`. |
| **Tailwind CSS (`^4.1.0`)** | Utility-first CSS framework paired with `@tailwindcss/vite` plugin for responsive desktop/mobile design and consistent Navy/Gold branding. | `frontend/src/index.css` (`@import "tailwindcss";`), all JSX `className` attributes | Uses custom CSS variables (`--pu-navy: #0c1f3f`, `--pu-gold`), `.pu-navy-grad`, `.voice-listening-ring`, and responsive breakpoints (`lg:hidden` phone layout vs. `hidden lg:block` 12-column desktop grid). |
| **Three.js (`r128` vendor + `^0.176.0`)** | WebGL 3D rendering engine driving the interactive exterior campus scene and cutaway multi-floor building viewer. Note: the active canvas scenes load `/vendor/three.min.js` (r128) + `OrbitControls.js` wrapped cleanly by React `CampusMap3D` and `Indoor3DModal`; `three` npm package is also listed in `package.json`. | `frontend/public/vendor/three.min.js`, `frontend/public/legacy3d/scene3d.js`, `indoor.js`, `CampusMap3D.tsx`, `Indoor3DModal.tsx` | `CampusMap3D` calls `window.__LEGACY_3D__.syncCampusData()` with backend DB coordinates, instantiates `new CampusScene3D(...)`, and renders PBR textured multi-storey buildings (`FL=0.42`), fountain ripples, Day/Dusk/Night skies, animated route chevrons, walking avatar, and translucent cutaway L Block revealing its First-Floor blue beacon. |
| **Python (`3.10+`)** | Primary backend language powering REST services, database ORM, DSA graph algorithms, ML training/inference, NLP validation, and TTS caching. | `backend/app/**/*.py`, `backend/tests/*.py` | Runs via `backend/.venv` orchestrating Uvicorn ASGI worker and synchronous/concurrent SQLAlchemy database sessions. |
| **FastAPI (`>=0.115.0`)** | Modern Python ASGI web framework providing OpenAPI docs, Pydantic request validation, `Depends()` dependency injection for RBAC, and SPA static serving. | `backend/app/main.py`, `backend/app/routers/*.py` | Registers 6 domain routers (`/api/auth`, `/api/campus`, `/api/navigation`, `/api/chatbot`, `/api/user`, `/api/admin`), CORS middleware, `/api/health`, and catch-all SPA `FileResponse`. Example: `@router.post("/route")` validates `RouteRequest` and returns structured JSON routes or HTTP 400 on invalid nodes. |
| **SQLite (`campus_connect.db`)** | Zero-configuration file-backed relational SQL database storing campus topology, users, logs, favorites, damage reports, and multilingual KB entries. Also ships PostgreSQL/PostGIS DDL in `schema.sql`. | `backend/campus_connect.db`, `backend/app/database.py`, `backend/schema.sql` | Controlled via `DATABASE_URL` in `backend/app/config.py` (`check_same_thread=False` enabled for SQLite FastAPI threads). Automatically seeded via `seed_database(db)` at startup when empty. |
| **SQLAlchemy (`>=2.0.30`)** | Python SQL toolkit and ORM mapping Python classes (`models.py`) to database tables and cascading foreign keys cleanly across queries. | `backend/app/database.py`, `backend/app/models.py`, all routers & services | Provides `SessionLocal` generator (`get_db()`), declarative `Base`, `func` aggregations (used in `analytics_service.py` & `user_router.py`), and `ondelete="CASCADE"` cleanup (e.g., deleting a `CampusNode` cascades to connected `CampusEdge` rows). |
| **JWT (`PyJWT>=2.8.0`)** | Stateless cryptographic Bearer token mechanism carrying user ID, username, role, `iat`, and `exp` claims (`HS256`, default 720-minute TTL). | `backend/app/auth.py` (`create_access_token`, `decode_token`), `frontend/src/services/api.ts` | On login (`POST /api/auth/login`), backend encodes signed JWT and returns it to React; React persists it in `localStorage("pu_cc3d_token")` and injects `Authorization: Bearer <token>` headers on subsequent protected API calls. |
| **Scikit-learn (`>=1.3.0`)** | Python ML library used to build, evaluate, and run the `RandomForestRegressor` walking-time prediction pipeline vs. `LinearRegression` baseline. | `backend/app/ml/train_walking_model.py`, `walking_predictor.py`, `walking_rf_model.joblib`, `metrics.json` | Combines `ColumnTransformer`, `OneHotEncoder`, and 90 decision trees (`RandomForestRegressor`) trained on `2,400` campus walkway scenarios; invoked per edge by `CampusGraphEngine.edge_weight()` when `weight_mode == "time"`. |
| **Dijkstra Algorithm** | Non-negative edge-weighted shortest-path graph algorithm guaranteeing minimum total cost (`O((V + E) log V)`). Also powers indoor room-to-room routing. | `backend/app/dsa/campus_graph.py` (`shortest_path`), `backend/app/dsa/indoor_graph.py` (`route`) | Explores campus walkways from source using `MinHeap` priorities with zero heuristic (`h=0`), ignoring edges where `is_closed=True`, `is_accessible=False`, or `maintenance_status != "open"`. Example: `MG -> D` evaluates `69` nodes (`79` relaxations) to find the `642 m` shortest route. |
| **`A*` Algorithm** | Heuristic-guided shortest-path search accelerating target-directed traversal (`f(n) = g(n) + h(n)`) while preserving optimality via an admissible Euclidean bound. | `backend/app/dsa/campus_graph.py` (`_heuristic`, `shortest_path` when `algo == "astar"`) | Computes straight-line distance `hypot(dx, dy) * 1.2` (meters) divided by `MAX_OPTIMISTIC_SPEED_MPS = 1.65` in time mode. Example: on `MG -> D`, A* finds the exact same `642 m` route while visiting only `15` nodes (`26` relaxations) instead of `69`. |
| **Binary MinHeap** | Custom array-backed priority queue supporting `O(log V)` insertion (`push`) and minimum extraction (`pop`) plus deterministic tie-breaking `_seq` and non-mutating `snapshot()`. | `backend/app/dsa/min_heap.py` (`MinHeap[T]`), `frontend/index.html` (inline JS `MinHeap` for `indoor_data.js`) | Sifts tuples `(priority, seq, node_id)` to pop the frontier node with lowest cost/f-score in `shortest_path()`, and exports `pq.snapshot(10)` directly into the Admin DSA Control Centre step-trace viewer. |
| **Web Speech API** | Browser-native `SpeechRecognition` / `webkitSpeechRecognition` for live microphone voice capture and `window.speechSynthesis` for local speech synthesis. | `frontend/src/services/voice/speechRecognitionService.ts`, `ttsService.ts`, `VoiceAssistantWidget.tsx` | Configures strict BCP-47 locale (`kn-IN`, `hi-IN`, `ta-IN`, `te-IN`, `ml-IN`, `en-IN`), evaluates top 3 `maxAlternatives`, ranks `Natural`/`Google` local voices via `voiceschanged`, and handles error categories gracefully. |
| **gTTS (`>=2.5.1`)** | Python wrapper around Google Translate Text-to-Speech returning spoken `MP3` audio streams for reliable pronunciation across all 6 Indian/English locales. | `backend/app/services/speech_service.py`, `backend/app/routers/chatbot_router.py` (`/api/chatbot/tts`), `ttsService.ts` | Acts as the primary Indic voice backend when local browser `SpeechSynthesis` lacks natural Kannada/Hindi/Tamil/Telugu/Malayalam voices. Normalizes units/acronyms first, checks a `128`-clip thread-safe LRU cache, and streams `audio/mpeg` (or HTTP 503 offline fallback). |

### 2.2 Additional Libraries & Runtime Tooling Discovered
- **React Router DOM (`^7.6.0`):** Client-side SPA routing (`<BrowserRouter>`, `<Routes>`, `<Route>`, `<NavLink>`, `<Navigate>`, `useSearchParams`) handling deep links like `/visitor?from=S2W&to=D` (`HomePage` -> `VisitorDashboard`).
- **Lucide React (`^0.511.0`):** Vector UI icons across navigation bars, route cards, corner 3D map controls dropdown, and Admin tabs.
- **Pydantic & `pydantic-settings` (`>=2.7.0`, `>=2.2.0`):** Runtime JSON payload schema validation (`min_length`, regex `pattern`, bounds `ge`/`le`) in `backend/app/schemas.py` and `.env` loading in `backend/app/config.py`.
- **`httpx` (`>=0.27.0`):** Synchronous HTTP client inside `chatbot_service.py` for optional Gemini (`generativelanguage.googleapis.com`) and OpenAI (`api.openai.com`) backend polishing, plus `fastapi.testclient` backing `pytest`.
- **`joblib` (`>=1.3.0`), `NumPy` (`>=1.24.0`), `pandas` (`>=2.0.0`):** Dataset generation, serialization (`walking_rf_model.joblib`), and single-row DataFrame feature formatting for `WalkingTimePredictor`.
- **`Uvicorn` (`>=0.30.0`), `python-multipart` (`>=0.0.9`), `pytest` (`>=8.0.0`):** ASGI server (`uvicorn app.main:app`), dependency completeness, and `14`-test verification suite (`tests/test_backend.py` + `tests/test_voice_multilingual.py`).

---

## Chapter 3: Complete Frontend Explanation

### 3.1 Frontend Directory Structure (`frontend/`)
- `frontend/index.html`: Loads Google Font `Plus Jakarta Sans`, local `vendor/three.min.js` (r128), `vendor/OrbitControls.js`, `legacy3d/mapimg.js`, inline `CAMPUS_CONFIG` / `NODES` / `BUILDINGS` / `PARKING_LOTS` / JS `MinHeap` bridge, `legacy3d/indoor_data.js`, `scene3d.js`, `indoor.js`, exposes `window.__LEGACY_3D__`, and boots `/src/main.tsx`.
- `frontend/src/App.tsx`: Defines `AuthProvider`, `<BrowserRouter>`, and `AppShell` routes plus the built-in interactive **Mobile Phone Layout (`390 × 844` iframe preview)** toggled via Navbar `Phone View` button or `?layout=phone`.
- `frontend/src/context/AuthContext.tsx`: Manages authenticated `user`, async session validation (`GET /api/auth/me` on mount), JWT storage helpers, `login()`, `register()`, `logout()`, and persistent 6-language interface preference (`localStorage("pu_cc3d_lang")`).
- `frontend/src/services/api.ts`: Centralized HTTP client attaching `Authorization: Bearer <token>` from `localStorage("pu_cc3d_token")`, raising extracted FastAPI `detail` errors, and exporting typed methods for public, user, chatbot, navigation, and admin endpoints.
- `frontend/src/i18n/translations.ts`: Stores `LANGUAGES` metadata (`code`, `name`, `native`, `bcp47`, `gtts`, `sample_prompt`) and complete `UI_TEXT` localization dictionaries (`fromLabel`, `toLabel`, `findRoutes`, `swapLabel`, `map2D`, `map3D`, voice/chatbot labels, error strings) across all 6 languages.
- `frontend/src/types/campus.ts`: TypeScript domain types (`UserRole`, `LanguageCode`, `AlgoType`, `WeightMode`, `WeatherType`, `TimeSlotType`, `LivePosition`, `CampusNode`, `CampusEdge`, `BuildingData`, `ParkingLotData`, `RouteOption`, `RouteResponse`, `ChatbotResponse`, `CampusGraphSnapshot`).

### 3.2 Core Pages (`frontend/src/pages/`)
| File | Route | Auth | Purpose, Elements Displayed & Backend APIs |
|---|---|---|---|
| `HomePage.tsx` | `/` | Public | Hero banner with prominent **Start Navigation (No Login)**, **Explore Campus**, **Student Login**, **Faculty Login**, and **Admin Login** CTAs; live Campus Preview card fetching `GET /api/campus/graph` with quick links to Auditorium & `S2W -> D Block`; 6-card features showcase; 3-step workflow; 4 role portal cards. |
| `AboutPage.tsx` | `/about` | Public | 12 technical cards covering Intro, Problem Statement, Objectives, Existing vs. Proposed System, 4-Layer Architecture, Stack, DSA metrics, ML stats (`MAE 4.84s`, `R² 0.986` hydrated live from `GET /api/campus/graph`), 6-language Voice AI, Advantages, and Future Scope. |
| `ExploreCampusPage.tsx` | `/explore` | Public | Interactive read-only explorer toggling **3D Campus Model** (`CampusMap3D`) vs. **2D Campus Map** (`CampusMap2D`), category filter (`All`, `Academic`, `Admin`, `Food & Mess`, `Parking`, `Gates & Entry`, `Sports`, `Medical`, `Facilities`), search box, building floor/lift badge inspector, and **Navigate Here from Main Gate** deep link (`/visitor?from=MG&to=<id>`). |
| `VisitorDashboard.tsx` | `/visitor` | Public | Zero-login dashboard reading optional `?from=` and `?to=` query params (defaulting to `L -> AUD`), rendering navy Visitor banner + full `NavigationWorkspace`. |
| `FacilitiesPage.tsx` | `/facilities` | Public | Directory querying `GET /api/chatbot/knowledge?category=all`, excluding `"system"` category, filtering across 8 amenity chips, and linking each `node_id` directly to `/visitor?to=<node_id>`. |
| `HelpPage.tsx` | `/help` | Public | Campus address & phone (`+91 9022092222`), Medical Room emergency card (`/visitor?to=MED`), Admission Block link (`/visitor?to=ADM`), voice usage instructions across all 6 scripts, and expandable FAQ accordions loaded from `GET /api/chatbot/knowledge`. |
| `LoginPage.tsx` | `/login` | Public | 3 role tabs (`Student`, `Faculty`, `Admin`), 4 modes (`Sign In`, `Create student/faculty Account`, `Request Reset`, `Confirm Reset` supporting `?mode=confirm-reset&token=` URL cleanup), validation rules, and automatic post-login redirect to `/student`, `/faculty`, or `/admin`. Admin self-registration is disabled cleanly both in UI (`roleTab !== "admin"`) and backend, and zero demo passwords are embedded in client source. |
| `StudentDashboard.tsx` | `/student` | Protected (`student` or `admin`) | Displays profile header + inline Edit Profile form (`PUT /api/auth/me`), 4 personalized cards fetched from `GET /api/user/dashboard` (**Favourite Locations**, **Frequently Visited**, **Navigation History** with `Clear`, **Campus Announcements**), and embedded `NavigationWorkspace` synced with `onAddFavorite` (`POST`/`DELETE /api/user/favorites`) and `onRouteComputed`. |
| `FacultyDashboard.tsx` | `/faculty` | Protected (`faculty` or `admin`) | Separate modular dashboard mirroring navigation capabilities with faculty parking quick buttons (`F2W Parking -> HR`, `F4W Parking -> Auditorium`), saved locations, frequent trips, recent history, **Campus Circulars**, and embedded `NavigationWorkspace`. |
| `AdminDashboard.tsx` | `/admin` | Protected (`admin` only) | Full 7-tab Operations & DSA Console (documented field-by-field in Chapter 8). |

### 3.3 Core Shared Components (`frontend/src/components/`)

#### `NavigationWorkspace.tsx` (`1,445` lines)
Central orchestrator rendering responsive layouts:
- **Mobile-first layout (`< lg`):** Sticky compact Language & `3D` / `2D` / `360°` strip, full-viewport interactive map canvas with bottom-right floating **Voice (`Mic`)** & **Chatbot (`Bot`)** FAB buttons, expandable bottom route drawer (`Route ↑` / `Map ↓`), quick GPS / Walk Sim pills, and slide-up modal overlays for Voice/Chatbot.
- **Desktop/Tablet layout (`lg+`):** Top Quick-Go emergency bar (`Medical`, `Main Gate`, `Admissions`, `Library`, `Food`, `Parking`), Language selector, `3D Campus` / `2D Map` toggle, `360° Tour`, 12-column workspace (`7–8` cols Map + below-map utility toolbar: `Track Live GPS`, `Simulate Walk`, live status pill, `Labels`, `Path Graph`, `Guide Map Ground`; `4–5` cols Route Finder + Route Information + Voice Widget + Chatbot Panel).
- **L Block First-Floor Default Live State & Indoor-Outdoor Synchronization:**
  - Derives `liveDefaultBuilding` from `graphData.buildings.find((b) => b.id === "L")` (`x_px=127, y_px=828, w=46, h=40, floors=5`).
  - Anchors `effectiveLivePos` strictly inside L Block First Floor at `(150.0, 848.0)` (`buildingId: "L", floor: 1, indoorRoomId: "L-103", indoorNodeId: "C1_1", label: "You are here – L Block, First Floor"`). If Building `L` or `floors >= 2` is absent, shows a configuration warning instead of inventing coordinates.
  - When `fromId === "L"`, automatically invokes `POST /api/navigation/indoor` (`building_id: "L", from_id: "L-103", to_id: "ENT"`) to render **Leg 1 · Indoor (`L Block, First Floor (L-103) -> Ground Entrance`)** + **`1st Floor 3D`** button, distinct from outdoor pathways and **Leg 3** optional destination building floor/room selection (`dstRoomId` -> `POST /api/navigation/indoor`).
  - Automatically clears buffered `lastSpoken` whenever `language` changes to prevent old-language playback.

#### `CampusMap3D.tsx` (`413` lines) & `legacy3d/scene3d.js` (`2,361` lines)
- Bridges React props into `window.__LEGACY_3D__.CampusScene3D` via `syncCampusData()` and a `ResizeObserver`.
- **Top-Right Collapsible Corner Menu (`#campus-3d-map-controls-menu`):** Starts collapsed as a single compact hamburger button (`Menu` icon + `Map Controls`) positioned `absolute top-3 right-3 z-30` inside the 3D map container. Clicking opens a smooth vertical dropdown (`Aerial`, `Main Gate`, `360° Avenue`, `HR Plaza`, `Fountain`, `Top View`, `Follow Walker`), highlights active preset, closes on `✕`, click-outside, `Escape`, or selection, and triggers `sceneRef.current?.setCameraPreset(id)` directly.
- **Top-Left Clickable Live Indicator & Bottom-Left Lighting:** Displays pulsing **`You are here – L Block, First Floor`** pill (`setCameraPreset("live")`) at top-left and `Day` / `Dusk` / `Night` switcher at bottom-left (`setTimeOfDay()`).
- **Interior 1st-Floor Cutaway Beacon (`scene3d.js`):** Clones L Block's shared roof/parapet materials cleanly into dedicated cutaway materials (`opacity` `0.36` walls / `0.25` roof), renders a sky-blue First Floor interior highlight slab at `y = 1 * 0.42`, places the pulsing blue beacon at `y = 0.63`, and floats the vertical pin + label badge cleanly clear of rooftop labels.

#### `CampusMap2D.tsx` (`573` lines)
- Interactive pan/zoom SVG canvas (`viewBox="0 0 755 1065"`, zoom `0.85x–3.5x`, pointer drag pan) supporting three visual styles: **Official Guide** (`/maps/campus_guide.jpg`), **Campus Plan** (vector buildings, lawns, Football/Basketball/Volleyball courts, fountain circle, tree rows, parking pads), and **Satellite** (`/maps/campus_satellite.jpg`).
- Highlights active route (`#f97316`), alternative 1 (`#2563eb`), alternative 2 (`#7c3aed`), closed/damaged edges (`#dc2626` dashed + midpoint marker), DSA `visitedNodes` overlay (`#eab308`), and synchronized L Block First Floor interior box (`1F` badge + pulsing blue marker + clamped pill **`You are here – L Block, First Floor`**). Supports interactive `closePathMode` edge clicking in `AdminDashboard`.

#### `Indoor3DModal.tsx`, `legacy3d/indoor.js` & `indoor_data.js`
- Full-screen Three.js indoor modal (`IndoorView`) constructing floor-by-floor rooms (`Ground Floor` through upper floors, west U-shaped staircase `SW0..SWn`, east animated lift `LB/LC` for `floors >= 4`), running Dijkstra (`IndoorBuilding.route`), comparing **Stairs vs. Lift vs. Best**, highlighting destination room markers, and accepting optional `initialFromId` (e.g., `L-103 -> ENT` when exiting L Block First Floor).

#### `VoiceAssistantWidget.tsx`, `ChatbotPanel.tsx`, `speechRecognitionService.ts` & `ttsService.ts`
- **STT (`speechRecognitionService.ts`):** Locks `SpeechRecognition.lang` strictly to selected `RECOGNITION_LOCALES[lang]` (`en-IN`, `kn-IN`, `hi-IN`, `ta-IN`, `te-IN`, `ml-IN`), evaluates `maxAlternatives=3` preferring native-script candidates, applies `normalizeCampusTranscript()`, and classifies 8 error modes (`permission-denied`, `no-speech`, `no-microphone`, `language-unsupported`, `network`, `aborted`, etc.).
- **TTS (`ttsService.ts`):** Listens to `voiceschanged`, scores local voices (`Natural`/`Neural`/`Google`), defaults Indian languages to backend `/api/chatbot/tts` gTTS MP3 unless a Natural browser voice or explicit override is chosen, chunks long English/local browser speech by sentence punctuation, prevents overlapping streams via `sessionToken`, and exposes `Pause`, `Resume`, `Stop`, `Repeat`, `0.85x`/`1.0x`/`1.15x` speed, and `Voice` selection.
- **Chatbot UI (`ChatbotPanel.tsx`):** Shows 6 localized quick-question chips per language, parses route/tour/walk/indoor `action` triggers from `ChatbotResponse`, and triggers `onSpeakReply(speechText, res.language)`.

---

## Chapter 4: Complete Backend Explanation & Full API Catalog

### 4.1 Backend Module Breakdown (`backend/app/`)
- `main.py`: Initializes FastAPI app (`v2.0.0`), configures CORS (`CORS_ORIGINS`), creates DB schema & seeds baseline campus graph/accounts via `lifespan()`, warms `WalkingTimePredictor`, mounts all 6 routers, and serves compiled SPA `frontend/dist/`.
- `config.py`: `pydantic_settings.BaseSettings` reading env/`.env` (`APP_NAME`, `APP_ENV`, `DATABASE_URL`, `JWT_SECRET_KEY`, `JWT_ALGORITHM="HS256"`, `JWT_EXPIRE_MINUTES=720`, `CORS_ORIGINS`, `TRUST_PROXY_HEADERS`, `INITIAL_ADMIN_*`, `SMTP_*` email settings, `PASSWORD_RESET_*`, and optional `GEMINI_*` / `OPENAI_*`), plus `validate_production_security()` fail-fast checks.
- `database.py`: Cross-database `normalize_database_url()` (`postgres://` / `postgresql://` -> `postgresql+psycopg://`), `create_engine_for_url()` (SQLite FK enforcement / PostgreSQL connection pooling), `SessionLocal`, and `get_db()`.
- `auth.py` & `rate_limit.py`: PBKDF2-HMAC-SHA256 (`200,000` iterations, 16-byte random hex salt), JWT encode/decode (`sub`, `exp` required), `get_current_user` (enforces `is_active`), `require_roles(*allowed_roles)`, and thread-safe sliding-window `HTTP 429` rate limiters.
- `models.py` & `schemas.py`: 13 SQLAlchemy ORM tables and strict Pydantic validation schemas (`extra="forbid"` on auth/profile mutations).
- `seed_data.py`: Official Presidency University map constants (`CAMPUS_CONFIG`), 109 `RAW_NODES`, 22 `RAW_BUILDINGS`, 6 `RAW_PARKING_LOTS`, 129 `RAW_EDGES`, 14 `KNOWLEDGE_SEED` items, and environment-safe user initialization (never seeds default demo passwords when `APP_ENV=production`).
- `services/navigation_service.py`: Reconstructs live `CampusGraphEngine` from database per request, runs multi-route computation or admin step-trace capture, and invokes `IndoorBuildingEngine`.
- `services/email_service.py`: Provider-independent `smtplib` SMTP client delivering single-use time-limited password reset links without logging tokens or credentials.
- `services/multilingual_service.py`, `campus_vocabulary.py`, `translation_service.py`, `speech_service.py`, `kb_translations.py`, `chatbot_service.py`: Complete 6-language NLP, phonetic normalization, KB RAG scoring, Unicode script-isolation guard, optional Gemini/OpenAI polish, and gTTS MP3 synthesis/caching.
- `services/analytics_service.py`: Live database aggregations (`total_users`, `popular_destinations`, `closed_pathways`, `damaged_pathways`, `open_damage_reports`, `recent_chatbot_logs`, etc.).

### 4.2 Exhaustive Backend REST API Catalog (`30` Verified Endpoints)

#### Public Health & Authentication (`/api/health`, `/api/auth/*`)

| Method | URL | Auth | Purpose & DB Tables Touched | Frontend Caller |
|---|---|---|---|---|
| `GET` | `/api/health` | Public | Verifies database (`SELECT 1`) & returns `{status, database, app, environment, version}` (`503` if degraded). | Render / Health check |
| `POST` | `/api/auth/login` | Public | Rate-limited (`IP + ident`); authenticates username or email (`LoginRequest`), verifies PBKDF2 hash & `is_active`, issues JWT. Reads `users`. | `LoginPage.tsx` via `api.login()` |
| `POST` | `/api/auth/register` | Public | Rate-limited; creates `student` or `faculty` user (`RegisterRequest`), rejects `admin` self-signup (HTTP 403), returns JWT + user object. Inserts into `users`. | `LoginPage.tsx` via `api.register()` |
| `POST` | `/api/auth/request-reset` | Public | Rate-limited, non-enumerating (`503` safely if SMTP unconfigured); hashes `secrets.token_urlsafe(32)` with SHA-256 into `password_reset_tokens` and emails single-use link via SMTP. | `LoginPage.tsx` via `api.requestPasswordReset()` |
| `POST` | `/api/auth/confirm-reset` | Public | Rate-limited; validates SHA-256 token hash & UTC expiry (`PasswordResetConfirmRequest`), atomically marks `used_at` single-use, updates `users.password_hash`. | `LoginPage.tsx` via `api.confirmPasswordReset()` |
| `GET` | `/api/auth/me` | JWT Required | Validates Bearer JWT + active status (`get_current_user`) and returns `{user}`. Reads `users`. | `AuthContext.tsx` via `api.getMe()` |
| `PUT` | `/api/auth/me` | JWT Required | Updates authenticated user's `full_name`, `department`, `reg_no` (`UserProfileUpdate`, `extra="forbid"` forbids role modification). Mutates `users`. | `StudentDashboard.tsx` via `api.updateMe()` |
| `POST` | `/api/auth/logout` | Public | Stateless acknowledgment (`{message: "Logged out successfully."}`); client clears `localStorage`. *(Not called by `AuthContext.logout()`, which clears client state directly).* | Exposed in backend; unused by React UI |

**Example — `POST /api/auth/login` Request & Response:**
```json
// Request Body
{ "identifier": "student", "password": "<redacted>", "expected_role": "student" }

// Response 200 OK
{
  "access_token": "<jwt-hs256-token>",
  "token_type": "bearer",
  "user": {
    "id": 1, "username": "student", "email": "student@presidencyuniversity.in",
    "full_name": "Aarav Sharma", "role": "student",
    "department": "School of Computer Science & Engineering", "reg_no": "20241CSE0142",
    "is_active": true, "created_at": "2026-..."
  }
}
```

#### Public Campus Data & Navigation (`/api/campus/*`, `/api/navigation/*`)

| Method | URL | Auth | Purpose & DB Tables Touched | Frontend Caller |
|---|---|---|---|---|
| `GET` | `/api/campus/graph` | Optional JWT | Returns full campus snapshot: `config`, `ml_benchmark`, `nodes` (109), `edges` (129), `buildings` (22), `parking_lots` (6), and role-filtered `announcements` (top 10). | `HomePage`, `AboutPage`, `ExploreCampusPage`, `NavigationWorkspace`, `AdminDashboard` |
| `GET` | `/api/campus/locations` | Public | Queries named `CampusNode` rows (`category`, search `q`). | Direct API / external query (`api.ts` uses `/graph`) |
| `POST` | `/api/navigation/route` | Optional JWT | Computes 1–3 distinct routes (`RouteRequest`: `source_id`, `destination_id`, `algo`, `weight_mode`, `congestion`, `weather`, `time_slot`, `language`, `record_history`). Reads `campus_nodes`, `campus_edges`; inserts `navigation_history` if `record_history=True`. | `NavigationWorkspace.tsx` via `api.computeRoute()` |
| `POST` | `/api/navigation/indoor` | Public | Runs `IndoorBuildingEngine.route(from_id, to_id, mode)` (`IndoorRouteRequest`), returning building metadata, complete room list, primary `route`, and `stairs`/`lift`/`auto` comparison. Reads `buildings`. | `NavigationWorkspace.tsx` via `api.computeIndoorRoute()` |
| `POST` | `/api/navigation/dsa-trace` | Admin JWT (`require_roles("admin")`) | Runs `shortest_path(..., capture_trace=True)` and returns per-step Min-Heap queue snapshots, relaxed edges, visited/unvisited counts, and weighted adjacency list. Reads `campus_nodes`, `campus_edges`. | `AdminDashboard.tsx` (Tab 5 DSA Control Centre) via `api.getDsaTrace()` |

**Example — `POST /api/navigation/route` Request & Summarized Response:**
```json
// Request Body
{
  "source_id": "MG", "destination_id": "D", "algo": "dijkstra",
  "weight_mode": "distance", "congestion": 15, "weather": "clear",
  "time_slot": "offpeak", "language": "en", "record_history": true
}

// Response 200 OK (abbreviated)
{
  "found": true, "source_id": "MG", "source_name": "Main Gate",
  "destination_id": "D", "destination_name": "D Block",
  "routes": [
    {
      "index": 0, "route_type": "shortest_fastest", "label": "Shortest & Fastest Route",
      "algorithm": "dijkstra", "via_summary": "Optimal baseline corridor",
      "path": ["MG", "AJ", "N1", "FBj", "BB", "FRN", "FR7", "FRW", "JW", "FOOD1", "WA", "D"],
      "distance_m": 642, "time_sec": 545.9, "formatted_time": "9.0 min",
      "footsteps": 856, "turns_count": 4, "visited_count": 69, "relaxations": 79,
      "directions": [ { "road": "Main Avenue", "distance_m": 401, "turn": "start", "localized_text": "...", "speech_text": "..." } ]
    }
  ],
  "ml_benchmark": { "model": "Random Forest Regressor (90 trees)", "rf_mae_sec": 4.84, "rf_r2": 0.986, "test_samples": 480 }
}
```

#### Chatbot & Voice Synthesis (`/api/chatbot/*`)

| Method | URL | Auth | Purpose & DB Tables Touched | Frontend Caller |
|---|---|---|---|---|
| `GET` | `/api/chatbot/languages` | Public | Lists all 6 language metadata objects + localized D Block sample phrases (`SUPPORTED_LANGUAGES`). | External / API test (`translations.ts` mirrors config) |
| `POST` | `/api/chatbot/ask` | Optional JWT | Processes natural-language query (`ChatbotAskRequest`: `query`, `language`, `current_source`, navigation params), retrieves KB + runs routing/indoor lookup, applies script guard, logs `chatbot_logs` + `unanswered_queries` (if unknown). | `ChatbotPanel.tsx` via `api.askChatbot()` |
| `GET` | `/api/chatbot/tts` | Public | Query params: `text` (`1–900` chars), `lang` (`en\|kn\|hi\|ta\|te\|ml`), `slow` (`bool`). Normalizes text, checks 128-clip LRU cache, streams `audio/mpeg` via `gTTS` or HTTP `503` offline. | `ttsService.ts` (`fetch('/api/chatbot/tts?...')`) |
| `GET` | `/api/chatbot/vocabulary` | Public | Returns live DB-grounded vocabulary snapshot of all `52` named non-restricted locations localized in all 6 languages (`CampusNode`, `Building`, `ParkingLot`). | API inspection / tests |
| `GET` | `/api/chatbot/knowledge` | Public | Lists `KnowledgeEntry` rows filtered by optional `category` query parameter. | `FacilitiesPage.tsx` & `HelpPage.tsx` via `api.getKnowledge()` |

#### Authenticated Student & Faculty Dashboard (`/api/user/*`, `require_roles("student", "faculty", "admin")`)

| Method | URL | Auth | Purpose & DB Tables Touched | Frontend Caller |
|---|---|---|---|---|
| `GET` | `/api/user/dashboard` | Student/Faculty/Admin JWT | Returns user `profile`, last `20` `navigation_history` items, saved `favorite_locations`, top `6` SQL `GROUP BY` `frequently_visited` destinations, and role-filtered `announcements` (`['all', user.role]`). | `StudentDashboard.tsx`, `FacultyDashboard.tsx` |
| `POST` | `/api/user/favorites` | Student/Faculty/Admin JWT | Saves or updates custom `label` for a valid `node_id` inside `favorite_locations`. | `NavigationWorkspace.tsx` / Student & Faculty Dashboards |
| `DELETE` | `/api/user/favorites/{node_id}` | Student/Faculty/Admin JWT | Deletes `(user_id, node_id)` row from `favorite_locations`. | `StudentDashboard.tsx`, `FacultyDashboard.tsx` |
| `DELETE` | `/api/user/history` | Student/Faculty/Admin JWT | Deletes all `navigation_history` rows owned by `user.id`. | `StudentDashboard.tsx` |

#### Restricted Admin Control Centre (`/api/admin/*`, `require_roles("admin")`)

| Method | URL | Auth | Purpose & DB Tables Touched | Frontend Caller |
|---|---|---|---|---|
| `GET` | `/api/admin/monitoring` | Admin JWT | Live operational counts, `users_by_role`, `popular_destinations`, and last 10 `recent_chatbot_logs` from `analytics_service.py`. | `AdminDashboard.tsx` (`api.getMonitoring()`) |
| `POST` | `/api/admin/nodes` | Admin JWT | Creates `CampusNode` (`NodeCreate`), auto-increments `node_num`, computes `lat`/`lon` from `CAMPUS_CONFIG["gpsBounds"]`. | `AdminDashboard.tsx` Tab 2 (`api.createNode()`) |
| `PUT` | `/api/admin/nodes/{node_id}` | Admin JWT | Updates node `name`, `category`, coords, `description`, `accessibility_info`, `is_accessible`, `is_restricted`. | `AdminDashboard.tsx` Tab 2 (`api.updateNode()`) |
| `DELETE` | `/api/admin/nodes/{node_id}` | Admin JWT | Deletes `CampusNode` and cascades deletion to connected `CampusEdge`, `Building`, `ParkingLot`, `FavoriteLocation`. | `AdminDashboard.tsx` Tab 2 (`api.deleteNode()`) |
| `PUT` | `/api/admin/buildings/{building_id}` | Admin JWT | Updates `Building` `name`, `floors`, `has_lift`, `has_ramp`, `description`. | `api.updateBuilding()` exists; **no Admin UI panel wired** |
| `POST` | `/api/admin/edges` | Admin JWT | Creates `CampusEdge` (`E###` auto-code, calculates Euclidean pixel * `1.2` distance if `distance_m` omitted). | `AdminDashboard.tsx` Tab 3 (`api.createEdge()`) |
| `PUT` | `/api/admin/edges/{edge_id}` | Admin JWT | Toggles/updates edge closure, `maintenance_status`, `is_one_way`, `road_name`, `restriction_note`. | `AdminDashboard.tsx` Tab 3 (`api.updateEdge()`) |
| `DELETE` | `/api/admin/edges/{edge_id}` | Admin JWT | Deletes `CampusEdge` and cascades deletion to `RoadDamageReport`. | `AdminDashboard.tsx` Tab 3 (`api.deleteEdge()`) |
| `GET` | `/api/admin/damage-reports` | Admin JWT | Lists `RoadDamageReport` rows joined with `CampusEdge` `edge_code`, `road_name`, and endpoint labels. | `AdminDashboard.tsx` Tab 4 (`api.getDamageReports()`) |
| `POST` | `/api/admin/damage-reports` | Admin JWT | Files `RoadDamageReport`; if `restrict_access=True` and `status != "repaired"`, sets `edge.is_closed=True`, updates `maintenance_status`, copies description to `restriction_note`. | `AdminDashboard.tsx` Tab 4 (`api.createDamageReport()`) |
| `PUT` | `/api/admin/damage-reports/{report_id}` | Admin JWT | Updates severity/status/description/`expected_reopen_date`; when `"repaired"` or `reopen_pathway=True`, sets `edge.is_closed=False`, `"open"`, clears `restriction_note`. | `AdminDashboard.tsx` Tab 4 (`api.updateDamageReport()`) |
| `GET` | `/api/admin/users` | Admin JWT | Lists all `User` accounts (omits `password_hash`). | `AdminDashboard.tsx` Tab 6 (`api.getAdminUsers()`) |
| `POST` | `/api/admin/users` | Admin JWT | Creates `student`, `faculty`, or `admin` user (`AdminUserCreate`) with PBKDF2-SHA256 hash. | `AdminDashboard.tsx` Tab 6 (`api.createAdminUser()`) |
| `PUT` | `/api/admin/users/{user_id}` | Admin JWT | Updates user `full_name`, `email`, `role`, `department`, `reg_no`, `is_active`. | `AdminDashboard.tsx` Tab 6 (`api.updateAdminUser()`) |
| `GET` | `/api/admin/knowledge` | Admin JWT | Lists all `KnowledgeEntry` items with parsed `translations` dictionary. | `AdminDashboard.tsx` Tab 7 (`api.getAdminKnowledge()`) |
| `POST` | `/api/admin/knowledge` | Admin JWT | Creates `KnowledgeEntry` (`topic_key` uppercased unique). | `AdminDashboard.tsx` Tab 7 (`api.createKnowledge()`) |
| `PUT` | `/api/admin/knowledge/{entry_id}` | Admin JWT | Updates KB fields & `translations_json`. | `api.updateKnowledge()` exists; **no Edit button in Admin UI** |
| `DELETE` | `/api/admin/knowledge/{entry_id}` | Admin JWT | Deletes `KnowledgeEntry` row. | `AdminDashboard.tsx` Tab 7 (`api.deleteKnowledge()`) |
| `GET` | `/api/admin/unanswered` | Admin JWT | Lists all `UnansweredQuery` rows ordered newest first. | `AdminDashboard.tsx` Tab 7 (`api.getUnanswered()`) |
| `PUT` | `/api/admin/unanswered/{query_id}` | Admin JWT | Marks `resolved` (`bool`) and stores `admin_notes`. | `AdminDashboard.tsx` Tab 7 (`api.resolveUnanswered()`) |
| `POST` | `/api/admin/announcements` | Admin JWT | Publishes `Announcement` with `target_role` & `priority`. | `AdminDashboard.tsx` Tab 1 (`api.createAnnouncement()`) |
| `DELETE` | `/api/admin/announcements/{ann_id}` | Admin JWT | Deletes an `Announcement` row by ID. | **Unexposed in `api.ts` & `AdminDashboard.tsx`** |

---

## Chapter 5: Database Structure and Relationships

<!-- DIAGRAM:04_database_erd.png -->

### 5.1 Engine & Schema Portability
The local development database is **SQLite** (`backend/campus_connect.db`), while production supports **PostgreSQL** via `DATABASE_URL` normalization (`postgres://` / `postgresql://` -> `postgresql+psycopg://`) in `database.py` and versioned **Alembic** migrations (`backend/alembic/versions/20261220_0001_initial_schema.py`). Note: PostGIS extensions are not used in SQLAlchemy queries; geographic approximations use bounded linear interpolation from pixel coordinates in `seed_data.py` & `admin_router.py`. All foreign keys enforce explicit referential actions (`CASCADE` or `SET NULL`).

### 5.2 Complete Database Dictionary (`13` Tables in `backend/app/models.py`)

1. **`users`** (`3` local dev seeded records; production uses `INITIAL_ADMIN_*` env bootstrap or migration)
   - Columns: `id` (`Integer`, PK, Index), `username` (`String(64)`, UNIQUE, NOT NULL, Index), `email` (`String(160)`, UNIQUE, NOT NULL, Index), `full_name` (`String(120)`, NOT NULL), `role` (`String(24)`, NOT NULL, Index — `'student' | 'faculty' | 'admin'`), `password_hash` (`String(255)`, NOT NULL), `department` (`String(120)`, default `""`), `reg_no` (`String(64)`, default `""`), `is_active` (`Boolean`, NOT NULL, default `True`), `created_at` (`DateTime(timezone=True)`, default `utcnow`).
   - Lifecycle: Created by `seed_database()`, `POST /api/auth/register`, or `POST /api/admin/users`; updated via `PUT /api/auth/me`, verified two-step reset (`POST /api/auth/request-reset` -> `POST /api/auth/confirm-reset`), or `PUT /api/admin/users/{id}`; **no delete endpoint implemented**. Used by Auth, Student/Faculty Dashboards, and Admin User Management.

2. **`password_reset_tokens`** (Single-use reset verification records)
   - Columns: `id` (`Integer`, PK, Autoincrement), `user_id` (`Integer`, FK -> `users.id` `ON DELETE CASCADE`, Index), `token_hash` (`String(64)`, UNIQUE, NOT NULL, Index — SHA-256 hex digest only), `expires_at` (`DateTime(timezone=True)`, NOT NULL), `used_at` (`DateTime(timezone=True)`, NULLABLE), `created_at` (`DateTime(timezone=True)`, default `utcnow`).
   - Lifecycle: Created on `POST /api/auth/request-reset` when SMTP is configured; atomically stamped `used_at` on `POST /api/auth/confirm-reset` (or invalidated when newer tokens are requested) so tokens cannot be replayed.

3. **`campus_nodes`** (`109` seeded records: `52` named + `57` unnamed junctions)
   - Columns: `id` (`String(32)`, PK, Index), `node_num` (`Integer`, UNIQUE, NOT NULL), `name` (`String(140)`, NULLABLE), `category` (`String(48)`, NOT NULL, default `'junction'`), `x_px` (`Float`, NOT NULL), `y_px` (`Float`, NOT NULL), `lat` (`Float`, NULL), `lon` (`Float`, NULL), `description` (`Text`, NOT NULL, default `""`), `accessibility_info` (`Text`, NOT NULL, default `'Step-free paved walkway'`), `is_accessible` (`Boolean`, default `True`), `is_restricted` (`Boolean`, default `False`), `created_at`, `updated_at`.
   - Lifecycle: Seeded on empty DB; Admin CRUD via `POST/PUT/DELETE /api/admin/nodes`. Used by Navigation Graph, 2D/3D Maps, Chatbot Vocabulary, Favorites, and History.

4. **`buildings`** (`22` seeded 3D academic/facility structures)
   - Columns: `id` (`String(32)`, PK & FK -> `campus_nodes.id` `ON DELETE CASCADE`), `name` (`String(140)`, NOT NULL), `x_px`, `y_px`, `width_px`, `height_px` (`Float`, NOT NULL), `floors` (`Integer`, default `3`), `has_lift` (`Boolean`, default `False` — `True` when `floors >= 4`), `has_ramp` (`Boolean`, default `True`), `description` (`Text`).
   - Lifecycle: 1:1 extension of `campus_nodes`. Seeded in `seed_data.py`; updatable via `PUT /api/admin/buildings/{id}` (backend only). Consumed by `CampusMap3D`, `CampusMap2D`, `NavigationWorkspace` (`L` Block First Floor centroid calculation), and `IndoorBuildingEngine`.

5. **`parking_lots`** (`6` seeded records: `MSP`, `VP`, `S2W`, `P4W`, `F2W`, `F4W`)
   - Columns: `id` (`String(32)`, PK & FK -> `campus_nodes.id` `ON DELETE CASCADE`), `x_px`, `y_px`, `width_px`, `height_px` (`Float`, NOT NULL), `vehicle_kind` (`String(16)`, `'bike' | 'car'`), `fill_ratio` (`Float`, default `0.55`), `capacity_label` (`String(80)`).
   - Lifecycle: 1:1 extension of `campus_nodes`; read-only after seed (no dedicated Admin parking CRUD endpoint).

6. **`campus_edges`** (`129` seeded pathway segments)
   - Columns: `id` (`Integer`, PK, Autoincrement), `edge_code` (`String(16)`, UNIQUE, Index — e.g., `E001`), `source_id` (`String(32)`, FK -> `campus_nodes.id` `CASCADE`), `target_id` (`String(32)`, FK -> `campus_nodes.id` `CASCADE`), `distance_m` (`Integer`, NOT NULL), `pathway_type` (`String(8)` `'ave' | 'r' | 'f'`), `road_name` (`String(120)`), `is_one_way` (`Boolean`, default `False`), `is_accessible` (`Boolean`, default `True`), `is_closed` (`Boolean`, default `False`), `maintenance_status` (`String(24)`, `'open' | 'damaged' | 'maintenance' | 'restricted'`), `restriction_note` (`Text`).
   - Lifecycle: Seeded on init; mutated by Admin Roads CRUD (`/api/admin/edges`) and automatically updated when filing/resolving `RoadDamageReport`.

7. **`road_damage_reports`** (`0` seeded initially)
   - Columns: `id` (`Integer`, PK, Autoincrement), `edge_id` (`Integer`, FK -> `campus_edges.id` `CASCADE`), `severity` (`'minor' | 'moderate' | 'severe'`), `status` (`'reported' | 'under_repair' | 'restricted' | 'repaired'`), `description` (`Text`, NOT NULL), `expected_reopen_date` (`String(32)`, NULL), `reported_by` (`Integer`, FK -> `users.id` `SET NULL`), `created_at`, `updated_at`.
   - Lifecycle: Created/updated strictly via `POST/PUT /api/admin/damage-reports`.

8. **`knowledge_entries`** (`14` seeded campus knowledge & FAQ entries)
   - Columns: `id` (`Integer`, PK, Autoincrement), `topic_key` (`String(64)`, UNIQUE, Index), `node_id` (`String(32)`, FK -> `campus_nodes.id` `SET NULL`), `category` (`String(48)`), `title` (`String(180)`), `content_en` (`Text`), `translations_json` (`Text` storing 6-language JSON map), `keywords` (`Text` comma-separated), `is_faq` (`Boolean`, default `True`), `updated_at`.
   - Lifecycle: Synced on startup via `seed_data.seed_database()` + `KB_TRANSLATIONS`; Admin create/update/delete via `/api/admin/knowledge`. Powers Chatbot RAG, `/facilities`, and `/help`.

9. **`navigation_history`** (`4` seeded initially; `59` recorded in current DB)
   - Columns: `id` (`Integer`, PK), `user_id` (`Integer`, FK -> `users.id` `SET NULL`, nullable for visitors), `role` (`String(24)`), `source_id`, `destination_id` (`String(32)`), `algorithm`, `weight_mode`, `distance_m` (`Integer`), `duration_sec` (`Float`), `created_at`.
   - Lifecycle: Appended when `calculate_routes(..., record_history=True)` executes; cleared per user via `DELETE /api/user/history`; aggregated by `analytics_service.py` for Popular Destinations.

10. **`favorite_locations`** (`6` seeded records)
   - Columns: `id` (`Integer`, PK), `user_id` (`Integer`, FK -> `users.id` `CASCADE`), `node_id` (`String(32)`, FK -> `campus_nodes.id` `CASCADE`), `label` (`String(120)`), `created_at`, with `UniqueConstraint("user_id", "node_id")`.
   - Lifecycle: Managed per user via `POST /api/user/favorites` and `DELETE /api/user/favorites/{node_id}`.

11. **`announcements`** (`3` seeded records)
    - Columns: `id` (`Integer`, PK), `title` (`String(180)`), `body` (`Text`), `target_role` (`String(24)` — `'all' | 'student' | 'faculty'`), `priority` (`String(24)` — `'normal' | 'important'`), `created_by` (`Integer`, FK -> `users.id` `SET NULL`), `created_at`.
    - Lifecycle: Created by Admin `POST /api/admin/announcements`; deleted via `DELETE /api/admin/announcements/{id}` (backend only). Delivered filtered by role in `/api/campus/graph` and `/api/user/dashboard`.

12. **`chatbot_logs`** (`58` records in current DB)
    - Columns: `id` (`Integer`, PK), `user_id` (`Integer`, FK -> `users.id` `SET NULL`), `role`, `language`, `query_text`, `detected_intent`, `matched_node_ids`, `was_answered` (`Boolean`), `response_preview`, `created_at`.
    - Lifecycle: Automatically written on every `POST /api/chatbot/ask` call; read by `/api/admin/monitoring`.

13. **`unanswered_queries`** (`1` record in current DB)
    - Columns: `id` (`Integer`, PK), `language`, `query_text`, `resolved` (`Boolean`, default `False`), `admin_notes` (`Text`), `created_at`.
    - Lifecycle: Inserted whenever `ask_campus_assistant` hits fallback `unknown`; resolved via Admin `PUT /api/admin/unanswered/{id}`.

---

## Chapter 6: DSA and Campus Navigation – Detailed Working

<!-- DIAGRAM:05_navigation_dsa_workflow.png -->

### 6.1 Graph Representation & Traversal Filtering
- **Weighted Adjacency List (`CampusGraphEngine` in `backend/app/dsa/campus_graph.py`):**
  Constructs `self.adj: Dict[str, List[Tuple[str, int]]]` (`O(V + E)` space) across all `109` nodes and `129` edges. Unless `edge.is_one_way` is `True`, both `(source -> target)` and `(target -> source)` references are registered.
- **Strict Real-World Safety Filter:** Before relaxing any edge `e`, `shortest_path()` verifies:
  `edge.is_traversable` (`not e.is_closed and e.is_accessible and e.maintenance_status == "open"`), node `is_restricted` rules, and optional `banned_edge_ids`. Thus, closed or damaged walkways are **automatically bypassed**.

### 6.2 Custom Binary MinHeap (`backend/app/dsa/min_heap.py`)
To eliminate linear `O(V)` minimum extraction scans, routes use `MinHeap[T]`:
- **`_heap` Storage:** Python list storing `(priority, _seq, node_id)` tuples; monotonically increasing `_seq` guarantees stable FIFO tie-breaking on equal costs.
- **`push(key, priority)` (`O(log V)`):** Appends at tail, then sifts upward comparing `self._heap[parent][0] <= self._heap[i][0]`.
- **`pop()` (`O(log V)`):** Captures root `self._heap[0]`, moves tail element to index `0`, and sifts down comparing left (`2*i + 1`) and right (`2*i + 2`) children.
- **`snapshot(limit=12)`:** Returns top priority items sorted non-destructively (`[{"node": ..., "priority": ...}]`) specifically for the Admin DSA Control Centre step-by-step visualizer.

### 6.3 Dijkstra vs. A* Algorithm Comparison

| Property | Dijkstra Algorithm (`algo="dijkstra"`) | A* Algorithm (`algo="astar"`) |
|---|---|---|
| **Priority Score** | `f(u) = g(u)` (`h(u) = 0.0`) | `f(u) = g(u) + h(u)` |
| **Heuristic Function (`_heuristic`)** | Always returns `0.0` (uniform breadth/cost wave expansion). | Straight-line pixel distance `hypot(dx, dy) * 1.2` meters (`distance` mode), or divided by `MAX_OPTIMISTIC_SPEED_MPS = 1.65` (`time` mode) — strictly admissible so A* never overestimates. |
| **Weight Function (`edge_weight`)** | Physical `distance_m` or ML-predicted `predict_edge_seconds()` when `weight_mode == "time"`. | Identical edge cost function. |
| **Measured Trace (`MG -> D Block`, Distance)** | **`642 m`** (`545.9s`), **`69` nodes visited**, **`79` edge relaxations**. | **`642 m`** (`545.9s`), **`15` nodes visited**, **`26` edge relaxations** (**`78.3%` fewer node expansions**). |

### 6.4 Step-by-Step Actual Route Execution Example (`MG` Main Gate -> `D` Block)
Executing `calculate_dsa_trace(db, "MG", "D", algo="dijkstra", weight_mode="distance")`:
1. **Step 1 (Pop `MG`, `g = 0.0`):** Relaxes `AJ` (`57.0m`), `EX` (`66.0m`), `VP` (`74.0m`), `G2` (`153.0m`). Min-Heap top becomes `[AJ: 57.0, EX: 66.0, VP: 74.0]`.
2. **Step 2 (Pop `AJ`, `g = 57.0`):** Relaxes south along Main Avenue to `N1` (`115.0m`) and `S2W` (`140.0m`).
3. **Steps 3–6 (Pop `EX`, `VP`, `TR1`, `N1`):** Expands low-cost frontier around the north gate loop and pops `N1` (`g = 115.0`), relaxing `FBj` (`201.0m`).
4. **Steps 7–69:** Continues down Main Avenue (`FBj -> BB -> FRN`) through Fountain Circle (`FR7 -> FRW`), West Plaza (`JW -> FOOD1 -> WA`), and finally pops destination **`D` Block at `g = 642.0 m`**, reconstructing the 11-edge corridor:
   `MG -> AJ -> N1 -> FBj -> BB -> FRN -> FR7 -> FRW -> JW -> FOOD1 -> WA -> D` (`E017, E018, E019, E020, E021, E054, E053, E056, E063, E074, E075`).

### 6.5 Three-Route Generation & Turn Direction Generation
- **`find_three_routes()` (`campus_graph.py:236`):** Computes both `distance`-weighted (`shortest`) and `time`-weighted (`fastest`) solutions. Then generates distinct detour candidates by temporarily banning individual edges `primary["edge_ids"]` AND banning entire contiguous multi-edge corridors (`road_name` groups). Candidates are filtered with edge-overlap thresholds (`overlap_ratio < 0.72` first, relaxing to `< 0.999` only if needed) to emit up to 3 visually and topologically distinct paths. Verified output for `MG -> D` (`congestion=15`):
  1. **Shortest & Fastest Route:** `642 m` · `9.0 min` · `4 turns` (`Optimal baseline corridor`)
  2. **Fastest Alternative:** `684 m` · `10.1 min` · `4 turns` (`via Student 2-Wheeler Parking`)
  3. **Alternative Route:** `717 m` · `10.1 min` · `4 turns` (`via Registrar's Office, Admission Block`)
- **Turn Classification (`_turn_type`):** Computes 2D vector cross & dot products (`atan2(cross, dot)`) between successive segment vectors: `< 20°` (`straight`), `< 55°` (`slightL`/`slightR`), `> 150°` (`uturn`), otherwise `left`/`right`, merging consecutive segments sharing the same `road_name` unless a sharp turn occurs.
- **Indoor Dijkstra Engine (`backend/app/dsa/indoor_graph.py`):** Per building (`22` buildings), constructs a multi-floor graph with corridor bay nodes `C{f}_{i}`, west U-shaped staircase nodes `SW{f}` (`9.5m`, `15s` up / `12s` down), east lift lobbies/cabins `LB{f}`/`LC{f}` (`3.2s/floor` + `9.0s` wait + `1.5s` exit when `floors >= 4`), and room leaves `R:{id}`. Tested `L Block` exit `L-103 -> ENT` computes via `stairs` (`39.8 m`, `35.3 s`), while `D Block` `ENT -> D-201` computes `44.9 m` (`49.9 s`, `2` floors moved).

---

## Chapter 7: AI and Machine Learning Implementation

### 7.1 ML Walking-Time Prediction Engine (`backend/app/ml/`)
Static walking calculators assume fixed speed (`distance / 1.3 m/s`), ignoring campus congestion, footpath bottlenecks, heat/rain slowdowns, and class-change rush hours. The project trains and serves a real `scikit-learn` regression pipeline (`train_walking_model.py`, `walking_predictor.py`, `walking_rf_model.joblib`, `metrics.json`):

| Aspect | Verified Implementation Detail |
|---|---|
| **Dataset (`generate_campus_walking_dataset`)** | **2,400 synthetic campus walkway scenarios** generated via a deterministic physics-informed traversal formula (`seed = 42`, Gaussian jitter `max(0.8, 0.035 * clean_sec)`). *Note: This is synthetic simulated data rather than live stopwatched student telemetry.* |
| **Input Features (5)** | `distance_m` (`12–175m`), `congestion` (`0–100%`), `pathway_type` (`ave` avenue / `r` road / `f` narrow footpath), `weather` (`clear` / `rain` / `hot`), `time_slot` (`offpeak` / `morning` / `lunch`). |
| **Output Target** | `duration_sec` (estimated segment walking duration in seconds, floored at `2.0s`). |
| **Preprocessing Pipeline** | `ColumnTransformer`: numeric passthrough on `["distance_m", "congestion"]` + `OneHotEncoder(handle_unknown="ignore")` on `["pathway_type", "weather", "time_slot"]`. |
| **Trained Models & Split** | 80/20 split (`1,920` train / `480` held-out test). **Primary Model:** `RandomForestRegressor(n_estimators=90, max_depth=14, min_samples_leaf=2, random_state=42)` stored in `walking_rf_model.joblib`. **Baseline:** `LinearRegression`. |
| **Measured Test Metrics (`metrics.json`)** | Random Forest: **MAE = `4.84s`**, **RMSE = `6.77s`**, **R² = `0.986`**. Multiple Linear Regression baseline: **MAE = `9.44s`**, **RMSE = `12.47s`**, **R² = `0.9525`**. |
| **Prediction Workflow & Runtime Cache** | Loaded cleanly in `main.py lifespan() -> get_predictor()`. During `weight_mode == "time"`, `CampusGraphEngine.edge_weight()` calls `predict_edge_seconds()`, caching `(round(dist), pathway_type, congestion, weather, time_slot)` in `self._cache`. Rendered on `NavigationWorkspace` route cards and inside `AboutPage`. |

### 7.2 Multilingual RAG Chatbot & Voice Assistant Pipeline

<!-- DIAGRAM:06_chatbot_voice_workflow.png -->

#### End-to-End Trace: `"How can I reach D Block from the Main Gate?"`
1. **Frontend Input (`ChatbotPanel.tsx` / `VoiceAssistantWidget.tsx`):** User types the question or speaks into `SpeechRecognition` (`speechRecognitionService.ts`) locked to `en-IN` (or `kn-IN` / `hi-IN` / `ta-IN` / `te-IN` / `ml-IN`). `ChatbotPanel` sends `POST /api/chatbot/ask` with `{ query, language, current_source, algo, weight_mode, congestion, weather, time_slot }`.
2. **Phonetic Normalization (`normalize_spoken_query` in `campus_vocabulary.py`):** Fixes frequent ASR errors (`deblock` -> `D Block`, `hell block` -> `L Block`, `hr plaza` -> `HR Block`, `central librari` -> `Library`).
3. **Indoor Check (`chatbot_service.py:294`):** Checks regex `\b([a-z]{1,3})[-\s](\d{3})\b` (e.g., `D-305 by lift`). Not triggered for `"D Block"`.
4. **Intent Detection (`detect_intent` in `multilingual_service.py`):** Matches `"how can i reach"` in `NAV_VERBS` -> `intent = "navigation"`. (Supports `virtual_tour`, `simulate_walk`, `dsa_ai_info`, `navigation`, `location_lookup`, `facility_or_location`, `greeting`, `thanks`, `general`).
5. **Entity Extraction (`extract_from_to` + `find_place_ids`):** Matches inverted English pattern `(.+) from (.+)` (`left = D Block` -> `"D"`, `right = Main Gate` -> `"MG"`), resolving `src_id = "MG"`, `dst_id = "D"`. (Uses `current_source` default `"L"` only if source is omitted).
6. **Shared Navigation Engine Execution:** Invokes `navigation_service.calculate_routes(db, "MG", "D", ...)` (the **exact same DSA routing engine** used by the map panels), returning `642 m`, `~8.8–9.0 min`, `4 turns`, and 11 localized route steps (`localized_text` + phonetic `speech_text`).
7. **KB Retrieval (for non-navigation or informational queries):** `_retrieve_kb_entries(db, query, matched_ids)` scores each of `14` `KnowledgeEntry` rows (`+10` on matching `node_id`, `+5` per keyword match, `+3` per title token match, minimum threshold `score >= 5`), returning top 3 verified facts localized via `kb_translations.py` or `localize_node_summary()`.
8. **Optional Backend LLM Polish (`_try_llm_polish`):**
   - If `GEMINI_API_KEY` env var is configured, posts grounded route/KB facts to `generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent`.
   - Else if `OPENAI_API_KEY` is configured, posts to `api.openai.com/v1/chat/completions`.
   - **If neither key is configured (current default `.env` state):** bypasses external LLMs cleanly and returns the deterministic grounded localized response.
9. **Strict Script-Isolation Validation (`validate_language_output` in `translation_service.py`):** Checks `INDIC_SCRIPT_RANGES` to ensure zero foreign Indic characters or >4 non-whitelisted English words leaked into Indic responses; reverts safely to grounded fallback if validation fails, returning `translation_validation: { valid, fallback_used, issues }`.
10. **Audio Preparation & Speech Playback (`prepare_speech_text` + `/api/chatbot/tts` + `ttsService.ts`):** Strips markdown/emojis/parenthetical node IDs, maps units & acronyms phonetically, logs `ChatbotLog`, returns `{ reply, speech_text, navigation, action: { type: "navigate", source_id: "MG", destination_id: "D" } }`, draws the route immediately on 2D/3D maps, and speaks cleanly via Cloud gTTS MP3 (`200 OK`) or local `SpeechSynthesis`. If unrecognized, logs `UnansweredQuery` and replies honestly that verified campus information is unavailable rather than fabricating locations.

---

## Chapter 8: Admin Dashboard – Complete Field-by-Field Specification

<!-- DIAGRAM:07_admin_panel_workflow.png -->

**Access & File Mapping:** Implemented in `frontend/src/pages/AdminDashboard.tsx` (`1,126` lines) inside `<ProtectedRoute allowedRoles={["admin"]}>` (`App.tsx:121`). Every backend call targets `/api/admin/*` (`admin_router.py`) or `/api/navigation/dsa-trace` (`navigation_router.py`), all strictly guarded by `Depends(require_roles("admin"))`.

**Implemented Admin Tabs (`AdminTab` type, `AdminDashboard.tsx:26`):**
1. **`System Monitoring`** (`monitoring`)
2. **`Campus Locations`** (`locations`)
3. **`Roads & Pathways`** (`roads`)
4. **`Damaged Roads`** (`damage`)
5. **`DSA Control Centre`** (`dsa`)
6. **`User Management`** (`users`)
7. **`Chatbot KB`** (`chatbot`)

> **Important Backend-vs-UI Audit Note:** Inspecting both `admin_router.py` and `AdminDashboard.tsx` revealed three backend Admin features (`PUT /api/admin/buildings/{id}`, `PUT /api/admin/knowledge/{id}`, `DELETE /api/admin/announcements/{id}`) and two monitoring fields (`users_by_role`, `recent_chatbot_logs`) that exist in the FastAPI backend but do not yet have UI panels/buttons in `AdminDashboard.tsx`. These are explicitly detailed below.

---

### 8.1 Admin Dashboard Overview (`monitoring` Tab)

**Header Status Indicators (Visible on All Tabs, `AdminDashboard.tsx:222`):**
- **`● Status: OPERATIONAL`**, **`{total_nodes} Nodes · {total_edges} Pathways`**, **`{closed_pathways} Closed · {damaged_pathways} Damaged`**, Toast notifications (`bottom-5 right-5`, 3.5s auto-dismiss), and 7 horizontal tab switcher buttons.

**Summary Metric Cards (`AdminDashboard.tsx:278`, populated from `GET /api/admin/monitoring` -> `analytics_service.get_system_monitoring(db)`):**
1. **Registered Users:** SQL `User.count()` (current DB: `3`).
2. **Navigation Requests:** SQL `NavigationHistory.count()` (current DB: `59`).
3. **Named Locations:** SQL `CampusNode.filter(name.isnot(None)).count()` (current DB: `52`).
4. **Closed Pathways:** SQL `CampusEdge.filter(is_closed=True).count()` (`0`; card highlights red when `> 0`).
5. **Open Damage Reports:** SQL `RoadDamageReport.filter(status != "repaired").count()` (`0`; card highlights amber when `> 0`).
6. **Chatbot Queries:** SQL `ChatbotLog.count()` (current DB: `58`).

**Popular Destinations Chart (`AdminDashboard.tsx:295`):** Executes `SELECT destination_id, COUNT(*) GROUP BY destination_id ORDER BY COUNT(*) DESC LIMIT 8` over `navigation_history`, mapping `node_id` to readable names and rendering relative percentage progress bars (`trips`).

---

### 8.2 Campus Nodes & Locations Management (`locations` Tab)

#### 8.2.1 "Add Campus Location" Form (`AdminDashboard.tsx:378`)

| Field Name | Purpose & Meaning | Input Type & Accepted Values | Req / Default | Working, Backend & DB Impact | Output & Practical Example |
|---|---|---|---|---|---|
| **`ID`** | Unique short uppercase graph node identifier (`campus_nodes.id`). | Text input (`required`, `min=1, max=32`, uppercased server-side). | **Required** / `""` | Bound to `newNode.id`. Sent to `POST /api/admin/nodes` (`admin_router.create_node`). Inserts row into `campus_nodes` with auto-incremented `node_num = max + 1` and computed `lat`/`lon`. HTTP 409 if ID exists. | Returns `{ node: { id, node_num, name } }`; node appears in dropdowns & maps. Example: `LAB1`. |
| **Category dropdown** *(beside ID)* | Classifies facility icon and route-finder `<optgroup>` grouping (`campus_nodes.category`). | `<select>`: `academic`, `admin`, `facility`, `food`, `parking`, `gate_entry`, `sports`, `medical`. | **Required** / `"facility"` | Bound to `newNode.category`. Stored in `campus_nodes.category`. Controls grouping inside `NavigationWorkspace` and `ExploreCampusPage` filters. | Selecting `academic` puts the location under **Academic Blocks**. Example: `academic`. |
| **`Display Name`** | Human-readable campus landmark name (`campus_nodes.name`). | Text input (`required`, `max=140`). | **Required** / `""` | Bound to `newNode.name`. Saved to `campus_nodes.name`; used in search, labels, chatbot matching, and dropdowns. | Appears on 2D/3D map labels and route selectors. Example: `Robotics Innovation Lab`. |
| **`X px (0-755)`** | Horizontal map pixel coordinate (`campus_nodes.x_px`). | Number input (`float`). | **Required** / `380` | Bound to `newNode.x_px`. Stored in `campus_nodes.x_px`; used directly to compute `lon` (`lonW + (x_px/755)*(lonE-lonW)`), SVG X, and Three.js `to3D()` X/Z. | Positions marker horizontally on 2D & 3D maps. Example: `310`. |
| **`Y px (0-1065)`** | Vertical map pixel coordinate (`campus_nodes.y_px`). | Number input (`float`). | **Required** / `520` | Bound to `newNode.y_px`. Stored in `campus_nodes.y_px`; converts to `lat` (`latN - (y_px/1065)*(latN-latS)`). | Positions marker vertically on 2D & 3D maps. Example: `480`. |
| **`Description & accessibility info`** | Factual landmark description shown to users & chatbot (`campus_nodes.description`). | `<textarea>` (`2` rows). | Optional / `""` | Bound to `newNode.description`. Stored in `campus_nodes.description` (`accessibility_info` defaults to `"Step-free paved walkway"` on server). | Shown in Explore detail card & Chatbot location summaries. Example: `Ground floor Robotics Lab beside Fountain Circle.` |
| **`Restricted / Inaccessible zone`** | Marks node closed/off-limits to pathfinding (`campus_nodes.is_restricted`). | Checkbox (`boolean`). | Optional / `false` | Bound to `newNode.is_restricted`. When `true`, `CampusGraphEngine.shortest_path()` blocks traversal through or to this node, and route dropdowns hide it. | Node badge displays `Restricted` (red) and is excluded from Visitor/Student routes. Example: checked during construction. |
| **`Create Location`** | Submits Add Location form. | Submit button. | Action | Calls `api.createNode(newNode)` -> `POST /api/admin/nodes`, resets form, shows toast `"Campus location added"`, refreshes admin state. | New landmark persists in `campus_nodes` across refreshes. |

#### 8.2.2 Campus Landmarks Table & Row Controls (`AdminDashboard.tsx:417`)

| Control / Column | Purpose & Meaning | Input / Trigger | Working, Backend & DB Connection | Output & Practical Example |
|---|---|---|---|---|
| **`Edit` / Inline Name Input / `Save`** | Modifies a landmark's `name` in place (`campus_nodes.name`). | Button (`Edit`) -> Text `<input>` -> Button (`Save`). | Clicking `Edit` sets `editingNodeId = n.id` and seeds `{ name, is_restricted }`. Clicking `Save` invokes `api.updateNode(n.id, editNodeForm)` -> `PUT /api/admin/nodes/{id}` updating `campus_nodes.name`. *(Note: UI only edits `name` inline; backend API also accepts `category`, `x_px`, `y_px`, `description`, `accessibility_info`, `is_accessible`, `is_restricted`.)* | Toast `"Saved {id}"`; updated name immediately reflected in routing & map pins. Example: rename `"Food Point"` -> `"Food Point Café"`. |
| **`Restrict` / `Unrestrict`** | One-click access toggle for an existing location (`campus_nodes.is_restricted`). | Button toggle. | Calls `api.updateNode(n.id, { is_restricted: !n.is_restricted })` -> `PUT /api/admin/nodes/{id}`. Updates `campus_nodes.is_restricted`. | Status badge switches between green `Open` and red `Restricted`; Dijkstra/A* immediately block traversal. Example: click `Restrict` on `OAT` during repair. |
| **Trash Icon (`Delete`)** | Permanently removes a location and all connected edges (`campus_nodes`). | Icon button (`Trash2`). | Calls `api.deleteNode(n.id)` -> `DELETE /api/admin/nodes/{id}`. SQLAlchemy `CASCADE` automatically deletes connected `campus_edges`, `buildings`, `parking_lots`, and `favorite_locations`. | Toast `"Deleted {id}"`; node and its edges disappear cleanly. Example: delete test node `LAB1`. |

---

### 8.3 Buildings Management (Backend API vs. UI Audit)

**Inspection Result:** The database defines the full `buildings` table (`id`, `name`, `x_px`, `y_px`, `width_px`, `height_px`, `floors`, `has_lift`, `has_ramp`, `description`), `backend/app/routers/admin_router.py:102` exposes `PUT /api/admin/buildings/{building_id}` accepting `BuildingUpdate` (`name`, `floors` `1..12`, `has_lift`, `has_ramp`, `description`), and `frontend/src/services/api.ts:168` defines `api.updateBuilding(id, payload)`. **However, `AdminDashboard.tsx` does NOT render a Buildings Management tab or edit form in the current UI** (`AdminTab` only includes `monitoring | locations | roads | damage | dsa | users | chatbot`). Building metadata displayed on 3D/Indoor views is currently edited via Location Name/Status in Tab 2 (`campus_nodes`) or direct `PUT /api/admin/buildings/{id}` API calls.

---

### 8.4 Pathways & Campus Edges Management (`roads` Tab)

#### 8.4.1 Left Panel: Interactive Close-Path 2D Map (`AdminDashboard.tsx:516`)

| Control | Purpose & Meaning | Input Type & Default | Working, Backend & DB Impact | Output & Practical Example |
|---|---|---|---|---|
| **`Interactive Close-Path Mode`** | Enables/disables one-click pathway closure directly on the SVG campus map. | Checkbox / Default `true`. | Passes `closePathMode={closeMode}` to `CampusMap2D`. When checked, clicking any edge line invokes `handleToggleEdgeMap(e)` -> `PUT /api/admin/edges/{id}` setting `is_closed = !e.is_closed` and `maintenance_status = "restricted" \| "open"`. | Map line immediately turns bold red dashed (`#dc2626`) with midpoint alert dot; toast `"Pathway E### CLOSED"`. Example: click the Avenue edge near Fountain Circle to close it visually. |

#### 8.4.2 Top-Right Form: Add Edge (`AdminDashboard.tsx:542`)

| Field Name | Purpose & Meaning | Input Type & Accepted Values | Req / Default | Working, Backend & DB Impact | Output & Practical Example |
|---|---|---|---|---|---|
| **`From Node`** | Edge start node ID (`campus_edges.source_id`). | `<select>` listing all `109` nodes (`name \|\| id`). | **Required** / `"MG"` | Bound to `newEdge.source_id`. Validated non-identical & existing in `POST /api/admin/edges`. | Connects starting vertex of new edge. Example: `MG`. |
| **`To Node`** | Edge end node ID (`campus_edges.target_id`). | `<select>` listing all `109` nodes (`name \|\| id`). | **Required** / `"VP"` | Bound to `newEdge.target_id`. Backend auto-computes Euclidean `distance_m = round(hypot(dx, dy) * 1.2)` since UI does not show a distance field. | Connects ending vertex. Example: `VP`. |
| **`Type`** | Pathway classification affecting ML walking speed & color (`campus_edges.pathway_type`). | `<select>`: `r` (`Road`), `f` (`Footpath`), `ave` (`Main Avenue`). | **Required** / `"f"` | Stored in `campus_edges.pathway_type`. Footpaths (`f`) receive higher congestion sensitivity in `WalkingTimePredictor`. | Renders edge in teal (`ave`), light blue (`r`/`f`). Example: `f` (Footpath). |
| **`Road Name`** | Corridor display label used in turn-by-turn steps & grouping (`campus_edges.road_name`). | Text input (`max=120`). | **Required** / `"Campus Footpath"` | Stored in `campus_edges.road_name`; `get_directions()` merges consecutive steps sharing the same `road_name`. | Shown in Edge Table & spoken turn directions. Example: `Library Side Walkway`. |
| **`+ Add Edge`** | Submits Add Pathway form. | Submit button. | Action | Calls `api.createEdge(newEdge)` -> `POST /api/admin/edges` assigning `edge_code = "E{max_id+1:03d}"`, `is_one_way=False`, `is_closed=False`, `maintenance_status="open"`. | New edge appears immediately in Edge Table, 2D/3D Graph Overlays, and `Dijkstra`/`A*` routing. *(Note: UI form hardcodes `is_one_way: false` on create; toggled afterward in table.)* |

#### 8.4.3 Edge Table & Filter (`AdminDashboard.tsx:580`)

| Control / Column | Purpose & Meaning | Input Type | Working, Backend & DB Connection | Output & Practical Example |
|---|---|---|---|---|
| **`Filter by road or node…`** | Real-time client filter across `edge_code`, `road_name`, `source_id` name, and `target_id` name. | Text input (`edgeFilter`). | Filters `graph.edges` array in memory without API call. | Quickly narrows 129 rows to e.g. `"Main Avenue"` edges (`E017..E022`). |
| **`Close` / `Reopen`** | Toggles closure of individual pathway row (`is_closed`, `maintenance_status`). | Action button. | Calls `handleToggleEdgeMap(e)` -> `PUT /api/admin/edges/{id}` (`is_closed`, `maintenance_status: "restricted" \| "open"`). | Row background shifts to/from `bg-red-50`, status badge changes `OPEN` <-> `RESTRICTED`, routes avoid edge instantly. |
| **`1-Way` / `2-Way`** | Toggles directional traversal (`campus_edges.is_one_way`). | Action button. | Calls `api.updateEdge(e.id, { is_one_way: !e.is_one_way })` -> `PUT /api/admin/edges/{id}`. In `CampusGraphEngine.__init__`, reverse edge `(target -> source)` is added only when `not is_one_way`. | Button label flips `1-Way` <-> `2-Way`; reverse pedestrian traffic is restricted immediately. |
| **`Delete`** | Permanently deletes pathway edge (`campus_edges` row + cascaded reports). | Action button. | Calls `api.deleteEdge(e.id)` -> `DELETE /api/admin/edges/{id}`. | Removes row from `campus_edges` & map graph cleanly. |

---

### 8.5 Damaged Road Reports (`damage` Tab)

#### 8.5.1 "Report Damaged Road / Maintenance" Form (`AdminDashboard.tsx:666`)

| Field Name | Purpose & Meaning | Input Type & Accepted Values | Req / Default | Working, Backend & DB Connection | Output & Practical Example |
|---|---|---|---|---|---|
| **`Affected Pathway`** | Selects the campus pathway segment experiencing damage (`road_damage_reports.edge_id`). | `<select>` listing every edge (`edge_code: src <-> dst (road_name)`). | **Required** / First edge ID (`1`) | Bound to `dmgForm.edge_id`. Sent in `POST /api/admin/damage-reports`. Validated against `campus_edges`. | Links report FK to target edge. Example: `E054: BB <-> FRN (Main Avenue)`. |
| **`Severity`** | Indicates damage urgency (`road_damage_reports.severity`). | `<select>`: `minor`, `moderate`, `severe`. | **Required** / `"moderate"` | Stored in `road_damage_reports.severity`; highlighted in log card (`UPPERCASE`). | Displays severity tag on report log. Example: `severe`. |
| **`Expected Reopen`** | Target completion date for maintenance (`road_damage_reports.expected_reopen_date`). | HTML `<input type="date">` (`YYYY-MM-DD`). | Optional / `"2026-12-20"` | Stored as string in `road_damage_reports.expected_reopen_date`. Rendered on log card (`TBD` if cleared). | Communicates maintenance timeline to operators. Example: `2026-12-28`. |
| **Repair description textarea** | Operational notes explaining damage/excavation (`road_damage_reports.description`). | `<textarea>` (`required`, `min=3`, `3` rows). | **Required** / `""` | Stored in `road_damage_reports.description` AND copied into `campus_edges.restriction_note` if `restrict_access` is checked. | Appears in maintenance log. Example: `Stormwater trench repair near Fountain entrance`. |
| **`Immediately block & reroute navigation around this path`** | Controls automatic graph blocking (`restrict_access`). | Checkbox (`boolean`). | Optional / `true` | Bound to `dmgForm.restrict_access`. Note `dmgForm.status` defaults silently to `"under_repair"` in React state (no UI dropdown to change initial `status`). When `restrict_access` is `true`, backend `create_damage_report` automatically sets `edge.is_closed = True`, `edge.maintenance_status = "maintenance"` (or `"damaged"`/`"restricted"`), `edge.restriction_note = description`. | **All active Visitor/Student/Faculty/Chatbot route calculations immediately avoid the damaged edge.** |
| **`Report Damaged Pathway`** | Submits report & triggers closure. | Red Submit button. | Action | Calls `api.createDamageReport(dmgForm)` -> `POST /api/admin/damage-reports`, resets `description`, shows toast `"Damage report filed & navigation rerouting updated"`. | Inserts `RoadDamageReport`, updates `CampusEdge`, increments `Open Damage Reports` KPI. |

> **Audit Notes on Damaged Road Reports (`AdminDashboard.tsx` & `models.py`):**
> - **Image Upload:** **Not implemented** in UI, schema, or DB model.
> - **Separate Administrator Remarks / Approve-Reject Workflow:** **Not implemented**; admin submits directly with `"under_repair"` status, and the only UI workflow transition is **`Mark Repaired & Reopen`**, which calls `PUT /api/admin/damage-reports/{id}` (`status: "repaired", reopen_pathway: true`), setting `report.status = "repaired"`, `edge.is_closed = False`, `edge.maintenance_status = "open"`, and clearing `edge.restriction_note = ""`.

---

### 8.6 User Management (`users` Tab)

#### 8.6.1 "Create Account" Form (`AdminDashboard.tsx:941`)

| Field Name | Purpose & Meaning | Input Type & Accepted Values | Req / Default | Working, Backend & DB Connection | Output & Practical Example |
|---|---|---|---|---|---|
| **`Full Name`** | User's display name (`users.full_name`). | Text input (`required`, `min=2, max=120`). | **Required** / `""` | Bound to `newUser.full_name`. Saved in `users.full_name`. | Shown in user table & dashboard header. Example: `Prof. Karthik Rao`. |
| **`Username`** | Unique login handle (`users.username`). | Text input (`required`, `min=3, max=64`, lowercased server-side). | **Required** / `""` | Checked unique against `users.username` / `users.email` (HTTP 409 if conflict). | Used for `@username` display & login. Example: `karthik.fac`. |
| **Role selector** *(beside Username)* | Assigns RBAC permission level (`users.role`). | `<select>`: `student`, `faculty`, `admin`. | **Required** / `"student"` | Unlike public registration (which rejects `"admin"`), Admin creation allows minting `"admin"` accounts as well. | Grants `/student`, `/faculty`, or `/admin` privileges. Example: `faculty`. |
| **`Email`** | University email address (`users.email`). | Email input (`required`, `min=5, max=160`). | **Required** / `""` | Normalized lowercase, uniqueness enforced in `users.email`. | Enables email login & directory display. Example: `karthik@presidencyuniversity.in`. |
| **`Department`** | Academic school or administrative division (`users.department`). | Text input. | Optional / `""` | Saved in `users.department`. Displayed on Student/Faculty profile banner. | Example: `Electronics & Communication`. |
| **`Reg / Emp ID`** | University USN or Staff ID (`users.reg_no`). | Text input. | Optional / `""` | Saved in `users.reg_no`. Displayed on dashboard & user table. | Example: `FAC-PU-214`. |
| **`Password`** | Initial account password (`users.password_hash`). | Password input (`required`, `minLength=6`). | **Required** / `""` | Hashed via PBKDF2-SHA256 (`hash_password()`) before DB insert; plaintext is never stored. | User can sign in immediately via `/login`. |
| **`Create Account`** | Submits Create Account form. | Submit button. | Action | Calls `api.createAdminUser(newUser)` -> `POST /api/admin/users`, clears form, notifies `"Account created"`, refreshes user table. | Inserts `users` row with `is_active = True`. |

#### 8.6.2 Registered Accounts Table (`AdminDashboard.tsx:974`)

| Column / Control | Purpose & Meaning | Input Type | Working, Backend & DB Impact | Output & Practical Example |
|---|---|---|---|---|
| **User / Email** | Displays `full_name`, `@username · reg_no`, and `email`. | Read-only display. | Loaded from `GET /api/admin/users` (password hashes omitted). | Shows all accounts ordered by `id ASC`. |
| **`Role` `<select>`** | Dynamically reassigns a user's RBAC role (`users.role`). | `<select>` (`student`, `faculty`, `admin`). | `onChange` fires `api.updateAdminUser(u.id, { role })` -> `PUT /api/admin/users/{id}`. Updates `users.role`. | Toast `"Role updated for {username}"`; subsequent JWT tokens/routes reflect new role. |
| **`Status` Badge & `Disable`/`Enable` Button** | Suspends or restores account login access (`users.is_active`). | Pill badge + Toggle button. | Calls `api.updateAdminUser(u.id, { is_active: !u.is_active })` -> `PUT /api/admin/users/{id}`. Disabled users receive HTTP 403 on login and HTTP 403 in `get_current_user()` even with existing tokens. | Badge flips green `Active` <-> red `Disabled`. *(Note: Deleting users or editing `full_name`/`email`/`department`/`reg_no` inline is NOT implemented in the UI, though `AdminUserUpdate` schema supports editing those fields via API.)* |

---

### 8.7 Chatbot Knowledge Base Management (`chatbot` Tab)

| Element / Field Name | Purpose & Meaning | Input Type & Accepted Values | Req / Default | Working, Backend & DB Impact | Output & Practical Example |
|---|---|---|---|---|---|
| **`Topic Key (e.g. EXAM_CELL)`** | Unique identifier slug for the KB record (`knowledge_entries.topic_key`). | Text input (`required`, `min=2, max=64`, uppercased server-side). | **Required** / `""` | Verified unique via `POST /api/admin/knowledge` (HTTP 409 if duplicate). | Uniquely indexes entry for updates & citations (`kb_sources`). Example: `PLACEMENT_CELL`. |
| **Linked Node `<select>`** | Associates KB entry with a campus map node (`knowledge_entries.node_id`). | `<select>`: `No Linked Node` (`""` -> `NULL`) + all named nodes. | Optional / `""` | When set, chatbot gives `+10` retrieval bonus on place match, offers **Navigate Here** button on `/facilities`, and enables localized fallback summaries if translations are absent. | Linking `"HR"` links placement queries directly to `HR Block`. |
| **`Title`** | Heading displayed on `/facilities`, `/help`, and English chatbot cards (`knowledge_entries.title`). | Text input (`required`, `min=2, max=180`). | **Required** / `""` | Tokenized (`len > 4`) by `_retrieve_kb_entries()` for query scoring (`+3` points per matching word). | Renders as card heading & FAQ `<summary>`. Example: `Career & Placement Cell`. |
| **Verified factual answer `<textarea>`** | Authoritative campus facts (`knowledge_entries.content_en`). | `<textarea>` (`required`, `min=5`, `3` rows). | **Required** / `""` | Stored in `knowledge_entries.content_en`; returned directly by English chatbot & `/facilities`. | Grounds AI responses cleanly without hallucination. |
| **`Keywords (comma-separated)`** | Comma-separated trigger phrases improving RAG recall (`knowledge_entries.keywords`). | Text input. | Optional / `""` | Parsed by `_retrieve_kb_entries()`, awarding `+5` score per whole-word regex match. | Example: `placement, career, internship, interview`. |
| **`Save to Knowledge Base`** | Persists KB item (`POST /api/admin/knowledge`). | Submit button. | Action | Stores row (`category` defaults to `"facility"`, `is_faq=True`, `translations={}` since UI lacks category/translation inputs — see audit note below). | Appears immediately in Chatbot retrieval & `/facilities`. |
| **KB Entry `Delete` Button** | Removes KB record from database (`DELETE /api/admin/knowledge/{id}`). | Text button. | Action | Calls `api.deleteKnowledge(k.id)` and refreshes list. | Deletes row from `knowledge_entries`. |

> **Audit Notes on KB Management:** `KnowledgeCreate`/`KnowledgeUpdate` and `PUT /api/admin/knowledge/{id}` support editing `category`, `is_faq`, `title`, `content_en`, `keywords`, `node_id`, and `translations` (6-language JSON), **however `AdminDashboard.tsx` does NOT expose a category selector, 6-language translation editor, or an `Edit` button on existing KB cards**. Admins adding new entries without API `translations` rely on node fallback localization when queried in Indic languages.

---

### 8.8 Unanswered Questions Management (`chatbot` Tab, Bottom-Left)

- **Qualifying Rule (`chatbot_service.py:626`):** Any `POST /api/chatbot/ask` query whose intent drops through to `"unknown"` (no indoor room, greeting, thanks, tour, walk sim, DSA keyword, nav/location verb, matched campus location, or KB match `>= 5`) automatically inserts a row into `unanswered_queries` (`language`, `query_text`, `resolved=False`, `admin_notes=""`) alongside a `ChatbotLog` row (`was_answered=False`).
- **Admin UI Controls (`AdminDashboard.tsx:1067`):** Displays each logged `[language] query_text` and status (`"Pending review"` vs. `"Resolved"`). Clicking the green **`Resolve`** button calls `api.resolveUnanswered(uq.id, { resolved: true, admin_notes: "Reviewed by admin" })` -> `PUT /api/admin/unanswered/{id}`, flipping `resolved = True` in SQLite.
- **Audit Note:** Unlike an automated "Convert to KB" wizard, clicking `Resolve` only marks the log reviewed; converting an unanswered query into a new `KnowledgeEntry` requires the administrator to manually copy it into the "Add Knowledge Base / FAQ Entry" form directly above it.

---

### 8.9 Announcements Management (`monitoring` Tab + Backend API Audit)

| Field / Attribute | Implementation Status & Detailed Specification |
|---|---|
| **`Announcement title`** (`AdminDashboard.tsx:336`) | Text input (`required`, `min=3, max=180`), bound to `annForm.title`. Stored in `announcements.title`. Example: `Parking Diversion Near Main Gate`. |
| **Details `<textarea>`** (`AdminDashboard.tsx:343`) | `<textarea>` (`required`, `min=5`, `2` rows), bound to `annForm.body`. Stored in `announcements.body`. |
| **Target Audience `<select>`** (`AdminDashboard.tsx:352`) | `<select>` accepting `"all"` (`All (Student & Faculty)`), `"student"` (`Students Only`), or `"faculty"` (`Faculty Only`). Default `"all"`. Controls visibility in `GET /api/campus/graph` & `GET /api/user/dashboard`. |
| **`Publish` Button** (`AdminDashboard.tsx:361`) | Submit button calling `api.createAnnouncement(annForm)` -> `POST /api/admin/announcements`. Sets `created_by = admin.id` and UTC `created_at`. Shows toast `"Announcement published to dashboards"`. |
| **`priority` (`"normal" \| "important"`)** | Present in DB column (`announcements.priority`), `AnnouncementCreate` Pydantic schema, and `annForm` React default (`"normal"`), **but no dropdown selector exists in `AdminDashboard.tsx` JSX**. |
| **Category / Publication Date / Expiry Date / Edit / Delete UI** | **Not implemented** in `Announcement` DB model (`category` and `expiry_date` do not exist; `created_at` is automatic server timestamp). `DELETE /api/admin/announcements/{ann_id}` exists in `admin_router.py:430`, **but neither an Announcements list nor Edit/Delete buttons exist in `AdminDashboard.tsx` UI** — published announcements appear on `StudentDashboard` (`Campus Announcements`) and `FacultyDashboard` (`Campus Circulars`). |

---

### 8.10 DSA Visualization and Control Centre (`dsa` Tab)

| Field / Control Name | Purpose & Meaning | Input Type & Accepted Values | Req / Default | Working, Backend & DB Connection | Output & Practical Example |
|---|---|---|---|---|---|
| **`Source`** (`dsaSrc`) | Sets starting graph vertex for algorithm step simulation (`source_id`). | `<select>`: all `52` named `campus_nodes`. | **Required** / `"MG"` | Updates React state `dsaSrc`; passed in `POST /api/navigation/dsa-trace` reading live `campus_nodes` & `campus_edges`. | Marks node `A` (green) on 2D map exploration view. Example: `"MG"` (`Main Gate`). |
| **`Destination`** (`dsaDst`) | Sets target graph vertex for search termination (`destination_id`). | `<select>`: all `52` named `campus_nodes`. | **Required** / `"AUD"` | Updates React state `dsaDst`; algorithm halts immediately when `u == dst` (`visited` includes destination). | Marks node `B` (red) on map. Example: `"D"` (`D Block`). |
| **`Algorithm`** (`dsaAlgo`) | Selects uniform-cost Dijkstra vs. Euclidean heuristic-guided A* (`algo`). | `<select>`: `"dijkstra"` (`Dijkstra (Min-Heap)`), `"astar"` (`A* (Euclidean Heuristic)`). | **Required** / `"dijkstra"` | Passed to `calculate_dsa_trace() -> engine.shortest_path(..., capture_trace=True)`. Dijkstra uses `h=0`; A* uses Euclidean `h(n)`. | Selecting `"astar"` sharply reduces popped steps (`MG->D`: `15` steps vs. `69`). |
| **`Edge Weight`** (`dsaWeight`) | Chooses physical meters vs. ML-predicted traversal seconds (`weight_mode`). | `<select>`: `"distance"` (`Physical Distance (m)`), `"time"` (`AI Walk Time (sec)`). | **Required** / `"distance"` | Chooses `edge.distance_m` vs. `WalkingTimePredictor.predict_edge_seconds()` (with fixed `congestion=20, weather="clear", time_slot="offpeak"`). | Switches Min-Heap priority units between meters and seconds. |
| **`Execute Trace`** | Runs shortest-path trace on live DB graph (`runDsaTrace()`). | Action button. | Action | Invokes `api.getDsaTrace(...)` (`POST /api/navigation/dsa-trace`, Admin RBAC required), stores `trace_steps[]` and `adjacency_list[]`, jumps slider to final step. | Renders path overlay, visited nodes, heap snapshots, and adjacency table. |
| **`SkipBack` / `Animate` (`Pause`) / `SkipForward`** | Controls automated (`450ms` timer) and single-step animation across trace steps. | Playback icon/label buttons. | Optional / Paused | Mutates `stepIdx` cleanly inside `[0 .. trace_steps.length - 1]`. Resets cleanly when reaching end. | Yellow visited circles accumulate step-by-step on `CampusMap2D`. |
| **Timeline Scrubber Slider** | Directly jumps to any algorithm iteration `0..N-1`. | `<input type="range">` (`0` to `steps-1`). | Optional / Last step | Updates `stepIdx`, slicing `visited_order.slice(0, stepIdx + 1)` and switching `curStep` telemetry panels. | Allows inspecting exact heap contents when Fountain (`FRN`) is popped. |
| **Telemetry Cards (`STEP`, `POPPED`, `VISITED`, `UNVISITED`)** | Summarizes state of the algorithm at iteration `curStep.step`. | Read-only KPI cards. | Auto | Reads `curStep.step`, `curStep.current_node`, `curStep.visited_count`, `curStep.unvisited_count` returned from `CampusGraphEngine`. | Shows e.g. `STEP 15/15`, `POPPED D`, `VISITED 15`, `UNVISITED 94`. |
| **`Binary Min-Heap Queue` & `Edge Relaxations This Step`** | Displays top-10 frontier nodes (`pq.snapshot(10)`) & neighbor updates at step `k`. | Read-only scrollable telemetry lists. | Auto | Reads `curStep.heap_snapshot` (`{node, priority}`) and `curStep.relaxed_neighbors` (`{to, edge_code, edge_weight, new_g_cost}`). | Visualizes priority ordering & edge cost relaxation live. |
| **`Filter node…` (`Weighted Adjacency List O(V+E)`)** | Searches outgoing adjacency list across all `109` DB nodes (`adjSearch`). | Text input. | Optional / `""` | Client filters `dsaTrace.adjacency_list` on `row.id` or `row.name`, showing `{to_id}({distance_m}m[,CLOSED])`. | Typing `"MG"` shows `MG (Main Gate): EX(66m) -> AJ(57m) -> VP(74m) -> G2(153m)`. |

---

### 8.11 Other Admin Features & Unexposed Endpoint Audit
- **Header System Indicators & Dynamic Error Toasts:** Live closed/damaged edge count banner (`AdminDashboard.tsx:244`) triggers instant awareness when any walkway closes; bottom-right toast banner handles feedback/errors across all async actions.
- **`recent_chatbot_logs` & `users_by_role` (`analytics_service.py`):** Computed dynamically on `GET /api/admin/monitoring` (`users_by_role` counts per role and last 10 `ChatbotLog` rows), currently consumed at API level without dedicated visual widgets in `AdminDashboard.tsx`.
- **Interactive Edge Closures Synchronizing Both Views:** Reopening or closing an edge in Tab 3 immediately updates `Tab 5 DSA Trace` (`if (tab === "dsa") runDsaTrace()`) and live Visitor/Student routing.

---

## Chapter 9: Authentication, Security and Permissions

### 9.1 Authentication Mechanics
- **Password Hashing (`backend/app/auth.py:20`):** Uses Python standard library `hashlib.pbkdf2_hmac("sha256", ..., salt, 200_000)` with a unique 16-byte cryptographic salt (`secrets.token_hex(16)`), stored in `"pbkdf2_sha256$200000$<salt>$<hex>"` format and verified via timing-safe `hmac.compare_digest()`.
- **JWT Generation & Verification (`auth.py:38`):** Signed using `PyJWT` (`HS256`) containing `sub` (`str(user.id)`), `username`, `role`, `iat`, and `exp` (`now + 720 minutes` = 12 hours). Secrets load from `.env` `JWT_SECRET_KEY` (`config.py:10`).
- **Client Token Storage (`frontend/src/services/api.ts:13`):** Stored in browser `localStorage` under keys `"pu_cc3d_token"` and `"pu_cc3d_user"`. `AuthProvider` re-validates tokens on app load by calling `GET /api/auth/me`.

### 9.2 Role-Based Access Control (RBAC)
- **Public / Visitor:** Accesses `/`, `/about`, `/explore`, `/visitor`, `/facilities`, `/help`, `/login`, `/api/campus/*`, `/api/navigation/route`, `/api/navigation/indoor`, `/api/chatbot/*`. No login required.
- **Student / Faculty (`require_roles("student", "faculty", "admin")`):** Protects `/api/user/*` endpoints (`/dashboard`, `/favorites`, `/history`) and filters `/student` / `/faculty` via `ProtectedRoute.tsx`. Note: UI routes `/student` and `/faculty` allow `"admin"` access alongside that role.
- **Admin (`require_roles("admin")`):** Enforced at the router dependency level (`APIRouter(dependencies=[Depends(require_roles("admin"))])`) on **all 19 `/api/admin/*` routes**, plus `POST /api/navigation/dsa-trace`. Verified via `test_rbac_security_and_admin_closures`: unauthenticated callers receive **HTTP 401**, Student/Faculty callers receive **HTTP 403**, and disabled users (`is_active = False`) are blocked in both `login()` and `get_current_user()`.

### 9.3 Stage B/C Security Controls & Remaining Considerations
1. **Verified SMTP Password Reset (`/api/auth/request-reset` & `/api/auth/confirm-reset`):** Replaced unauthenticated password resets with cryptographically secure single-use time-limited tokens (`secrets.token_urlsafe(32)`), storing only SHA-256 digests in `password_reset_tokens`, enforcing atomic single-use `used_at` claims, returning uniform non-enumerating responses, logging zero tokens/secrets, and failing safely with HTTP `503` when SMTP is unconfigured.
2. **Production Secret & Credential Hygiene:** `Settings.validate_production_security()` aborts startup in `APP_ENV=production` if `JWT_SECRET_KEY` is weak or left at the dev default, or if `CORS_ORIGINS` includes `*`. `seed_data.py` never seeds hardcoded demo passwords in production (using `INITIAL_ADMIN_*` env bootstrap instead), and `LoginPage.tsx` contains zero hardcoded credentials.
3. **Rate Limiting, RBAC & Server Hardening:** Auth/reset endpoints apply sliding-window `HTTP 429` throttling (`rate_limit.py`); auth/profile schemas enforce `extra="forbid"`; admins cannot disable or demote their own signed-in account; and `main.py` enforces security response headers (`X-Content-Type-Options`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy`, `Permissions-Policy`, HSTS in prod), safe generic `500` JSON errors, `/api/*` `404` handling, and `is_relative_to` static path traversal checks.
4. **Remaining Architectural Notes:** Bearer JWTs still reside in `localStorage` (`api.ts`, requiring strict XSS avoidance until/unless migrated to `HttpOnly` cookies), and server-side `/api/chatbot/tts` audio synthesis calls external `gTTS` without per-IP throttling beyond bounded LRU caching.

---

## Chapter 10: Complete User Workflows

### 10.1 Visitor Workflow (`/visitor`, Public — Fully Implemented)
1. Opens website (`/` Hero) -> clicks **Start Navigation (No Login)** -> lands on `VisitorDashboard` (`NavigationWorkspace` defaulted to **`L` -> `AUD`**).
2. Sees pulsing live beacon **`You are here – L Block, First Floor`** centered inside translucent L Block (3D) or bordered `1F` rectangle (2D), clickable top-left to focus camera.
3. Opens top-right **`Map Controls`** hamburger menu to switch `Aerial`, `Main Gate`, `360° Avenue`, `HR Plaza`, `Fountain`, `Top View`, or `Follow Walker`, or switches `Day / Dusk / Night`.
4. Uses **Search/Filter**, **From**, **Swap**, **To**, **Quick Destination Shortcuts**, or **Route Engine Settings** (`Dijkstra/A*`, `Distance/AI Time`, Congestion, Weather, Time Slot) -> views up to 3 color-coded routes, Leg 1 (`L-103 -> ENT` indoor exit), Leg 2 outdoor steps, and optional Leg 3 destination building floor/room + **3D Indoor Cutaway (`Enter Block`)** or **360° Virtual Tour** iframe modal.
5. Switches language (`English`, `ಕನ್ನಡ`, `हिन्दी`, `தமிழ்`, `తెలుగు`, `മലയാളം`) -> speaks via Mic or types in Chatbot -> triggers automatic map routing + synchronized native-script MP3 voice guidance with `Pause`/`Resume`/`Stop`/`Repeat`/`0.85x-1.15x` speed controls.
   - *Partial/Unimplemented check:* Live GPS tracking (`Track Live GPS`) falls back to `L Block, First Floor` whenever GPS coordinates lie outside Presidency University `gpsBounds` (`13.1688–13.1748°N`, `77.5335–77.5388°E`).

### 10.2 Student Workflow (`/student`, Authenticated — Fully Implemented)
1. Signs in (or self-registers) under the **Student** tab on `/login` (`role = "student"`).
2. Views top Student header (`full_name`, `reg_no`, `department`, `email`), clicks **Edit Profile** to update profile fields (`PUT /api/auth/me`).
3. Interacts with 4 live DB cards (`GET /api/user/dashboard`): **Favourite Locations** (`★` button in Route Finder saves/removes destinations), **Frequently Visited** (auto-counted trip badges), **Navigation History** (click trip to reload route, or `Clear`), and **Campus Announcements** (`target_role` in `["all", "student"]`).
4. Uses full synchronized `NavigationWorkspace` (same 2D/3D/Indoor/Voice/Chatbot engine as Visitor).

### 10.3 Faculty Workflow (`/faculty`, Authenticated — Implemented cleanly as Extensible Module)
1. Signs in (or self-registers) under the **Faculty** tab on `/login` (`role = "faculty"`).
2. Views **Faculty Dashboard** with quick parking shortcuts (**`F2W Parking -> HR`**, **`F4W Parking -> Auditorium`**), Saved Faculty Locations, Frequent Destinations, Recent Trips, Campus Circulars (`target_role` in `["all", "faculty"]`), and identical centralized `NavigationWorkspace`.
3. *Intentional Scope Boundary:* Inline **Edit Profile** button and **Clear History** button present in `StudentDashboard.tsx` were omitted in `FacultyDashboard.tsx` (faculty can still update profile via `/api/auth/me` if exposed later); faculty-specific features (office hours / lab timetable) are structured as clean future extensions.

### 10.4 Administrator Workflow (`/admin`, Restricted RBAC — Detailed Scope)
1. Signs in strictly under the **Admin** tab (`POST /api/auth/login`).
2. **Implemented in UI & Backend:** System KPI monitoring & Popular Destinations bar chart + Announcement publish (`Tab 1`), Node creation + name edit + restrict toggle + cascade delete (`Tab 2`), Interactive map close-path mode + Edge create/close/1-way/delete + filter (`Tab 3`), Damage reporting with instant path restriction + Expected reopen + Mark Repaired & Reopen (`Tab 4`), Animated step-by-step Dijkstra/A* + Min-Heap queue + Edge relaxation + Weighted Adjacency List inspector (`Tab 5`), Account creation (`student`/`faculty`/`admin`) + Role dropdown + Enable/Disable toggle (`Tab 6`), KB create/delete + Unanswered query `Resolve` queue (`Tab 7`).
3. **Backend-Only / Not Wired in UI:** Editing Buildings (`PUT /api/admin/buildings/{id}`), editing existing KB entries or per-language translations (`PUT /api/admin/knowledge/{id}`), deleting announcements (`DELETE /api/admin/announcements/{id}`), Announcement priority dropdown, and UI tables for `users_by_role` / `recent_chatbot_logs` returned by `/api/admin/monitoring`.

---

## Chapter 11: API and Component Relationship Diagrams

### 11.1 Complete System Architecture
<!-- DIAGRAM:01_system_architecture.png -->
```mermaid
flowchart TB
  subgraph Client["Layer 1: React 19 + TypeScript + Vite Frontend"]
    Pages["Pages: Home, About, Explore, Visitor, Facilities, Help, Login, Student, Faculty, Admin"]
    NW["NavigationWorkspace"]
    Map3D["CampusMap3D + legacy3d/scene3d.js (Three.js r128)"]
    Map2D["CampusMap2D (SVG Guide / Plan / Satellite)"]
    Indoor["Indoor3DModal + legacy3d/indoor.js"]
    Voice["VoiceAssistantWidget + ChatbotPanel (Web Speech + HTML5 Audio)"]
    Pages --> NW
    NW --> Map3D
    NW --> Map2D
    NW --> Indoor
    NW --> Voice
  end

  subgraph API["Layer 2: FastAPI + Pydantic + JWT Security"]
    R_Auth["auth_router (/api/auth)"]
    R_Camp["campus_router (/api/campus)"]
    R_Nav["navigation_router (/api/navigation)"]
    R_Chat["chatbot_router (/api/chatbot)"]
    R_User["user_router (/api/user)"]
    R_Adm["admin_router (/api/admin, require_roles('admin'))"]
  end

  subgraph Core["Layer 3: DSA, ML & NLP Core Services"]
    Graph["CampusGraphEngine (AdjList + MinHeap + Dijkstra/A*)"]
    IndEng["IndoorBuildingEngine (Floor Dijkstra)"]
    ML["WalkingTimePredictor (RandomForest 90 trees)"]
    ChatSvc["chatbot_service + multilingual_service + campus_vocabulary + translation_service + speech_service (gTTS)"]
    Analytics["analytics_service"]
  end

  subgraph Data["Layer 4: SQLite / PostgreSQL + SQLAlchemy ORM"]
    DB[("SQLite / PostgreSQL (13 Tables + Alembic)")]
    Joblib["walking_rf_model.joblib + metrics.json"]
  end

  Client -->|"HTTP JSON + Bearer JWT"| API
  R_Nav --> Graph
  R_Nav --> IndEng
  Graph --> ML
  ML --> Joblib
  R_Chat --> ChatSvc
  ChatSvc --> Graph
  R_Adm --> Analytics
  API --> DB
  Core --> DB
```

### 11.2 Frontend Component Hierarchy
<!-- DIAGRAM:02_frontend_hierarchy.png -->
```mermaid
flowchart TD
  App["App (AuthProvider + BrowserRouter + AppShell)"] --> Nav["Navbar + Mobile Phone Frame + Footer"]
  App --> Pub["Public Pages (HomePage, AboutPage, ExploreCampusPage, FacilitiesPage, HelpPage, LoginPage)"]
  App --> Vis["VisitorDashboard (/visitor)"]
  App --> Stu["ProtectedRoute(student|admin) -> StudentDashboard"]
  App --> Fac["ProtectedRoute(faculty|admin) -> FacultyDashboard"]
  App --> Adm["ProtectedRoute(admin) -> AdminDashboard (7 Tabs)"]

  Vis --> NW["NavigationWorkspace (Mobile & Desktop Sync)"]
  Stu --> NW
  Fac --> NW

  NW --> C3D["CampusMap3D (Top-Right Corner Menu + L Block 1F Marker)"]
  NW --> C2D["CampusMap2D (SVG + L Block 1F Highlight)"]
  NW --> Ind["Indoor3DModal (IndoorView Cutaway)"]
  NW --> VAW["VoiceAssistantWidget (STT/TTS Controllers)"]
  NW --> Bot["ChatbotPanel"]
  Adm --> C2D
```

### 11.3 Frontend-to-Backend API Communication
<!-- DIAGRAM:03_api_communication.png -->
```mermaid
sequenceDiagram
  autonumber
  participant UI as React (NavigationWorkspace / Dashboards)
  participant API as api.ts (fetch + Bearer JWT)
  participant Fast as FastAPI Routers
  participant Svc as Navigation / Chatbot / Admin Services
  participant DB as SQLite (campus_connect.db)

  UI->>API: getGraph()
  API->>Fast: GET /api/campus/graph
  Fast->>DB: Query Nodes, Edges, Buildings, Parking, Announcements
  DB-->>UI: Snapshot + ML Benchmark

  UI->>API: computeRoute({source_id:"L", destination_id:"AUD", algo, weight_mode})
  API->>Fast: POST /api/navigation/route
  Fast->>Svc: calculate_routes() -> CampusGraphEngine + RandomForest
  Svc->>DB: Filter open edges & log NavigationHistory
  Svc-->>UI: 3 Distinct Routes + Localized Steps + Speech Text

  UI->>API: computeIndoorRoute({building_id:"L", from_id:"L-103", to_id:"ENT"})
  API->>Fast: POST /api/navigation/indoor
  Fast->>Svc: IndoorBuildingEngine.route() -> Stairs/Lift exit path
  Svc-->>UI: Building floors, rooms & Leg 1 indoor route
```

### 11.4 Database Entity-Relationship Diagram
<!-- DIAGRAM:04_database_erd.png -->
```mermaid
erDiagram
  users ||--o{ favorite_locations : saves
  users ||--o{ navigation_history : triggers
  users ||--o{ announcements : publishes
  users ||--o{ road_damage_reports : files
  users ||--o{ chatbot_logs : asks
  campus_nodes ||--o| buildings : extends
  campus_nodes ||--o| parking_lots : extends
  campus_nodes ||--o{ campus_edges : source_node
  campus_nodes ||--o{ campus_edges : target_node
  campus_nodes ||--o{ favorite_locations : bookmarked
  campus_nodes ||--o{ knowledge_entries : describes
  campus_edges ||--o{ road_damage_reports : blocks

  users {
    int id PK
    string username UK
    string email UK
    string role
    bool is_active
  }
  campus_nodes {
    string id PK
    int node_num UK
    string name
    string category
    float x_px
    float y_px
    bool is_restricted
  }
  buildings {
    string id PK,FK
    int floors
    bool has_lift
    bool has_ramp
  }
  campus_edges {
    int id PK
    string edge_code UK
    string source_id FK
    string target_id FK
    int distance_m
    string pathway_type
    bool is_one_way
    bool is_closed
    string maintenance_status
  }
  road_damage_reports {
    int id PK
    int edge_id FK
    string severity
    string status
    string expected_reopen_date
    int reported_by FK
  }
  knowledge_entries {
    int id PK
    string topic_key UK
    string node_id FK
    string title
    text translations_json
  }
```

### 11.5 Navigation Algorithm Workflow
<!-- DIAGRAM:05_navigation_dsa_workflow.png -->
```mermaid
flowchart LR
  S["Start Location (Default: L Block 1F L-103)"] --> IndExit["Optional Indoor Exit Route (/api/navigation/indoor)"]
  IndExit --> Build["build_graph_from_db(): Load 109 Nodes & 129 Edges"]
  Build --> Filter["Skip is_closed / !is_accessible / maintenance!='open'"]
  Filter --> Algo{"Algorithm & Weight"}
  Algo -->|"Dijkstra Dist"| MinH1["MinHeap: f(u) = g(u), w = distance_m"]
  Algo -->|"A* Time"| MinH2["MinHeap: f(u) = RF_sec + euclid_m / 1.65"]
  MinH1 --> Multi["find_three_routes(): Edge & Corridor Banning (overlap < 0.72)"]
  MinH2 --> Multi
  Multi --> Steps["Turn Angle + 6-Language Localization + Phonetic Speech"]
  Steps --> Sync["Sync Polylines across 2D SVG & 3D Three.js Ribbon + Walker"]
```

### 11.6 Chatbot & Multilingual Voice Workflow
<!-- DIAGRAM:06_chatbot_voice_workflow.png -->
```mermaid
flowchart LR
  Mic["Microphone (BCP-47 Locked: en-IN / kn-IN / hi-IN / ta-IN / te-IN / ml-IN)"] --> Norm["ASR Campus Normalization (deblock -> D Block)"]
  Norm --> Intent["detect_intent() + extract_from_to()"]
  Intent -->|"Navigation"| NavEng["Shared calculate_routes()"]
  Intent -->|"Facility / KB"| RAG["_retrieve_kb_entries() on KnowledgeEntry"]
  Intent -->|"Unknown"| Unans["Insert UnansweredQuery + Honest Refusal"]
  NavEng --> Guard["validate_language_output() Unicode Script Isolation Guard"]
  RAG --> Guard
  Unans --> Guard
  Guard --> TTSPrep["prepare_speech_text() (Acronyms + Metric Units)"]
  TTSPrep --> Output["Hybrid TTS: Cloud gTTS MP3 (128-clip LRU) or Browser SpeechSynthesis"]
```

### 11.7 Admin Dashboard Workflow
<!-- DIAGRAM:07_admin_panel_workflow.png -->
```mermaid
flowchart TB
  Login["Admin Login (JWT role='admin')"] --> Guard["require_roles('admin') FastAPI Dependency"]
  Guard --> Mon["Tab 1: Monitoring KPIs + Popular Destinations + Announcements"]
  Guard --> Loc["Tab 2: Location CRUD (Create / Inline Edit / Restrict / Delete)"]
  Guard --> Road["Tab 3: Interactive Close-Path Map + Edge Create/Close/1-Way/Delete"]
  Guard --> Dmg["Tab 4: Damage Reports -> Auto-Closes Edge -> Repair Reopens Edge"]
  Guard --> DSA["Tab 5: DSA Visualizer (Step MinHeap + Relaxations + Adjacency List)"]
  Guard --> Usr["Tab 6: User Create + Role Assign + Enable/Disable Toggle"]
  Guard --> KB["Tab 7: KB Add/Delete + Unanswered Queue Resolve"]
```

---

## Chapter 12: Project Limitations and Future Improvements

### 12.1 Observed Existing Limitations, Gaps & Technical Debt (Code-Verified)
1. **Auth & Deployment Hardening (Resolved in Stages B & C):** Insecure direct password reset (`/api/auth/reset-password`), hardcoded frontend demo credentials, and dev-only SQLite defaults were replaced by SHA-256 SMTP reset tokens (`/api/auth/request-reset` & `/api/auth/confirm-reset`), rate limiting, `APP_ENV=production` secret validation, Alembic migrations, and PostgreSQL (`psycopg`) support. Remaining client hardening includes moving JWT storage from `localStorage` to `HttpOnly` cookies and adding per-IP rate limiting to `/api/chatbot/tts`.
2. **Admin UI vs. Backend Discrepancies (`AdminDashboard.tsx` vs. `admin_router.py`):**
   - `PUT /api/admin/buildings/{id}` (`updateBuilding`), `PUT /api/admin/knowledge/{id}` (`updateKnowledge`), and `DELETE /api/admin/announcements/{id}` exist in backend routes but have **no corresponding Admin UI screens/buttons**.
   - Announcements lack priority selector in JSX, category, expiry date, and edit/delete table controls.
   - Knowledge creation UI lacks a 6-language translation JSON editor and category selector.
   - User Management UI lacks user deletion and inline profile editing (`full_name`, `email`, `department`, `reg_no`).
   - Damaged Road Reports lack photo uploads and approve/reject queues (`description` acts directly on `restriction_note`).
   - Monitoring UI omits rendering `recent_chatbot_logs` and `users_by_role` already computed by `analytics_service.py`.
3. **Synthetic ML Training Data (`train_walking_model.py`):** While `RandomForestRegressor` (`R² = 0.986`, `MAE = 4.84s`) is genuinely trained and evaluated on 2,400 samples, those samples come from a physics equation rather than empirical field walk telemetry.
4. **Navigation Topology & Junction Granularity (`campus_connect.db`):** `57` intermediate path nodes are unnamed junctions (`FRN`, `VBj`, etc.), so turn steps referencing intermediate junctions speak/display short codes rather than landmark intersection phrases. Additionally, L Block First Floor (`L-103 -> ENT`) currently renders as a separate Leg 1 indoor card + modal walkthrough rather than drawing continuous interior-to-exterior polylines on a single unified 3D camera pass.
5. **Multilingual & Voice Edge Cases:** Optional LLM keys (`GEMINI_API_KEY`, `OPENAI_API_KEY`) are empty in default `.env` (operating deterministically on DB + KB); browser `SpeechRecognition` support varies across non-Chromium browsers (e.g., Firefox); online `gTTS` requires outbound connectivity for uncached phrases; and exact-substring KB keyword matching can be sensitive to Unicode Zero-Width Non-Joiner (`U+200C`) characters on certain mobile Indic keyboards.
6. **Runtime GPS Simulation:** Browser Geolocation falls back to L Block First Floor outside the Yelahanka campus GPS bounding box (`gpsBounds`), and PostgreSQL/PostGIS spatial indexing is only scaffolded as SQL DDL (`schema.sql`) while runtime uses SQLite.

### 12.2 Recommended Future Improvements (Not Yet Implemented)
1. **Extended Security Hardening:** Migrate JWT storage from `localStorage` to `HttpOnly; Secure; SameSite` cookies with refresh-token rotation and add per-IP rate limits on `/api/chatbot/tts`.
2. **Complete Admin Control Parity:** Add UI tabs/modals for Building Floor/Lift editing, full Knowledge Entry editing + 6-language translation inputs, "Promote Unanswered Query -> KB" one-click draft conversion, Announcement expiry dates + table management, image attachments on road damage reports, and live Chatbot Logs table in Monitoring.
3. **True Hybrid Indoor-Outdoor Single-Path Visualization:** Stitch `IndoorBuildingEngine` floor waypoints and exterior `CampusGraphEngine` vertices into a single continuous multi-leg itinerary summary (total combined indoor + outdoor distance & time).
4. **Offline Neural TTS & Cross-Browser Server STT:** Add Whisper/Vosk server STT fallback for browsers lacking Web Speech API and offline Piper/ONNX neural Indic TTS voices alongside ZWNJ (`\u200c`) query normalization and junction landmark naming.
5. **Real Telemetry Re-Training:** Collect anonymized Walk Sim / on-campus GPS segment timings to recalibrate `WalkingTimePredictor` against real campus foot-traffic data.
