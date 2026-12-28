"""Indoor DSA Navigation Model: per-block floor plans, corridors, stairs, lifts + Dijkstra."""

from dataclasses import dataclass
from typing import Dict, List, Optional

from .min_heap import MinHeap

INDOOR_CFG = {
    "FH": 3.2,
    "corrW": 2.4,
    "roomW": 4.4,
    "roomD": 5.4,
    "coreW": 4.4,
    "coreE": 3.2,
    "LIFT_MIN_FLOORS": 4,
    "walkSpeed": 1.3,
    "stairUpSec": 15.0,
    "stairDownSec": 12.0,
    "stairDist": 9.5,
    "liftWaitSec": 9.0,
    "liftPerFloorSec": 3.2,
    "liftExitSec": 1.5,
    "stairLaneA": 3.3,
    "stairLaneB": 1.1,
}

FLOOR_NAMES = [
    "Ground Floor", "1st Floor", "2nd Floor", "3rd Floor",
    "4th Floor", "5th Floor", "6th Floor", "7th Floor",
]


def floor_label(f: int) -> str:
    return FLOOR_NAMES[f] if 0 <= f < len(FLOOR_NAMES) else f"{f}th Floor"


GROUND_SPECIAL = {
    "F": ["Department Office", "Faculty Room", "Seminar Hall 2", "Reading Room", "Student Help Desk", "Meeting Room", "Lab Store", "Notice Room"],
    "ADM": ["Admission Enquiry Desk", "Counselling Room", "Document Verification", "Cashier / Fee Desk", "Director of Admissions", "Waiting Lounge"],
    "REG": ["Registrar's Cabin", "Examination Section", "Records Room", "Certificates Counter", "Deputy Registrar", "Student Help Desk"],
    "HR": ["HR Reception", "HR Manager Cabin", "Payroll Section", "Recruitment Cell", "Admin Office", "Conference Room"],
    "FEE": ["Fee Counter 1", "Fee Counter 2", "Accounts Office", "Scholarship Desk", "Finance Head", "Receipts Room"],
    "COE": ["Controller of Exams", "Exam Cell", "Result Processing", "Question Paper Vault", "Revaluation Desk", "Exam Records"],
    "DSA": ["Dean Student Affairs", "Student Clubs Office", "Counselling Cell", "Events Desk", "Mentoring Room", "Notice Room"],
    "MBA": ["School of Management Office", "Dean Cabin", "Placement Cell", "Case Study Room", "Seminar Hall", "Faculty Lounge"],
    "AUD": ["Green Room", "Stage Entrance", "Box Office", "AV Control Room", "VIP Lounge", "Backstage Store"],
    "HM": ["Mess Hall", "Kitchen", "Store Room", "Warden Office", "Billing Counter", "Serving Area"],
}
GENERIC_GROUND = [
    "Department Office", "Faculty Room", "Seminar Room", "Reading Room",
    "Student Help Desk", "Meeting Room", "Lab Store", "Notice Room",
]


