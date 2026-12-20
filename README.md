# Presidency University – Campus Connect 3D

**Intelligent Multilingual Campus Navigation, AI Voice Assistant & DSA-Based Route Optimization Platform**

Built for **Presidency University, Itgalpur, Rajanukunte, Yelahanka, Bengaluru, Karnataka 560119**.

---

## Key Features

- **Four Role-Based Experiences Sharing One Central Engine:**
  - **Visitor (No Login Required):** Instant access to 2D/3D campus maps, Dijkstra & A* shortest/fastest/alternative routes, turn-by-turn directions, AI chatbot, 6-language voice assistant, live GPS / walk simulation, and indoor 3D block navigation.
  - **Student Dashboard (Authenticated):** Personalized student profile, saved favourite locations, frequently visited destinations, navigation history, and student campus announcements.
  - **Faculty Dashboard (Authenticated):** Separate faculty dashboard architecture with profile, parking shortcuts (`F2W` / `F4W`), favourites, history, and circulars.
  - **Admin Control Centre (Strictly RBAC Protected):** CRUD management for campus locations, buildings, roads/pathways, damaged-road maintenance reports with automatic rerouting, step-by-step DSA Control Centre (Dijkstra, A*, Binary MinHeap, Weighted Adjacency List), user account management, chatbot knowledge base & unanswered query review, and real DB-backed system monitoring.
- **Synchronized 2D & 3D Campus Visualization:**
  - **2D Map:** Official Campus Guide Map, Vector Campus Plan (campus boundary, main road, 3 entry points, lawns, sports courts, parking zones, tree rows), and Satellite overlay with zoom/pan and live beacon.
  - **3D Campus (Three.js):** Multi-storey white academic blocks, curved Main Gate (English + Kannada), Gate 2, HR Plaza canopy, animated multi-tier Fountain, O.A.T, 5 Food Point plazas, Medical Room, 6 Parking Lots with vehicles, wind-animated trees, Day/Dusk/Night lighting, and animated route walker.
  - **Indoor 3D Navigation:** Cutaway per-floor plans with U-shaped staircases, animated lifts, and indoor Dijkstra routing (`Auto / Stairs / Lift`).
- **Centralized DSA + Evaluated ML Engine:**
  - Custom Binary `MinHeap` + Weighted Adjacency List (`109` nodes, `129` walkable pathways, `22` buildings, `6` parking lots).
  - Genuine `scikit-learn` `RandomForestRegressor` (90 trees) trained on `1,920` and evaluated on `480` held-out walkway traversal samples (`MAE: 4.84s`, `RMSE: 6.77s`, `R²: 0.986` vs Multiple Linear Regression `MAE: 9.44s`, `R²: 0.9525`).
- **Six-Language AI Voice Assistant & Grounded RAG Chatbot:**
  - Supports **Kannada (`kn`)**, **English (`en`)**, **Hindi (`hi`)**, **Tamil (`ta`)**, **Telugu (`te`)**, and **Malayalam (`ml`)**.
  - Native Web Speech API integration paired with automatic server-side `gTTS` MP3 fallback when local regional voices are unavailable.

---

## Project Structure

```text
presidency-campus-connect-platform/
├── backend/
│   ├── app/
│   │   ├── dsa/              # MinHeap, CampusGraphEngine (Dijkstra, A*, 3-routes, trace), IndoorBuildingEngine
│   │   ├── ml/               # scikit-learn Random Forest training, evaluation & runtime predictor
│   │   ├── routers/          # auth, campus, navigation, chatbot, user, admin REST endpoints
│   │   ├── services/         # navigation, grounded RAG chatbot, 6-language NLU/TTS, analytics
│   │   ├── auth.py           # PBKDF2-SHA256 hashing, JWT auth, server-side RBAC guards
│   │   ├── models.py         # SQLAlchemy ORM models
│   │   ├── seed_data.py      # Presidency University graph, buildings, parking, KB & demo accounts
│   │   └── main.py           # FastAPI entry point & production SPA static mount
│   ├── schema.sql            # Relational SQL DDL (SQLite / PostgreSQL compatible)
│   ├── requirements.txt
│   └── tests/test_backend.py
├── frontend/
│   ├── public/maps/          # Official campus guide & satellite map imagery
│   └── src/
│       ├── components/       # CampusMap2D, CampusMap3D, Indoor3DModal, VoiceAssistantWidget, ChatbotPanel, NavigationWorkspace
│       ├── pages/            # Home, About, Explore, Facilities, Help, Login, Visitor, Student, Faculty, Admin
│       ├── i18n/             # 6-language UI strings
│       └── services/api.ts
├── .env.example
├── API_DOCS.md
├── TESTING.md
└── start.ps1
```

---

## Installation & Quick Start

### 1. Configure Environment (Optional)
```powershell
Copy-Item .env.example backend\.env
```
By default, the backend runs cleanly with zero external setup using local SQLite (`backend/campus_connect.db`) and the built-in grounded RAG knowledge engine. Optionally add `GEMINI_API_KEY` or `OPENAI_API_KEY` in `backend\.env` for LLM conversational phrasing (never exposed to the frontend).

### 2. Backend Setup
```powershell
cd backend
python -m venv --system-site-packages .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m app.ml.train_walking_model
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### 3. Frontend Setup
In a second terminal:
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in Chrome, Edge, or Firefox.

### Production Single-Server Mode
After running `npm run build` in `frontend/`, FastAPI serves the built SPA automatically at `http://127.0.0.1:8000` (and interactive Swagger API docs at `http://127.0.0.1:8000/docs`).

---

## Authentication & Production Account Provisioning

- **Visitor Access:** No login required (`/` and `/visitor`).
- **Student & Faculty Accounts:** Self-register through `/login` or be provisioned by an administrator via `/admin`.
- **Administrator Bootstrap in Production:** Default accounts are never auto-seeded when `APP_ENV=production`. Set `INITIAL_ADMIN_USERNAME`, `INITIAL_ADMIN_EMAIL`, and a strong `INITIAL_ADMIN_PASSWORD` (>= 12 characters) in `.env` or Render Environment Variables (alongside a strong 32+ character `JWT_SECRET_KEY`), or migrate existing verified accounts.
- **Email Password Reset:** Configure provider-independent `SMTP_*` environment variables (see [`.env.example`](.env.example)) to enable time-limited, single-use reset tokens.
