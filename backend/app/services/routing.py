"""Shortest-distance car routing over a directed OpenStreetMap road graph."""
import asyncio
import gzip
import heapq
import json
import math
import time
from collections import ChainMap, OrderedDict, defaultdict
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import httpx
from fastapi import HTTPException

from ..core.config import settings

Point = tuple[float, float]
ROAD_TYPES = "motorway|trunk|primary|secondary|tertiary|unclassified|residential|living_street|service|motorway_link|trunk_link|primary_link|secondary_link|tertiary_link"
LOCAL_DATA = Path(__file__).resolve().parents[1] / "data" / "hanoi-roads.json.gz"
CACHE = OrderedDict()
CACHE_LOCK = asyncio.Lock()
LOCAL_LOCK = asyncio.Lock()


def distance(a: Point, b: Point) -> float:
    lat1, lat2 = map(math.radians, (a[0], b[0]))
    dlat = lat2 - lat1
    dlon = math.radians(b[1] - a[1])
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 12_742_000 * math.asin(math.sqrt(min(1, h)))


@dataclass(frozen=True)
class Edge:
    target: int
    length: float
    name: str
    way: int
    road_from: int | None = None
    road_to: int | None = None


@dataclass(frozen=True)
class Segment:
    a: int
    b: int
    forward: Edge | None
    backward: Edge | None


@dataclass(frozen=True)
class Snap:
    segment: int
    fraction: float
    point: Point
    offset: float


def largest_component(segments):
    parent = {}
    size = {}

    def root(node):
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    for segment in segments:
        for node in (segment.a, segment.b):
            if node not in parent:
                parent[node] = node
                size[node] = 1
        a, b = root(segment.a), root(segment.b)
        if a != b:
            if size[a] < size[b]:
                a, b = b, a
            parent[b] = a
            size[a] += size[b]
    if not parent:
        return set()
    main = max(size, key=size.get)
    return {node for node in parent if root(node) == main}


def road_graph(elements):
    points = {e["id"]: (e["lat"], e["lon"]) for e in elements if e["type"] == "node"}
    edges = defaultdict(list)
    segments = []
    for way in (e for e in elements if e["type"] == "way"):
        tags = way.get("tags", {})
        if tags.get("highway") not in ROAD_TYPES.split("|") or tags.get("area") == "yes":
            continue
        if next((tags[key] for key in ("motorcar", "motor_vehicle", "vehicle", "access") if key in tags), "") in {"no", "private", "destination", "customers", "delivery"}:
            continue
        direction = tags.get("oneway:motor_vehicle", tags.get("oneway", ""))
        if not direction and (tags.get("junction") == "roundabout" or tags.get("highway") == "motorway"):
            direction = "yes"
        name = tags.get("name") or tags.get("ref") or "Đường chưa có tên"
        for a, b in zip(way["nodes"], way["nodes"][1:]):
            if a == b or a not in points or b not in points:
                continue
            length = distance(points[a], points[b])
            forward = Edge(b, length, name, way["id"]) if direction != "-1" else None
            backward = Edge(a, length, name, way["id"]) if direction not in {"yes", "1", "true"} else None
            if forward:
                edges[a].append(forward)
            if backward:
                edges[b].append(backward)
            segments.append(Segment(a, b, forward, backward))
    restrictions = defaultdict(list)
    for relation in (e for e in elements if e["type"] == "relation"):
        tags = relation.get("tags", {})
        kind = tags.get("restriction:motorcar") or tags.get("restriction:motor_vehicle") or tags.get("restriction", "")
        if tags.get("type") != "restriction" or not kind.startswith(("no_", "only_")):
            continue
        if {"motorcar", "motor_vehicle", "vehicle"} & set(tags.get("except", "").split(";")):
            continue
        members = relation.get("members", [])
        via = [m["ref"] for m in members if m["role"] == "via" and m["type"] == "node"]
        incoming = [m["ref"] for m in members if m["role"] == "from" and m["type"] == "way"]
        outgoing = [m["ref"] for m in members if m["role"] == "to" and m["type"] == "way"]
        if len(via) == 1 and len(incoming) == 1 and len(outgoing) == 1:
            restrictions[(via[0], incoming[0])].append((kind, outgoing[0]))
    return points, edges, restrictions, segments, largest_component(segments)


