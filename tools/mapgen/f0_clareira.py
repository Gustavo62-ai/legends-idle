#!/usr/bin/env python3
"""Mapa da F0: a Clareira do Início, 24x18 tiles, cercada por muro, com uma trilha de terra.

Serve só para provar login e caminhada com conteúdo 100% nosso. O mundo de verdade vem na F1.
"""
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from otbm import FLAG_PROTECTION_ZONE, OtbmMap  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
WORLD = os.path.join(ROOT, "content", "world")


def ids():
    with open(os.path.join(ROOT, "art", "ids.lock.json"), encoding="utf-8") as f:
        lock = json.load(f)
    return lock["object/chao/relva"], lock["object/chao/terra_batida"], lock["object/construcao/muro_de_pedra"]


def main():
    relva, terra, muro = ids()
    x0, y0, z = 1000, 1000, 7
    w, h = 24, 18
    m = OtbmMap(2048, 2048, "Legends Idle - Clareira do Início")
    m.files = {"monster": "clareira-monster.xml", "npc": "clareira-npc.xml", "house": "clareira-house.xml", "zones": "clareira-zones.xml"}
    rnd = random.Random(7)
    cx, cy = x0 + w // 2, y0 + h // 2
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            m.set_ground(x, y, relva, z)
            if x in (x0, x0 + w - 1) or y in (y0, y0 + h - 1):
                m.put(x, y, muro, z)
    # trilha sinuosa de leste a oeste passando pelo centro
    py = cy
    for x in range(x0 + 1, x0 + w - 1):
        if rnd.random() < 0.3:
            py = max(y0 + 2, min(y0 + h - 3, py + rnd.choice((-1, 1))))
        m.set_ground(x, py, terra, z)
        m.set_ground(x, py + 1, terra, z)
    # praça de chegada protegida no centro
    for y in range(cy - 1, cy + 2):
        for x in range(cx - 1, cx + 2):
            m.set_ground(x, y, terra, z)
            m.tile(x, y, z)["flags"] |= FLAG_PROTECTION_ZONE
    m.towns.append((1, "Clareira do Início", (cx, cy, z)))
    os.makedirs(WORLD, exist_ok=True)
    m.save(os.path.join(WORLD, "clareira.otbm"))
    empty = {
        "clareira-monster.xml": '<?xml version="1.0"?>\n<monsters>\n</monsters>\n',
        "clareira-npc.xml": '<?xml version="1.0"?>\n<npcs>\n</npcs>\n',
        "clareira-house.xml": '<?xml version="1.0"?>\n<houses>\n</houses>\n',
        "clareira-zones.xml": '<?xml version="1.0"?>\n<zones>\n</zones>\n',
    }
    for name, text in empty.items():
        with open(os.path.join(WORLD, name), "w", encoding="utf-8") as f:
            f.write(text)
    print(f"clareira.otbm: {len(m.tiles)} tiles, cidade em {cx},{cy},{z}")


if __name__ == "__main__":
    main()
