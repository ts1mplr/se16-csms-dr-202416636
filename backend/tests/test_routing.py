import unittest

from fastapi import HTTPException
from app.services.routing import astar, local_graph, road_graph, route_for_graph


class RoutingTests(unittest.TestCase):
    def test_hanoi_stations_from_packaged_data(self):
        route = route_for_graph(local_graph(), (21.0285, 105.8542), (21.0455, 105.8230))
        self.assertGreater(route["distance_m"], 2000)
        self.assertGreater(len(route["coordinates"]), 2)
        self.assertAlmostEqual(route["distance_m"], sum(step["distance_m"] for step in route["steps"]))

    def test_shortest_distance_and_oneway(self):
        nodes = [{"type": "node", "id": i, "lat": lat, "lon": lon}
                 for i, lat, lon in [(1, 21, 105), (2, 21, 105.001), (3, 21, 105.002), (4, 21.002, 105.001)]]
        ways = [
            {"type": "way", "id": 10, "nodes": [1, 2, 3], "tags": {"highway": "residential", "oneway": "yes", "name": "Short"}},
            {"type": "way", "id": 20, "nodes": [1, 4, 3], "tags": {"highway": "residential", "name": "Long"}},
        ]
        graph = road_graph(nodes + ways)
        there = route_for_graph(graph, (21, 105), (21, 105.002))
        back = route_for_graph(graph, (21, 105.002), (21, 105))
        self.assertEqual(there["steps"][0]["name"], "Short")
        self.assertEqual(back["steps"][0]["name"], "Long")
        self.assertLess(there["distance_m"], back["distance_m"])
        self.assertEqual(there["access_distance_m"], 0)

    def test_empty_graph(self):
        with self.assertRaises(HTTPException):
            route_for_graph(road_graph([]), (21, 105), (21, 105.002))

    def test_turn_restriction(self):
        nodes = [{"type": "node", "id": i, "lat": lat, "lon": lon}
                 for i, lat, lon in [(1, 21, 105), (2, 21, 105.001), (3, 21.001, 105.001)]]
        ways = [{"type": "way", "id": i, "nodes": refs,
                 "tags": {"highway": "residential", "oneway": "yes"}}
                for i, refs in [(10, [1, 2]), (20, [2, 3])]]
        restriction = {"type": "relation", "tags": {"type": "restriction", "restriction": "no_left_turn"},
                       "members": [{"type": "way", "role": "from", "ref": 10},
                                   {"type": "node", "role": "via", "ref": 2},
                                   {"type": "way", "role": "to", "ref": 20}]}
        with self.assertRaises(HTTPException):
            points, edges, restrictions, _, _ = road_graph(nodes + ways + [restriction])
            astar(points, edges, restrictions, {1: 0}, {3: 0}, points[3])

    def test_projects_to_middle_of_road_and_counts_partial_segments(self):
        nodes = [{"type": "node", "id": 1, "lat": 21, "lon": 105},
                 {"type": "node", "id": 2, "lat": 21, "lon": 105.03}]
        way = {"type": "way", "id": 10, "nodes": [1, 2], "tags": {"highway": "primary"}}
        route = route_for_graph(road_graph(nodes + [way]), (21.001, 105.005), (21.001, 105.025))
        self.assertAlmostEqual(route["coordinates"][0][1], 105.005, places=6)
        self.assertAlmostEqual(route["coordinates"][-1][1], 105.025, places=6)
        self.assertAlmostEqual(route["origin_access_m"], 111, delta=2)
        self.assertAlmostEqual(route["destination_access_m"], 111, delta=2)
        self.assertGreater(route["distance_m"], 2000)
        self.assertLess(route["distance_m"], 2200)

    def test_disconnected_origin_and_large_gap_snap_to_reachable_network(self):
        nodes = [{"type": "node", "id": i, "lat": lat, "lon": lon}
                 for i, lat, lon in [(1, 21, 105), (2, 21, 105.02),
                                     (3, 21, 105.04), (4, 21.012, 105.001),
                                     (5, 21.012, 105.003)]]
        ways = [{"type": "way", "id": i, "nodes": refs, "tags": {"highway": "residential"}}
                for i, refs in [(10, [1, 2, 3]), (20, [4, 5])]]
        route = route_for_graph(road_graph(nodes + ways), (21.012, 105.002), (21, 105.035))
        self.assertAlmostEqual(route["coordinates"][0][0], 21)
        self.assertGreater(route["origin_access_m"], 800)
        self.assertGreater(route["distance_m"], 3000)