def astar(points, edges, restrictions, starts, goals, destination):
    best = {(node, 0, 0): offset for node, offset in starts.items()}
    queue = [(cost + distance(points[state[0]], destination), cost, state) for state, cost in best.items()]
    heapq.heapify(queue)
    previous = {}
    best_goal = None
    goal_cost = math.inf
    while queue:
        estimate, cost, state = heapq.heappop(queue)
        if estimate >= goal_cost:
            break
        node, incoming, previous_node = state
        if cost > best[state]:
            continue
        if node in goals and cost + goals[node] < goal_cost:
            best_goal = state
            goal_cost = cost + goals[node]
        for edge in edges.get(node, ()):
            forbidden = False
            for kind, way in restrictions.get((node, incoming), ()):
                matches = edge.way == way
                if kind in {"no_u_turn", "only_u_turn"} and way == incoming:
                    matches = matches and (edge.road_to if edge.road_to is not None else edge.target) == previous_node
                if (kind.startswith("no_") and matches) or (kind.startswith("only_") and not matches):
                    forbidden = True
                    break
            if forbidden:
                continue
            candidate = cost + edge.length
            next_state = (edge.target, edge.way, edge.road_from if edge.road_from is not None else node)
            if candidate < best.get(next_state, math.inf):
                best[next_state] = candidate
                previous[next_state] = (state, edge)
                heapq.heappush(queue, (candidate + distance(points[edge.target], destination), candidate, next_state))
    if best_goal is not None:
        goal = best_goal[0]
        state = best_goal
        path = []
        while state in previous:
            parent, edge = previous[state]
            path.append((parent[0], edge))
            state = parent
        return state[0], goal, list(reversed(path))
    raise HTTPException(404, "Không tìm được đường ô tô nối hai vị trí trong vùng dữ liệu.")


def nearest_snaps(points, segments, location, main=None, limit=256):
    scale = math.cos(math.radians(location[0]))

    def candidates():
        for index, segment in enumerate(segments):
            if main is not None and segment.a not in main:
                continue
            a, b = points[segment.a], points[segment.b]
            dy, dx = b[0] - a[0], (b[1] - a[1]) * scale
            length_squared = dy * dy + dx * dx
            if not length_squared:
                continue
            y, x = location[0] - a[0], (location[1] - a[1]) * scale
            fraction = max(0.0, min(1.0, (y * dy + x * dx) / length_squared))
            projected = (a[0] + dy * fraction, a[1] + (b[1] - a[1]) * fraction)
            score = (y - dy * fraction) ** 2 + (x - dx * fraction) ** 2
            yield score, index, fraction, projected

    nearest = heapq.nsmallest(limit, candidates())
    snaps = [Snap(index, fraction, point, distance(location, point))
             for _, index, fraction, point in nearest]
    return sorted(snaps, key=lambda snap: snap.offset)


def search_snaps(graph, starts, goals, destination):
    points, edges, restrictions, segments, _ = graph
    extra_points = {}
    extra_edges = {}
    source_costs = {}
    goal_costs = {}
    virtual_starts = []
    virtual_goals = []

    def add_edge(a, b, original, segment, forward):
        start, end = (segment.a, segment.b) if forward else (segment.b, segment.a)
        extra_edges.setdefault(a, list(edges.get(a, ()))).append(
            Edge(b, distance(all_points[a], all_points[b]), original.name, original.way, start, end)
        )

    all_points = ChainMap(extra_points, points)
    next_id = -1
    for is_start, snaps in ((True, starts), (False, goals)):
        costs = source_costs if is_start else goal_costs
        virtual = virtual_starts if is_start else virtual_goals
        for snap in snaps:
            segment = segments[snap.segment]
            if snap.fraction == 0 or snap.fraction == 1:
                node = segment.a if snap.fraction == 0 else segment.b
            else:
                node = next_id
                next_id -= 1
                extra_points[node] = snap.point
                virtual.append((snap, node))
                if segment.forward:
                    if is_start:
                        add_edge(node, segment.b, segment.forward, segment, True)
                    else:
                        add_edge(segment.a, node, segment.forward, segment, True)
                if segment.backward:
                    if is_start:
                        add_edge(node, segment.a, segment.backward, segment, False)
                    else:
                        add_edge(segment.b, node, segment.backward, segment, False)
            costs[node] = min(snap.offset, costs.get(node, math.inf))

    # Two projected points on the same segment can be joined directly in its permitted direction.
    goals_by_segment = defaultdict(list)
    for snap, node in virtual_goals:
        goals_by_segment[snap.segment].append((snap, node))
    for start, a in virtual_starts:
        segment = segments[start.segment]
        for goal, b in goals_by_segment[start.segment]:
            if segment.forward and start.fraction <= goal.fraction:
                add_edge(a, b, segment.forward, segment, True)
            elif segment.backward and start.fraction >= goal.fraction:
                add_edge(a, b, segment.backward, segment, False)

    start, goal, path = astar(all_points, ChainMap(extra_edges, edges), restrictions,
                              source_costs, goal_costs, destination)
    return all_points, start, goal, path


