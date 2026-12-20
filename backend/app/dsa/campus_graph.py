"""Centralized DSA Campus Graph Engine: Adjacency List, Dijkstra, A*, 3-Route Generation & Trace."""

import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Set, Tuple

from .min_heap import MinHeap
from ..ml.walking_predictor import WalkingTimePredictor

METERS_PER_PIXEL = 1.2
MAX_OPTIMISTIC_SPEED_MPS = 1.65  # Admissible upper bound so A* heuristic never overestimates


@dataclass
class GraphNode:
    id: str
    node_num: int
    name: Optional[str]
    category: str
    x_px: float
    y_px: float
    is_accessible: bool
    is_restricted: bool


@dataclass
class GraphEdge:
    id: int
    edge_code: str
    source_id: str
    target_id: str
    distance_m: int
    pathway_type: str  # 'ave' | 'r' | 'f'
    road_name: str
    is_one_way: bool
    is_accessible: bool
    is_closed: bool
    maintenance_status: str

    @property
    def is_traversable(self) -> bool:
        return (
            not self.is_closed
            and self.is_accessible
            and self.maintenance_status == "open"
        )


class CampusGraphEngine:
    def __init__(self, nodes: List[GraphNode], edges: List[GraphEdge], ml_predictor: WalkingTimePredictor) -> None:
        self.nodes: Dict[str, GraphNode] = {n.id: n for n in nodes}
        self.edges: List[GraphEdge] = edges
        self.edge_by_id: Dict[int, GraphEdge] = {e.id: e for e in edges}
        self.ml = ml_predictor
        self.adj: Dict[str, List[Tuple[str, int]]] = {n.id: [] for n in nodes}
        for e in edges:
            if e.source_id in self.adj and e.target_id in self.adj:
                self.adj[e.source_id].append((e.target_id, e.id))
                if not e.is_one_way:
                    self.adj[e.target_id].append((e.source_id, e.id))

    def name_of(self, node_id: str) -> str:
        n = self.nodes.get(node_id)
        if not n:
            return node_id
        return n.name or node_id

    def edge_weight(self, edge: GraphEdge, ctx: dict) -> float:
        if ctx.get("weight_mode") == "time":
            return self.ml.predict_edge_seconds(
                distance_m=edge.distance_m,
                pathway_type=edge.pathway_type,
                congestion=float(ctx.get("congestion", 0)),
                weather=ctx.get("weather", "clear"),
                time_slot=ctx.get("time_slot", "offpeak"),
            )
        return float(edge.distance_m)

    def _heuristic(self, u: str, dst: str, algo: str, weight_mode: str) -> float:
        if algo != "astar":
            return 0.0
        nu, nd = self.nodes[u], self.nodes[dst]
        straight_m = math.hypot(nu.x_px - nd.x_px, nu.y_px - nd.y_px) * METERS_PER_PIXEL
        return straight_m / MAX_OPTIMISTIC_SPEED_MPS if weight_mode == "time" else straight_m

    def shortest_path(
        self,
        src: str,
        dst: str,
        ctx: dict,
        banned_edge_ids: Optional[Set[int]] = None,
        capture_trace: bool = False,
    ) -> Optional[dict]:
        if src not in self.nodes or dst not in self.nodes:
            return None
        if self.nodes[src].is_restricted or self.nodes[dst].is_restricted:
            return None

        algo = ctx.get("algo", "dijkstra")
        weight_mode = ctx.get("weight_mode", "distance")

        dist: Dict[str, float] = {k: math.inf for k in self.nodes}
        prev: Dict[str, Tuple[str, int]] = {}
        visited: Set[str] = set()
        visited_order: List[str] = []
        relaxations = 0
        trace_steps: List[dict] = []

        dist[src] = 0.0
        pq: MinHeap[str] = MinHeap()
        pq.push(src, self._heuristic(src, dst, algo, weight_mode))

        while pq.size > 0:
            popped = pq.pop()
            if popped is None:
                break
            f_val, u = popped
            if u in visited:
                continue
            visited.add(u)
            visited_order.append(u)

            step_relaxed: List[dict] = []
            if u == dst:
                if capture_trace:
                    trace_steps.append(
                        {
                            "step": len(visited_order),
                            "current_node": u,
                            "current_name": self.name_of(u),
                            "g_cost": round(dist[u], 2),
                            "f_score": round(f_val, 2),
                            "relaxed_neighbors": [],
                            "heap_snapshot": pq.snapshot(10),
                            "visited_count": len(visited),
                            "unvisited_count": len(self.nodes) - len(visited),
                            "reached_destination": True,
                        }
                    )
                break

            for to, edge_id in self.adj[u]:
                edge = self.edge_by_id[edge_id]
                if not edge.is_traversable:
                    continue
                if self.nodes[to].is_restricted and to != dst:
                    continue
                if banned_edge_ids and edge_id in banned_edge_ids:
                    continue

                w = self.edge_weight(edge, ctx)
                nd = dist[u] + w
                if nd < dist[to]:
                    dist[to] = nd
                    prev[to] = (u, edge_id)
                    relaxations += 1
                    h = self._heuristic(to, dst, algo, weight_mode)
                    pq.push(to, nd + h)
                    if capture_trace:
                        step_relaxed.append(
                            {
                                "to": to,
                                "to_name": self.name_of(to),
                                "edge_code": edge.edge_code,
                                "edge_weight": round(w, 2),
                                "new_g_cost": round(nd, 2),
                                "heuristic": round(h, 2),
                            }
                        )

            if capture_trace:
                trace_steps.append(
                    {
                        "step": len(visited_order),
                        "current_node": u,
                        "current_name": self.name_of(u),
                        "g_cost": round(dist[u], 2),
                        "f_score": round(f_val, 2),
                        "relaxed_neighbors": step_relaxed,
                        "heap_snapshot": pq.snapshot(10),
                        "visited_count": len(visited),
                        "unvisited_count": len(self.nodes) - len(visited),
                        "reached_destination": False,
                    }
                )

        if math.isinf(dist[dst]):
            return None

        path = [dst]
        edge_ids: List[int] = []
        cur = dst
        while cur != src:
            parent, eid = prev[cur]
            edge_ids.append(eid)
            path.append(parent)
            cur = parent
        path.reverse()
        edge_ids.reverse()

        distance_m = 0
        time_sec = 0.0
        for eid in edge_ids:
            e = self.edge_by_id[eid]
            distance_m += e.distance_m
            time_sec += self.ml.predict_edge_seconds(
                distance_m=e.distance_m,
                pathway_type=e.pathway_type,
                congestion=float(ctx.get("congestion", 0)),
                weather=ctx.get("weather", "clear"),
                time_slot=ctx.get("time_slot", "offpeak"),
            )

        steps = self.get_directions(path, edge_ids, ctx)
        turns_count = sum(1 for s in steps if s["turn"] not in ("start", "straight"))

        out = {
            "path": path,
            "edge_ids": edge_ids,
            "edge_codes": [self.edge_by_id[eid].edge_code for eid in edge_ids],
            "cost": round(dist[dst], 2),
            "distance_m": int(round(distance_m)),
            "time_sec": round(time_sec, 1),
            "footsteps": int(round(distance_m / 0.75)),
            "turns_count": turns_count,
            "visited_order": visited_order,
            "visited_count": len(visited_order),
            "unvisited_nodes": [k for k in self.nodes if k not in visited],
            "relaxations": relaxations,
            "directions": steps,
        }
        if capture_trace:
            out["trace_steps"] = trace_steps
        return out

    def find_three_routes(self, src: str, dst: str, ctx: dict) -> List[dict]:
        """Compute Shortest Distance, Fastest Route, and genuinely distinct Alternative Routes."""
        algo = ctx.get("algo", "dijkstra")
        weight_mode = ctx.get("weight_mode", "distance")

        # 1. Shortest Distance route
        ctx_dist = {**ctx, "weight_mode": "distance"}
        shortest = self.shortest_path(src, dst, ctx_dist)
        if not shortest:
            return []

        # 2. Fastest Route (AI walking time)
        ctx_time = {**ctx, "weight_mode": "time"}
        fastest = self.shortest_path(src, dst, ctx_time)

        # Primary route aligns with user's weight_mode selection
        primary = fastest if (weight_mode == "time" and fastest) else shortest

        # Generate distinct candidate detours by banning edges & contiguous road segments
        candidates: List[dict] = []
        seen_paths: Set[str] = {",".join(primary["path"])}

        def try_ban(eids: List[int]) -> None:
            r = self.shortest_path(src, dst, ctx, banned_edge_ids=set(eids))
            if r:
                key = ",".join(r["path"])
                if key not in seen_paths:
                    seen_paths.add(key)
                    candidates.append(r)

        for eid in primary["edge_ids"]:
            try_ban([eid])

        # Contiguous road segments for macro-corridor diversity
        eids = primary["edge_ids"]
        i = 0
        while i < len(eids):
            j = i
            r_name = self.edge_by_id[eids[i]].road_name
            while j + 1 < len(eids) and self.edge_by_id[eids[j + 1]].road_name == r_name:
                j += 1
            if j > i:
                try_ban(eids[i : j + 1])
            i = j + 1

        def overlap_ratio(a: dict, b: dict) -> float:
            sa = set(a["edge_ids"])
            shared = sum(1 for x in b["edge_ids"] if x in sa)
            return shared / max(len(a["edge_ids"]), len(b["edge_ids"]), 1)

        candidates.sort(key=lambda r: r["cost"])

        results: List[dict] = []

        # Assign explicit semantic roles: Shortest Distance, Fastest Route, Alternative Route
        primary_copy = {**primary}
        if fastest and fastest["path"] != shortest["path"]:
            shortest_copy = {**shortest, "route_type": "shortest", "label": "Shortest Distance"}
            fastest_copy = {**fastest, "route_type": "fastest", "label": "Fastest Route"}
            if weight_mode == "time":
                results = [fastest_copy, shortest_copy]
            else:
                results = [shortest_copy, fastest_copy]
        else:
            primary_copy["route_type"] = "shortest_fastest"
            primary_copy["label"] = "Shortest & Fastest Route"
            results = [primary_copy]

        for threshold in (0.72, 0.999):
            for cand in candidates:
                if len(results) >= 3:
                    break
                if all(
                    o["path"] != cand["path"] and overlap_ratio(o, cand) < threshold
                    for o in results
                ):
                    idx = len(results)
                    rtype = "fastest" if idx == 1 else "alternative"
                    rlabel = "Fastest Alternative" if idx == 1 else "Alternative Route"
                    results.append({**cand, "route_type": rtype, "label": rlabel})

        # Add via summary against best route
        best = results[0]
        for idx, rt in enumerate(results):
            rt["index"] = idx
            rt["algorithm"] = algo
            rt["via_summary"] = (
                "Optimal baseline corridor"
                if idx == 0
                else self.via_summary(rt, best)
            )
        return results

    def _turn_type(self, a: str, b: str, c: str) -> str:
        na, nb, nc = self.nodes[a], self.nodes[b], self.nodes[c]
        v1 = (nb.x_px - na.x_px, nb.y_px - na.y_px)
        v2 = (nc.x_px - nb.x_px, nc.y_px - nb.y_px)
        cross = v1[0] * v2[1] - v1[1] * v2[0]
        dot = v1[0] * v2[0] + v1[1] * v2[1]
        ang = math.degrees(math.atan2(cross, dot))
        mag = abs(ang)
        if mag < 20:
            return "straight"
        if mag > 150:
            return "uturn"
        if mag < 55:
            return "slightR" if ang > 0 else "slightL"
        return "right" if ang > 0 else "left"

    def get_directions(self, path: List[str], edge_ids: List[int], ctx: dict) -> List[dict]:
        steps: List[dict] = []
        grp: Optional[dict] = None
        for idx, eid in enumerate(edge_ids):
            e = self.edge_by_id[eid]
            a = path[idx]
            b = path[idx + 1]
            turn = "start" if idx == 0 else self._turn_type(path[idx - 1], a, b)
            is_sharp = turn in ("left", "right", "uturn")
            if grp is None or grp["road"] != e.road_name or is_sharp:
                grp = {
                    "road": e.road_name,
                    "pathway_type": e.pathway_type,
                    "distance_m": 0,
                    "time_sec": 0.0,
                    "from_id": a,
                    "from_name": self.name_of(a),
                    "to_id": b,
                    "to_name": self.name_of(b),
                    "turn": turn,
                    "passes": [],
                }
                steps.append(grp)
            grp["distance_m"] += e.distance_m
            grp["time_sec"] = round(
                grp["time_sec"]
                + self.ml.predict_edge_seconds(
                    distance_m=e.distance_m,
                    pathway_type=e.pathway_type,
                    congestion=float(ctx.get("congestion", 0)),
                    weather=ctx.get("weather", "clear"),
                    time_slot=ctx.get("time_slot", "offpeak"),
                ),
                1,
            )
            grp["to_id"] = b
            grp["to_name"] = self.name_of(b)
            if idx < len(edge_ids) - 1 and self.nodes[b].name:
                grp["passes"].append(self.name_of(b))
        return steps

    def via_summary(self, route: dict, best: dict) -> str:
        best_nodes = set(best["path"])
        landmarks = [
            self.name_of(k)
            for k in route["path"]
            if self.nodes[k].name and k not in best_nodes
        ]
        if landmarks:
            return "via " + ", ".join(landmarks[:3])
        best_roads = {self.edge_by_id[eid].road_name for eid in best["edge_ids"]}
        roads = []
        for eid in route["edge_ids"]:
            rn = self.edge_by_id[eid].road_name
            if rn not in best_roads and rn not in roads:
                roads.append(rn)
        return ("along " + ", ".join(roads[:2])) if roads else "alternate campus link"

    def adjacency_list_payload(self) -> List[dict]:
        rows = []
        for nid, node in self.nodes.items():
            neighbors = []
            for to_id, eid in self.adj[nid]:
                e = self.edge_by_id[eid]
                neighbors.append(
                    {
                        "to_id": to_id,
                        "to_name": self.name_of(to_id),
                        "edge_id": e.id,
                        "edge_code": e.edge_code,
                        "distance_m": e.distance_m,
                        "pathway_type": e.pathway_type,
                        "is_closed": not e.is_traversable,
                        "maintenance_status": e.maintenance_status,
                    }
                )
            rows.append(
                {
                    "id": nid,
                    "node_num": node.node_num,
                    "name": self.name_of(nid),
                    "is_named": bool(node.name),
                    "neighbors": neighbors,
                }
            )
        return rows
