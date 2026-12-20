# REST API Documentation – Presidency University Campus Connect 3D

Base URL (local dev): `http://127.0.0.1:8000`
Interactive OpenAPI / Swagger UI: `http://127.0.0.1:8000/docs`

---

## 1. Health & Campus Graph (Public)
- `GET /api/health` — Returns service health and version.
- `GET /api/campus/graph` — Returns full campus config, evaluated ML benchmark metrics, `109` nodes, `129` edges, `22` buildings, `6` parking lots, and announcements.
- `GET /api/campus/locations?category=&q=` — Searchable named campus locations.

## 2. Centralized Navigation Engine (Shared Across All 4 Roles)
- `POST /api/navigation/route`
  - Body: `{ source_id, destination_id, algo: "dijkstra"|"astar", weight_mode: "distance"|"time", congestion: 0..100, weather: "clear"|"rain"|"hot", time_slot: "offpeak"|"morning"|"lunch", language: "en"|"kn"|"hi"|"ta"|"te"|"ml" }`
  - Returns up to 3 distinct routes (`Shortest Distance`, `Fastest Route`, `Alternative Route`), localized turn-by-turn directions, distance, AI walk time, footsteps, and turn count.
- `POST /api/navigation/indoor`
  - Body: `{ building_id, from_id, to_id, mode: "auto"|"stairs"|"lift" }`
  - Returns indoor Dijkstra route plus stairs vs lift comparison.
- `POST /api/navigation/dsa-trace` **(Admin RBAC Only)**
  - Returns step-by-step Dijkstra/A* trace, Binary Min-Heap queue snapshots, edge relaxations, visited/unvisited counts, and weighted adjacency list.

## 3. Multilingual AI Chatbot & Voice
- `GET /api/chatbot/languages` — Lists all 6 supported languages (`en`, `kn`, `hi`, `ta`, `te`, `ml`) with BCP-47 speech codes and sample prompts.
- `POST /api/chatbot/ask` — Body: `{ query, language, current_source, algo, weight_mode, congestion, weather, time_slot }`. Returns grounded RAG response, speech text, detected intent, and map navigation/indoor/360 action.
- `GET /api/chatbot/tts?lang=kn&text=...` — Server-side `gTTS` MP3 synthesis fallback for all 6 languages.
- `GET /api/chatbot/knowledge?category=` — Public campus FAQ & facility knowledge base.

## 4. Authentication & User Profile
- `POST /api/auth/login` — Body: `{ identifier, password, expected_role? }`. Rate-limited; returns Bearer JWT + user object.
- `POST /api/auth/register` — Registers `student` or `faculty` accounts (`403` for admin self-registration). Rate-limited.
- `POST /api/auth/request-reset` — Body: `{ identifier }`. Rate-limited, non-enumerating; sends a single-use time-limited verification token via configured SMTP (`503` if SMTP is unconfigured).
- `POST /api/auth/confirm-reset` — Body: `{ token, new_password }`. Rate-limited; validates SHA-256 hashed single-use token and updates password atomically.
- `GET /api/auth/me` / `PUT /api/auth/me` — Read/update current authenticated user profile (`extra="forbid"`, role cannot be modified).

## 5. Student & Faculty Dashboard (`/api/user`, Authenticated)
- `GET /api/user/dashboard` — Profile, navigation history, saved favourites, frequently visited locations, and role announcements.
- `POST /api/user/favorites` — Save a campus location (`{ node_id, label }`).
- `DELETE /api/user/favorites/{node_id}` — Remove favourite.
- `DELETE /api/user/history` — Clear own navigation history.

## 6. Admin Control Centre (`/api/admin`, Strictly `admin` Role Only — `401/403` Otherwise)
- `GET /api/admin/monitoring` — Real DB metrics (users, nav requests, popular destinations, closed/damaged roads, chatbot usage).
- `POST/PUT/DELETE /api/admin/nodes` & `PUT /api/admin/buildings/{id}` — Campus locations & building metadata CRUD.
- `POST/PUT/DELETE /api/admin/edges` — Pathway CRUD, closures, one-way flags, maintenance status.
- `GET/POST/PUT /api/admin/damage-reports` — File damaged road reports, set expected reopen dates, auto-restrict & reopen pathways.
- `GET/POST/PUT /api/admin/users` — Manage student, faculty, and admin accounts & permissions.
- `GET/POST/PUT/DELETE /api/admin/knowledge` & `GET/PUT /api/admin/unanswered` — Manage chatbot KB and unanswered queries.
- `POST/DELETE /api/admin/announcements` — Publish/remove campus announcements.