def search_nearby_snaps(graph, starts, goals, origin, destination):
    # Find a usable pair as close as possible before permitting wider access connections.
    max_extra = max(20, min(1000, distance(origin, destination) / 4))
    for extra in sorted({0, min(50, max_extra), min(250, max_extra), max_extra}):
        try:
            return search_snaps(
                graph, [snap for snap in starts if snap.offset <= starts[0].offset + extra],
                [snap for snap in goals if snap.offset <= goals[0].offset + extra], destination,
            )
        except HTTPException:
            continue
    raise HTTPException(404, "Không tìm được đường ô tô nối hai vị trí trong vùng dữ liệu.")


def route_for_graph(graph, origin, destination):
    points, _, _, segments, main = graph
    if not segments:
        raise HTTPException(404, "Không có dữ liệu đường ô tô tại khu vực này.")
    starts = nearest_snaps(points, segments, origin)
    goals = nearest_snaps(points, segments, destination)
    if not starts or not goals:
        raise HTTPException(404, "Không tìm thấy đoạn đường ô tô phù hợp.")

    try:
        route_points, start, goal, path = search_nearby_snaps(graph, starts, goals, origin, destination)
    except HTTPException:
        # A disconnected car park or isolated road can be skipped by projecting onto the main network.
        main_starts = nearest_snaps(points, segments, origin, main, limit=512)
        main_goals = nearest_snaps(points, segments, destination, main, limit=512)
        try:
            route_points, start, goal, path = search_nearby_snaps(graph, main_starts, main_goals, origin, destination)
        except HTTPException:
            route_points, start, goal, path = search_snaps(graph, main_starts, main_goals, destination)

    coordinates = [route_points[start]] + [route_points[edge.target] for _, edge in path]
    steps = []
    for _, edge in path:
        if steps and steps[-1]["name"] == edge.name:
            steps[-1]["distance_m"] += edge.length
        else:
            steps.append({"name": edge.name, "distance_m": edge.length})
    start_offset = distance(origin, route_points[start])
    goal_offset = distance(destination, route_points[goal])
    return {"coordinates": coordinates, "distance_m": sum(edge.length for _, edge in path),
            "origin": origin, "destination": destination, "access_distance_m": start_offset + goal_offset,
            "origin_access_m": start_offset, "destination_access_m": goal_offset, "steps": steps}

@lru_cache(maxsize=1)
def local_graph():
    with gzip.open(LOCAL_DATA, "rt", encoding="utf-8") as source:
        return road_graph(json.load(source)["elements"])


async def find_route(origin: Point, destination: Point):
    # The bundled Hanoi extract includes all seeded stations and nearby roads.
    if LOCAL_DATA.exists() and all(20.83 <= p[0] <= 21.23 and 105.62 <= p[1] <= 106.03 for p in (origin, destination)):
        async with LOCAL_LOCK:
            graph = await asyncio.to_thread(local_graph)
        return await asyncio.to_thread(route_for_graph, graph, origin, destination)
    if distance(origin, destination) > 35_000 or abs(origin[1] - destination[1]) > .5:
        raise HTTPException(422, "Ngoài khu vực bản đồ Hà Nội, lộ trình được hỗ trợ tối đa 35 km theo đường chim bay.")
    # Quantize and pad the search region to reuse road data across nearby requests.
    bbox = tuple(round(value, 3) for value in (
        math.floor(min(origin[0], destination[0]) * 40) / 40 - .025,
        math.floor(min(origin[1], destination[1]) * 40) / 40 - .025,
        math.ceil(max(origin[0], destination[0]) * 40) / 40 + .025,
        math.ceil(max(origin[1], destination[1]) * 40) / 40 + .025,
    ))
    async with CACHE_LOCK:
        cached = CACHE.get(bbox)
        if cached and time.monotonic() - cached[0] < 900:
            graph = cached[1]
            CACHE.move_to_end(bbox)
        else:
            query = f'[out:json][timeout:40];way["highway"~"^({ROAD_TYPES})$"]({",".join(map(str, bbox))})->.roads;.roads out body;node(w.roads);out skel qt;rel(bw.roads)["type"="restriction"];out body;'
            try:
                async with httpx.AsyncClient(timeout=48) as client:
                    response = await client.get(settings.overpass_url, params={"data": query})
                    response.raise_for_status()
                    payload = response.json()
                if payload.get("remark"):
                    raise ValueError("Incomplete Overpass response")
                graph = await asyncio.to_thread(road_graph, payload["elements"])
            except (httpx.HTTPError, ValueError, KeyError) as exc:
                raise HTTPException(503, "Nguồn dữ liệu đường OpenStreetMap chưa sẵn sàng. Vui lòng thử lại.") from exc
            CACHE[bbox] = (time.monotonic(), graph)
            while len(CACHE) > 4:
                CACHE.popitem(last=False)
    return await asyncio.to_thread(route_for_graph, graph, origin, destination)

