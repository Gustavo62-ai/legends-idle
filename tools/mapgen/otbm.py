"""Escritor mínimo de mapas .otbm (formato de mapa da família OpenTibia, lido pelo Canary).

Só escreve o que o Legends Idle usa: chão, itens empilhados, flags de tile, cidades e waypoints.
"""
import struct

ESC, START, END = 0xFD, 0xFE, 0xFF

ROOT, MAP_DATA, TILE_AREA, TILE, ITEM = 0, 2, 4, 5, 6
TOWNS, TOWN, WAYPOINTS, WAYPOINT = 12, 13, 15, 16
ATTR_DESCRIPTION, ATTR_TILE_FLAGS, ATTR_ITEM = 1, 3, 9
ATTR_SPAWN_MONSTER_FILE, ATTR_HOUSE_FILE, ATTR_SPAWN_NPC_FILE, ATTR_ZONE_FILE = 11, 13, 23, 24

FLAG_PROTECTION_ZONE = 1 << 0
FLAG_NO_LOGOUT = 1 << 3


class Node:
    def __init__(self, kind, data=b""):
        self.kind, self.data, self.children = kind, bytearray(data), []

    def add(self, kind, data=b""):
        child = Node(kind, data)
        self.children.append(child)
        return child

    def serialize(self, out):
        out.append(START)
        out.append(self.kind)
        for b in self.data:
            if b in (ESC, START, END):
                out.append(ESC)
            out.append(b)
        for c in self.children:
            c.serialize(out)
        out.append(END)


def u8(v):
    return struct.pack("<B", v)


def u16(v):
    return struct.pack("<H", v)


def u32(v):
    return struct.pack("<I", v)


def string(s):
    b = s.encode("utf-8")
    return u16(len(b)) + b


class OtbmMap:
    def __init__(self, width, height, description=""):
        self.width, self.height, self.description = width, height, description
        self.tiles = {}  # (x, y, z) -> {"items": [ids], "flags": int}
        self.towns = []
        self.waypoints = []
        self.files = {}

    def tile(self, x, y, z=7):
        return self.tiles.setdefault((x, y, z), {"items": [], "flags": 0})

    def set_ground(self, x, y, item_id, z=7):
        t = self.tile(x, y, z)
        if t["items"]:
            t["items"][0] = item_id
        else:
            t["items"].append(item_id)

    def put(self, x, y, item_id, z=7):
        self.tile(x, y, z)["items"].append(item_id)

    def save(self, path, items_major=3, items_minor=60):
        root = Node(ROOT, u32(2) + u16(self.width) + u16(self.height) + u32(items_major) + u32(items_minor))
        md = bytearray()
        md += u8(ATTR_DESCRIPTION) + string(self.description or "Legends Idle")
        for attr, name in ((ATTR_SPAWN_MONSTER_FILE, "monster"), (ATTR_SPAWN_NPC_FILE, "npc"),
                           (ATTR_HOUSE_FILE, "house"), (ATTR_ZONE_FILE, "zones")):
            if name in self.files:
                md += u8(attr) + string(self.files[name])
        mapdata = root.add(MAP_DATA, md)
        areas = {}
        for (x, y, z), t in self.tiles.items():
            areas.setdefault((x & 0xFF00, y & 0xFF00, z), []).append((x, y, t))
        for (bx, by, bz), tiles in sorted(areas.items()):
            area = mapdata.add(TILE_AREA, u16(bx) + u16(by) + u8(bz))
            for x, y, t in sorted(tiles, key=lambda e: (e[1], e[0])):
                data = u8(x - bx) + u8(y - by)
                if t["flags"]:
                    data += u8(ATTR_TILE_FLAGS) + u32(t["flags"])
                items = t["items"]
                if items:
                    data += u8(ATTR_ITEM) + u16(items[0])
                node = area.add(TILE, data)
                for iid in items[1:]:
                    node.add(ITEM, u16(iid))
        towns = mapdata.add(TOWNS)
        for tid, name, (x, y, z) in self.towns:
            towns.add(TOWN, u32(tid) + string(name) + u16(x) + u16(y) + u8(z))
        wps = mapdata.add(WAYPOINTS)
        for name, (x, y, z) in self.waypoints:
            wps.add(WAYPOINT, string(name) + u16(x) + u16(y) + u8(z))
        out = bytearray(b"OTBM")
        root.serialize(out)
        with open(path, "wb") as f:
            f.write(out)
