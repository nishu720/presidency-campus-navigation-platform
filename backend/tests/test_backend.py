import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

# Isolate test DB
TEST_DB = BACKEND_DIR / "test_campus_connect.db"
if TEST_DB.exists():
    TEST_DB.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"

from app.database import engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c
    engine.dispose()
    if TEST_DB.exists():
        TEST_DB.unlink()


def _login(client, identifier, password, expected_role=None):
    resp = client.post(
        "/api/auth/login",
        json={"identifier": identifier, "password": password, "expected_role": expected_role},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_health_and_campus_graph(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    g = client.get("/api/campus/graph")
    assert g.status_code == 200
    data = g.json()
    assert len(data["nodes"]) >= 109  # 107 + VP + OAT
    assert len(data["edges"]) >= 129
    assert len(data["buildings"]) == 22
    assert len(data["parking_lots"]) == 6
    assert data["ml_benchmark"]["trained_and_evaluated"] is True


def test_edges_never_cross_buildings(client):
    data = client.get("/api/campus/graph").json()
    nodes = {n["id"]: n for n in data["nodes"]}
    buildings = data["buildings"]

    def seg_hits_rect(ax, ay, bx, by, rx, ry, rw, rh):
        rx += 1.0
        ry += 1.0
        rw -= 2.0
        rh -= 2.0
        if rw <= 0 or rh <= 0:
            return False
        if (rx < ax < rx + rw and ry < ay < ry + rh) or (rx < bx < rx + rw and ry < by < ry + rh):
            return True
        dx, dy = bx - ax, by - ay
        u1, u2 = 0.0, 1.0
        for pi, qi in zip([-dx, dx, -dy, dy], [ax - rx, rx + rw - ax, ay - ry, ry + rh - ay]):
            if pi == 0:
                if qi < 0:
                    return False
            else:
                t = qi / pi
                if pi < 0:
                    u1 = max(u1, t)
                else:
                    u2 = min(u2, t)
        return u1 <= u2

    for e in data["edges"]:
        a, b = nodes[e["source_id"]], nodes[e["target_id"]]
        for bld in buildings:
            assert not seg_hits_rect(
                a["x_px"], a["y_px"], b["x_px"], b["y_px"],
                bld["x_px"], bld["y_px"], bld["width_px"], bld["height_px"],
            ), f"Edge {e['edge_code']} ({e['source_id']}-{e['target_id']}) intersects {bld['id']}"


def test_visitor_navigation_dijkstra_vs_astar_and_alternatives(client):
    dijk = client.post(
        "/api/navigation/route",
        json={"source_id": "S2W", "destination_id": "D", "algo": "dijkstra", "weight_mode": "distance"},
    )
    astar = client.post(
        "/api/navigation/route",
        json={"source_id": "S2W", "destination_id": "D", "algo": "astar", "weight_mode": "distance"},
    )
    assert dijk.status_code == 200 and astar.status_code == 200
    dj = dijk.json()
    as_ = astar.json()
    assert dj["found"] is True and as_["found"] is True
    assert len(dj["routes"]) >= 2
    # Both must find identical shortest physical distance
    assert dj["routes"][0]["distance_m"] == as_["routes"][0]["distance_m"]
    # Routes must have distinct paths
    paths = [",".join(rt["path"]) for rt in dj["routes"]]
    assert len(paths) == len(set(paths))


def test_rbac_security_and_admin_closures(client):
    # Visitor cannot access user dashboard, dsa-trace, or admin endpoints
    assert client.get("/api/user/dashboard").status_code == 401
    assert client.get("/api/admin/monitoring").status_code == 401
    assert client.post("/api/navigation/dsa-trace", json={"source_id": "MG", "destination_id": "AUD"}).status_code == 401

    # Student cannot access admin or self-register as admin
    reg_admin = client.post(
        "/api/auth/register",
        json={
            "username": "rogue", "email": "rogue@pu.in", "full_name": "Rogue",
            "password": "Password123", "role": "admin",
        },
    )
    assert reg_admin.status_code == 403

    stu_auth = _login(client, "student", "Student@123", "student")
    stu_hdr = {"Authorization": f"Bearer {stu_auth['access_token']}"}
    assert client.get("/api/user/dashboard", headers=stu_hdr).status_code == 200
    assert client.get("/api/admin/monitoring", headers=stu_hdr).status_code == 403
    assert client.post("/api/admin/nodes", headers=stu_hdr, json={"id": "X", "x_px": 100, "y_px": 100}).status_code == 403

    # Faculty can access dashboard, not admin
    fac_auth = _login(client, "faculty", "Faculty@123", "faculty")
    fac_hdr = {"Authorization": f"Bearer {fac_auth['access_token']}"}
    assert client.get("/api/user/dashboard", headers=fac_hdr).status_code == 200
    assert client.get("/api/admin/users", headers=fac_hdr).status_code == 403

    # Admin can run DSA trace, report damaged road, and trigger automatic avoidance
    adm_auth = _login(client, "admin", "Admin@123", "admin")
    adm_hdr = {"Authorization": f"Bearer {adm_auth['access_token']}"}
    trace = client.post(
        "/api/navigation/dsa-trace",
        headers=adm_hdr,
        json={"source_id": "MG", "destination_id": "AUD", "algo": "dijkstra"},
    )
    assert trace.status_code == 200
    assert len(trace.json()["result"]["trace_steps"]) > 0

    before = client.post("/api/navigation/route", json={"source_id": "MG", "destination_id": "AUD"}).json()
    first_edge_id = before["routes"][0]["edge_ids"][0]

    dmg = client.post(
        "/api/admin/damage-reports",
        headers=adm_hdr,
        json={
            "edge_id": first_edge_id,
            "severity": "severe",
            "status": "under_repair",
            "description": "Pavement resurfacing in progress",
            "expected_reopen_date": "2026-12-20",
            "restrict_access": True,
        },
    )
    assert dmg.status_code == 201
    report_id = dmg.json()["report_id"]

    after = client.post("/api/navigation/route", json={"source_id": "MG", "destination_id": "AUD"}).json()
    assert after["found"] is True
    for rt in after["routes"]:
        assert first_edge_id not in rt["edge_ids"]

    # Repair and reopen
    rep = client.put(
        f"/api/admin/damage-reports/{report_id}",
        headers=adm_hdr,
        json={"status": "repaired", "reopen_pathway": True},
    )
    assert rep.status_code == 200

    mon = client.get("/api/admin/monitoring", headers=adm_hdr)
    assert mon.status_code == 200
    assert mon.json()["closed_pathways"] == 0


def test_multilingual_chatbot_all_6_languages_and_unknown(client):
    prompts = {
        "en": "How can I reach D Block from Student 2-Wheeler Parking?",
        "kn": "ನನ್ನನ್ನು ಡಿ ಬ್ಲಾಕ್‌ಗೆ ಕರೆದುಕೊಂಡು ಹೋಗಿ.",
        "hi": "मुझे डी ब्लॉक तक ले चलिए।",
        "ta": "என்னை D பிளாக்கிற்கு அழைத்துச் செல்லுங்கள்.",
        "te": "నన్ను D బ్లాక్‌కు తీసుకెళ్లండి.",
        "ml": "എന്നെ D ബ്ലോക്കിലേക്ക് കൊണ്ടുപോകൂ.",
    }
    for lang, q in prompts.items():
        r = client.post("/api/chatbot/ask", json={"query": q, "language": lang, "current_source": "MG"})
        assert r.status_code == 200
        d = r.json()
        assert d["was_answered"] is True
        assert d["intent"] == "navigation"
        assert d["navigation"]["found"] is True
        assert d["navigation"]["destination_id"] == "D"
        if lang == "en":
            assert d["navigation"]["source_id"] == "S2W"

    # Unknown / out-of-scope query must not invent answers and must log to unanswered_queries
    unk = client.post("/api/chatbot/ask", json={"query": "What is the syllabus for Quantum Astrophysics at Mars campus?", "language": "en"})
    assert unk.status_code == 200
    assert unk.json()["was_answered"] is False


def test_indoor_navigation(client):
    # Unauthenticated visitors must not enter classroom, block, or auditorium interiors
    for bld, src_id, dst_id in [("D", "ENT", "D-305"), ("F", "F-003", "ENT"), ("AUD", "ENT", "AUD-001")]:
        unauth = client.post("/api/navigation/indoor", json={"building_id": bld, "from_id": src_id, "to_id": dst_id, "mode": "auto"})
        assert unauth.status_code == 401

    # Authenticated Student, Faculty, and Admin retain full indoor navigation (including F-003 & L-103)
    for uname, pwd, role in [("student", "Student@123", "student"), ("faculty", "Faculty@123", "faculty"), ("admin", "Admin@123", "admin")]:
        auth = _login(client, uname, pwd, role)
        hdr = {"Authorization": f"Bearer {auth['access_token']}"}
        r = client.post("/api/navigation/indoor", headers=hdr, json={"building_id": "D", "from_id": "ENT", "to_id": "D-305", "mode": "auto"})
        assert r.status_code == 200
        d = r.json()
        assert d["building"]["has_lift"] is True
        assert d["route"]["dist_m"] > 0
        assert d["comparison"]["stairs"] is not None
        assert d["comparison"]["lift"] is not None

        rf = client.post("/api/navigation/indoor", headers=hdr, json={"building_id": "F", "from_id": "F-003", "to_id": "ENT", "mode": "auto"})
        assert rf.status_code == 200
        fd = rf.json()
        assert fd["building"]["id"] == "F"
        f003 = next((rm for rm in fd["building"]["rooms"] if rm["id"] == "F-003"), None)
        assert f003 is not None
        assert f003["name"] == "Seminar Hall 2"
        assert f003["floor"] == 0
        assert f003["type"] == "hall"
        assert fd["route"]["dist_m"] > 0
        assert fd["route"]["from_id"] == "F-003"
        assert fd["route"]["to_id"] == "ENT"

        rl = client.post("/api/navigation/indoor", headers=hdr, json={"building_id": "L", "from_id": "L-103", "to_id": "ENT", "mode": "auto"})
        assert rl.status_code == 200
        ld = rl.json()
        assert ld["building"]["id"] == "L"
        assert ld["route"]["dist_m"] > 0


def test_visitor_outdoor_chatbot_and_role_english_lock(client):
    # Visitor asking for an indoor room must get an outdoor route to the building entrance, never open_indoor
    for lang in ("en", "kn", "hi", "ta", "te", "ml"):
        vis = client.post("/api/chatbot/ask", json={"query": "Take me to D-305", "language": lang, "current_source": "MG"})
        assert vis.status_code == 200
        vd = vis.json()
        assert vd["was_answered"] is True
        assert vd["language"] == lang
        assert vd["translation_validation"]["valid"] is True
        assert vd["action"] and vd["action"]["type"] == "navigate"
        assert vd["action"]["destination_id"] == "D"
        assert vd["navigation"] and vd["navigation"]["found"] is True

    # Visitor without explicit current_source defaults to F-003 (resolved outdoors to F Block) & routes cleanly
    vis_d = client.post("/api/chatbot/ask", json={"query": "Take me to D-305", "language": "en"})
    assert vis_d.status_code == 200
    vdd = vis_d.json()
    assert vdd["action"] and vdd["action"]["type"] == "navigate"
    assert vdd["action"]["source_id"] == "F"
    assert vdd["action"]["destination_id"] == "D"

    # Visitor asking about F-003 while already at F-003 gets outdoor-only notice, never indoor modal
    vis_f = client.post("/api/chatbot/ask", json={"query": "Take me to F-003", "language": "en"})
    assert vis_f.status_code == 200
    vfd = vis_f.json()
    assert vfd["was_answered"] is True
    assert vfd["action"] is None

    # Visitor asking current location recognizes F Block - Seminar Hall 2 across all 6 languages
    for lang in ("en", "kn", "hi", "ta", "te", "ml"):
        loc_r = client.post("/api/chatbot/ask", json={"query": "Where am I?", "language": lang})
        assert loc_r.status_code == 200
        ld = loc_r.json()
        assert ld["was_answered"] is True
        assert ld["intent"] == "current_location"
        assert ld["language"] == lang
        assert ld["translation_validation"]["valid"] is True
        assert ld["action"] is None

    # Visitor outdoor route API accepts logical source_id="F-003" and resolves to outdoor node "F"
    vis_rt = client.post("/api/navigation/route", json={"source_id": "F-003", "destination_id": "LIB", "language": "en"})
    assert vis_rt.status_code == 200
    vrd = vis_rt.json()
    assert vrd["found"] is True
    assert vrd["source_id"] == "F"
    assert vrd["destination_id"] == "LIB"
    assert len(vrd["routes"]) >= 1

    # Student and Faculty chatbot and route voices are forced English-only even if non-English is requested,
    # and default authenticated live origin is F Block (Seminar Hall 2)
    for uname, pwd, role in [("student", "Student@123", "student"), ("faculty", "Faculty@123", "faculty")]:
        auth = _login(client, uname, pwd, role)
        hdr = {"Authorization": f"Bearer {auth['access_token']}"}
        bot_res = client.post("/api/chatbot/ask", headers=hdr, json={"query": "Where is the library?", "language": "kn", "current_source": "MG"})
        assert bot_res.status_code == 200
        bd = bot_res.json()
        assert bd["language"] == "en"
        assert bd["translation_validation"]["valid"] is True

        room_res = client.post("/api/chatbot/ask", headers=hdr, json={"query": "Take me to D-305", "language": "hi", "current_source": "MG"})
        assert room_res.status_code == 200
        rd = room_res.json()
        assert rd["language"] == "en"
        assert rd["action"] and rd["action"]["type"] == "open_indoor"

        live_res = client.post("/api/chatbot/ask", headers=hdr, json={"query": "How to reach Library?", "language": "en"})
        assert live_res.status_code == 200
        lvd = live_res.json()
        assert lvd["action"] and lvd["action"]["source_id"] == "F"
        assert lvd["action"]["destination_id"] == "LIB"

        sh2_res = client.post("/api/chatbot/ask", headers=hdr, json={"query": "directions from Seminar Hall 2 to Library", "language": "en"})
        assert sh2_res.status_code == 200
        sd = sh2_res.json()
        assert sd["action"] and sd["action"]["source_id"] == "F"
        assert sd["action"]["destination_id"] == "LIB"

        rt_res = client.post("/api/navigation/route", headers=hdr, json={"source_id": "MG", "destination_id": "D", "language": "kn"})
        assert rt_res.status_code == 200
        assert "meters" in rt_res.json()["routes"][0]["directions"][0]["speech_text"].lower() or "min" in rt_res.json()["routes"][0]["formatted_time"].lower()
