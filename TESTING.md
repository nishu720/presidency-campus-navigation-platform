# Testing & Verification Documentation

## 1. Automated Backend Suites (`backend/tests/`)
Run from `backend/`:
```powershell
.\.venv\Scripts\python.exe -m pytest -v tests/test_backend.py
.\.venv\Scripts\python.exe -m pytest -v tests/test_voice_multilingual.py
.\.venv\Scripts\python.exe -m pytest -v tests/test_security_stage_b.py
.\.venv\Scripts\python.exe -m pytest -v tests/test_postgresql_stage_c.py
```

Verified automated test coverage:
1. **Campus Graph & ML Readiness (`test_health_and_campus_graph`):** Verifies API health, `109+` nodes, `129+` edges, `22` buildings, `6` parking lots, and evaluated Random Forest model artifacts.
2. **Walkable Geometry Integrity (`test_edges_never_cross_buildings`):** Liang-Barsky segment-rectangle intersection check confirming **0 edges** cross any of the `22` building footprints.
3. **Centralized DSA Routing (`test_visitor_navigation_dijkstra_vs_astar_and_alternatives`):** Confirms Visitor navigation works without auth, Dijkstra and A* return identical shortest physical distances (`S2W -> D`), and multiple alternative routes have distinct paths.
4. **Server-Side RBAC & Dynamic Road Closures (`test_rbac_security_and_admin_closures`):**
   - Verifies `401`/`403` for Visitor, Student, and Faculty on `/api/admin/*` and `/api/navigation/dsa-trace`.
   - Verifies self-registration as `admin` returns `403`.
   - Verifies Admin damage reporting automatically excludes the damaged pathway from subsequent route computations, and marking repaired restores routing.
5. **Multilingual Chatbot Across All 6 Languages (`test_multilingual_chatbot_all_6_languages_and_unknown`):**
   - Verifies natural-language navigation queries in English (`"How can I reach D Block from Student 2-Wheeler Parking?"`), Kannada, Hindi, Tamil, Telugu, and Malayalam resolve `D Block` (and `S2W -> D` for English).
   - Verifies unknown out-of-scope queries return `was_answered: false` without hallucinating and log to `unanswered_queries`.
6. **Indoor Multi-Floor Navigation (`test_indoor_navigation`):** Verifies indoor Dijkstra stairs vs lift calculation for `D -> D-305`.

## 2. Frontend TypeScript & Production Build
Run from `frontend/`:
```powershell
npm run build
```
Executes `tsc -b` strict TypeScript checking and Vite production bundling.

## 3. End-to-End Browser Verification
Launch the full stack via `start.ps1` (or uvicorn serving `frontend/dist` at `http://127.0.0.1:8000`) and verify:
- Public navigation flow across Home, About Project, Explore Campus, Visitor Navigation, Facilities, Help, and Login.
- 2D / 3D map synchronization and Day/Dusk/Night 3D rendering.
- Visitor, Student, Faculty, and Admin role logins, route calculation, chatbot interactions, and 6-language switcher.
- Responsive layout across desktop (`1440px`) and mobile (`390px`) viewports with zero console errors.