class IndoorBuildingEngine:
    def __init__(self, bid: str, name: str, fp_w: float, fp_h: float, floors: int) -> None:
        self.id = bid
        self.name = name
        self.floors = floors
        self.has_lift = floors >= INDOOR_CFG["LIFT_MIN_FLOORS"]
        self.n = max(3, min(7, round(max(fp_w, fp_h) / 11.0)))
        C = INDOOR_CFG
        self.Lx = C["coreW"] + self.n * C["roomW"] + C["coreE"]
        self.D = C["corrW"] + 2 * C["roomD"]
        self.x0 = -self.Lx / 2.0
        self.rooms_start = self.x0 + C["coreW"]
        self.rooms_end = self.rooms_start + self.n * C["roomW"]
        self.xe = self.Lx / 2.0
        self.entrance_slot = self.n // 2

        self.stair_x = self.x0 + C["stairLaneA"]
        self.stair_z = -0.8
        self.lift_x = self.rooms_end + C["coreE"] / 2.0
        self.lift_zc = -2.55

        self.rooms: List[dict] = []
        self.room_by_id: Dict[str, dict] = {}
        self.nodes: Dict[str, dict] = {}
        self.adj: Dict[str, List[dict]] = {}
        self._build_rooms()
        self._build_graph()

    def _room_info(self, f: int, k: int) -> tuple[str, str]:
        if f == 0:
            names = GROUND_SPECIAL.get(self.id, GENERIC_GROUND)
            nm = names[(k - 1) % len(names)]
            if any(w in nm.lower() for w in ("hall", "auditorium", "mess", "serving")):
                rtype = "hall"
            elif any(w in nm.lower() for w in ("lab", "store", "vault", "kitchen")):
                rtype = "lab"
            else:
                rtype = "office"
            return nm, rtype
        if k % 7 == 0:
            return "Faculty Cabin", "office"
        if k % 5 == 0:
            return "Computer Lab", "lab"
        return "Classroom", "classroom"

    def _build_rooms(self) -> None:
        C = INDOOR_CFG
        for f in range(self.floors):
            for i in range(self.n):
                for side in ("N", "S"):
                    k = i * 2 + (1 if side == "N" else 2)
                    xc = self.rooms_start + (i + 0.5) * C["roomW"]
                    sgn = -1 if side == "N" else 1
                    is_ent = f == 0 and side == "S" and i == self.entrance_slot
                    rname, rtype = ("Main Entrance Lobby", "entrance") if is_ent else self._room_info(f, k)
                    rid = f"{self.id}-ENT" if is_ent else f"{self.id}-{f}{k:02d}"
                    room = {
                        "id": rid,
                        "floor": f,
                        "slot": i,
                        "side": side,
                        "k": k,
                        "name": rname,
                        "type": rtype,
                        "is_entrance": is_ent,
                        "x": xc,
                        "node_z": sgn * (C["corrW"] / 2.0 + 1.5),
                        "label": rname if is_ent else f"{rname} {rid}",
                    }
                    self.rooms.append(room)
                    self.room_by_id[rid] = room

            for x_mid, wname, code in [
                ((self.x0 + self.rooms_start) / 2.0, "Washroom (Gents)", "WM"),
                ((self.rooms_end + self.xe) / 2.0, "Washroom (Ladies)", "WL"),
            ]:
                rid = f"{self.id}-{f}{code}"
                room = {
                    "id": rid,
                    "floor": f,
                    "slot": -1,
                    "side": "S",
                    "k": 0,
                    "name": wname,
                    "type": "service",
                    "is_entrance": False,
                    "x": x_mid,
                    "node_z": C["corrW"] / 2.0 + 1.5,
                    "label": f"{wname} {rid}",
                }
                self.rooms.append(room)
                self.room_by_id[rid] = room

    def _add_node(self, nid: str, x: float, z: float, f: int, kind: str) -> None:
        self.nodes[nid] = {"id": nid, "x": x, "z": z, "f": f, "kind": kind}
        self.adj[nid] = []

    def _edge(self, a: str, b: str, kind: str, dist: float, cost: float, bidir: bool = True, cost_back: Optional[float] = None) -> None:
        self.adj[a].append({"to": b, "kind": kind, "dist": dist, "cost": cost})
        if bidir:
            self.adj[b].append({"to": a, "kind": kind, "dist": dist, "cost": cost if cost_back is None else cost_back})

    def _walk(self, a: str, b: str) -> None:
        na, nb = self.nodes[a], self.nodes[b]
        d = ((na["x"] - nb["x"]) ** 2 + (na["z"] - nb["z"]) ** 2) ** 0.5
        self._edge(a, b, "walk", d, d / INDOOR_CFG["walkSpeed"])

    def _build_graph(self) -> None:
        C = INDOOR_CFG
        xm = self.rooms_start + (self.entrance_slot + 0.5) * C["roomW"]
        self._add_node("ENT", xm, self.D / 2.0 + 1.0, 0, "entrance")
        self._add_node("ED", xm, self.D / 2.0 - 0.5, 0, "door")

        for f in range(self.floors):
            self._add_node(f"SW{f}", self.stair_x, self.stair_z, f, "stair")
            for i in range(self.n):
                self._add_node(f"C{f}_{i}", self.rooms_start + (i + 0.5) * C["roomW"], 0.0, f, "corr")
            if self.has_lift:
                self._add_node(f"LB{f}", self.lift_x, -0.45, f, "lobby")
                self._add_node(f"LC{f}", self.lift_x, self.lift_zc, f, "cabin")

        for r in self.rooms:
            self._add_node(f"R:{r['id']}", r["x"], r["node_z"], r["floor"], "room")

        for f in range(self.floors):
            self._walk(f"SW{f}", f"C{f}_0")
            for i in range(self.n - 1):
                self._walk(f"C{f}_{i}", f"C{f}_{i + 1}")
            if self.has_lift:
                self._walk(f"C{f}_{self.n - 1}", f"LB{f}")

        for r in self.rooms:
            f = r["floor"]
            if r["slot"] >= 0:
                cn = f"C{f}_{r['slot']}"
            elif r["x"] < self.rooms_start:
                cn = f"SW{f}"
            else:
                cn = f"LB{f}" if self.has_lift else f"C{f}_{self.n - 1}"
            self._walk(cn, f"R:{r['id']}")

        self._walk("ENT", "ED")
        self._walk("ED", f"C0_{self.entrance_slot}")

        for f in range(self.floors - 1):
            self._edge(
                f"SW{f}", f"SW{f + 1}", "stairs",
                C["stairDist"], C["stairUpSec"], True, C["stairDownSec"],
            )
            if self.has_lift:
                self._edge(f"LC{f}", f"LC{f + 1}", "lift", C["FH"], C["liftPerFloorSec"])

        if self.has_lift:
            for f in range(self.floors):
                self._edge(f"LB{f}", f"LC{f}", "lift", 1.8, C["liftWaitSec"], False)
                self._edge(f"LC{f}", f"LB{f}", "lift", 1.8, C["liftExitSec"], False)

    def node_of(self, room_or_ent: str) -> str:
        return "ENT" if room_or_ent == "ENT" else f"R:{room_or_ent}"

    def route(self, from_id: str, to_id: str, mode: str = "auto") -> Optional[dict]:
        if mode == "lift" and not self.has_lift:
            return None
        src, dst = self.node_of(from_id), self.node_of(to_id)
        if src not in self.nodes or dst not in self.nodes:
            return None
        ban = "lift" if mode == "stairs" else ("stairs" if mode == "lift" else None)

        dist = {k: float("inf") for k in self.nodes}
        prev = {}
        dist[src] = 0.0
        pq: MinHeap[str] = MinHeap()
        pq.push(src, 0.0)
        done = set()
        visited = 0

        while pq.size > 0:
            popped = pq.pop()
            if not popped:
                break
            _, u = popped
            if u in done:
                continue
            done.add(u)
            visited += 1
            if u == dst:
                break
            for e in self.adj[u]:
                if e["kind"] == ban:
                    continue
                nd = dist[u] + e["cost"]
                if nd < dist[e["to"]]:
                    dist[e["to"]] = nd
                    prev[e["to"]] = (u, e)
                    pq.push(e["to"], nd)

        if dist[dst] == float("inf"):
            return None

        nodes = [dst]
        edges = []
        cur = dst
        while cur != src:
            u, e = prev[cur]
            edges.append({"from": u, "to": cur, "kind": e["kind"], "dist": e["dist"], "cost": e["cost"]})
            nodes.append(u)
            cur = u
        nodes.reverse()
        edges.reverse()

        uses_lift = any(e["kind"] == "lift" for e in edges)
        uses_stairs = any(e["kind"] == "stairs" for e in edges)
        return {
            "building_id": self.id,
            "mode": "lift" if uses_lift else ("stairs" if uses_stairs else "none"),
            "requested": mode,
            "from_id": from_id,
            "to_id": to_id,
            "nodes": nodes,
            "edges": edges,
            "time_sec": round(dist[dst], 1),
            "dist_m": round(sum(e["dist"] for e in edges), 1),
            "floors_moved": abs(self.nodes[dst]["f"] - self.nodes[src]["f"]),
            "visited": visited,
        }
