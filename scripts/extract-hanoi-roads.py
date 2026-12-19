"""Build the Hanoi routing extract from a Geofabrik Vietnam .osm.pbf (pip install osmium)."""
import gzip
import json
import sys

import osmium

BOUNDS = (20.83, 105.62, 21.23, 106.03)
ROAD_TYPES = set("motorway trunk primary secondary tertiary unclassified residential living_street service motorway_link trunk_link primary_link secondary_link tertiary_link".split())


class Extract(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.points = {}
        self.ways = []
        self.used = set()
        self.relations = []

    def node(self, node):
        lat, lon = node.location.lat, node.location.lon
        if BOUNDS[0] <= lat <= BOUNDS[2] and BOUNDS[1] <= lon <= BOUNDS[3]:
            self.points[node.id] = (lat, lon)

    def way(self, way):
        if way.tags.get("highway") not in ROAD_TYPES:
            return
        refs = [node.ref for node in way.nodes]
        inside = self.points.keys() & refs
        if len(inside) < 2:
            return
        self.used.update(inside)
        keys = ("highway", "name", "ref", "area", "oneway", "oneway:motor_vehicle",
                "junction", "motorcar", "motor_vehicle", "vehicle", "access")
        tags = {key: way.tags[key] for key in keys if key in way.tags}
        self.ways.append({"type": "way", "id": way.id, "nodes": refs, "tags": tags})

    def relation(self, relation):
        if relation.tags.get("type") != "restriction":
            return
        members = [{"type": {"n": "node", "w": "way", "r": "relation"}[m.type],
                    "ref": m.ref, "role": m.role} for m in relation.members]
        if any(m["type"] == "node" and m["role"] == "via" and m["ref"] in self.used for m in members):
            self.relations.append({"type": "relation", "id": relation.id, "members": members,
                                   "tags": dict(relation.tags)})


extract = Extract()
extract.apply_file(sys.argv[1])
elements = [{"type": "node", "id": node, "lat": extract.points[node][0],
             "lon": extract.points[node][1]} for node in sorted(extract.used)]
elements.extend(extract.ways)
elements.extend(extract.relations)
with gzip.open(sys.argv[2], "wt", encoding="utf-8") as output:
    json.dump({"bbox": BOUNDS, "elements": elements}, output, ensure_ascii=False, separators=(",", ":"))
print(f"{len(extract.used)} road nodes, {len(extract.ways)} road ways")
