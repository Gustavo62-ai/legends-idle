#!/usr/bin/env python3
"""Gera a arte mínima da F0 do Legends Idle em art/source/.

Tudo aqui é desenhado por código, do zero: chão de relva, terra batida, pedra de muro
e o visual inicial do aventureiro (4 direções, parado e andando).
Rodar de novo produz os mesmos pixels (sementes fixas).
"""
import os
import random

import yaml
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(ROOT, "art", "source")


def save_asset(rel, meta, sheets):
    d = os.path.join(SRC, rel)
    os.makedirs(d, exist_ok=True)
    for name, img in sheets.items():
        img.save(os.path.join(d, name))
    with open(os.path.join(d, "asset.yaml"), "w", encoding="utf-8") as f:
        yaml.safe_dump(meta, f, allow_unicode=True, sort_keys=False)


def strip(frames):
    w, h = frames[0].size
    out = Image.new("RGBA", (w * len(frames), h), (0, 0, 0, 0))
    for i, fr in enumerate(frames):
        out.paste(fr, (i * w, 0))
    return out


def ground(seed, base, spots, blades=0, blade_cols=()):
    """Chão 32x32 com ruído suave e manchas; as bordas casam para repetir sem emenda."""
    rnd = random.Random(seed)
    img = Image.new("RGBA", (32, 32))
    px = img.load()
    for y in range(32):
        for x in range(32):
            n = rnd.random()
            shade = -10 if n < 0.18 else (8 if n > 0.86 else 0)
            px[x, y] = tuple(max(0, min(255, c + shade)) for c in base) + (255,)
    for _ in range(spots):
        cx, cy, r = rnd.randrange(32), rnd.randrange(32), rnd.choice((1, 2, 2, 3))
        col = rnd.choice(blade_cols or ((base[0] - 14, base[1] - 14, base[2] - 12),))
        for y in range(-r, r + 1):
            for x in range(-r, r + 1):
                if x * x + y * y <= r * r and rnd.random() < 0.8:
                    px[(cx + x) % 32, (cy + y) % 32] = col + (255,)
    for _ in range(blades):
        x, y = rnd.randrange(32), rnd.randrange(32)
        col = rnd.choice(blade_cols)
        for k in range(rnd.choice((2, 3))):
            px[(x + (k if rnd.random() < 0.3 else 0)) % 32, (y - k) % 32] = col + (255,)
    return img


def stone_wall():
    rnd = random.Random(31)
    img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    px = img.load()
    mortar = (70, 64, 58)
    rows = [(0, 8), (8, 16), (16, 24), (24, 32)]
    for ri, (y0, y1) in enumerate(rows):
        off = 0 if ri % 2 == 0 else 8
        x = -off
        while x < 32:
            wdt = rnd.choice((12, 14, 16))
            tone = rnd.randrange(-12, 12)
            for yy in range(y0, y1):
                for xx in range(max(0, x), min(32, x + wdt)):
                    edge = yy in (y0, y1 - 1) or xx in (x, x + wdt - 1)
                    if edge:
                        px[xx, yy] = mortar + (255,)
                    else:
                        lit = 10 if yy == y0 + 1 else (-10 if yy == y1 - 2 else 0)
                        g = 128 + tone + lit + rnd.randrange(-5, 5)
                        px[xx, yy] = (g, g - 6, g - 14, 255)
            x += wdt
    return img


# ---------- aventureiro ----------
SKIN = (233, 186, 146)
SKIN_D = (196, 142, 104)
HAIR = (92, 54, 30)
HAIR_L = (128, 80, 44)
TUNIC = (46, 110, 96)
TUNIC_D = (30, 76, 66)
TUNIC_L = (72, 146, 126)
BELT = (104, 70, 36)
BUCKLE = (214, 178, 84)
PANTS = (78, 64, 92)
PANTS_D = (56, 44, 68)
BOOT = (70, 44, 26)
CAPE = (156, 52, 40)
CAPE_D = (112, 34, 28)
OUT = (34, 26, 24)
EYE = (34, 30, 40)


def rect(px, x0, y0, x1, y1, col):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if 0 <= x < 32 and 0 <= y < 32:
                px[x, y] = col + (255,)


def outline(img):
    src = img.copy().load()
    px = img.load()
    for y in range(32):
        for x in range(32):
            if src[x, y][3] == 0:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < 32 and 0 <= ny < 32 and src[nx, ny][3] and src[nx, ny][:3] != OUT:
                        px[x, y] = OUT + (255,)
                        break


def hero(direction, step):
    """direction: 0 norte, 1 leste, 2 sul, 3 oeste. step: 0 parado, 1..4 ciclo de passo."""
    img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    px = img.load()
    bob = 1 if step in (2, 4) else 0
    swing = {0: 0, 1: 2, 2: 0, 3: -2, 4: 0}[step]
    side = direction in (1, 3)
    cx = 16
    # capa atrás (visível de costas e de lado)
    if direction == 0:
        rect(px, cx - 6, 13 + bob, cx + 5, 25 + bob, CAPE)
        rect(px, cx - 6, 24 + bob, cx + 5, 25 + bob, CAPE_D)
    elif side:
        back = cx + 3 if direction == 3 else cx - 6
        rect(px, back, 13 + bob, back + 3, 24 + bob, CAPE_D)
    # pernas
    if side:
        f = 1 if direction == 1 else -1
        rect(px, cx - 2 + swing * f, 22, cx + 0 + swing * f, 27, PANTS)
        rect(px, cx - 1 - swing * f, 22, cx + 1 - swing * f, 27, PANTS_D)
        rect(px, cx - 2 + swing * f, 28, cx + 1 + swing * f, 29, BOOT)
        rect(px, cx - 1 - swing * f, 28, cx + 2 - swing * f, 29, BOOT)
    else:
        ll = 1 if step == 1 else 0
        rl = 1 if step == 3 else 0
        rect(px, cx - 4, 22, cx - 1, 27 - ll, PANTS)
        rect(px, cx + 0, 22, cx + 3, 27 - rl, PANTS_D)
        rect(px, cx - 4, 28 - ll, cx - 1, 29 - ll, BOOT)
        rect(px, cx + 0, 28 - rl, cx + 3, 29 - rl, BOOT)
    # túnica
    if side:
        rect(px, cx - 3, 13 + bob, cx + 2, 22 + bob, TUNIC)
        rect(px, cx - 3, 21 + bob, cx + 2, 22 + bob, TUNIC_D)
        rect(px, cx - 3, 19 + bob, cx + 2, 19 + bob, BELT)
    else:
        rect(px, cx - 5, 13 + bob, cx + 4, 22 + bob, TUNIC)
        rect(px, cx - 5, 13 + bob, cx - 4, 22 + bob, TUNIC_D)
        rect(px, cx + 3, 13 + bob, cx + 4, 22 + bob, TUNIC_D)
        if direction == 2:
            rect(px, cx - 1, 13 + bob, cx, 17 + bob, TUNIC_L)
        rect(px, cx - 5, 19 + bob, cx + 4, 19 + bob, BELT)
        if direction == 2:
            rect(px, cx - 1, 19 + bob, cx, 19 + bob, BUCKLE)
    # braços
    if side:
        f = 1 if direction == 1 else -1
        ax = cx - 1 - swing * f
        rect(px, ax, 14 + bob, ax + 1, 20 + bob, TUNIC_D)
        rect(px, ax, 21 + bob, ax + 1, 21 + bob, SKIN)
    else:
        a1 = -swing // 2
        rect(px, cx - 7, 14 + bob + a1, cx - 6, 20 + bob + a1, TUNIC_D)
        rect(px, cx + 5, 14 + bob - a1, cx + 6, 20 + bob - a1, TUNIC_D)
        rect(px, cx - 7, 21 + bob + a1, cx - 6, 21 + bob + a1, SKIN)
        rect(px, cx + 5, 21 + bob - a1, cx + 6, 21 + bob - a1, SKIN)
    # cabeça
    hy = 3 + bob
    rect(px, cx - 4, hy + 2, cx + 3, hy + 9, SKIN)
    rect(px, cx - 4, hy + 8, cx + 3, hy + 9, SKIN_D)
    if direction == 0:
        rect(px, cx - 5, hy, cx + 4, hy + 8, HAIR)
        rect(px, cx - 3, hy, cx + 2, hy + 1, HAIR_L)
    elif direction == 2:
        rect(px, cx - 5, hy, cx + 4, hy + 2, HAIR)
        rect(px, cx - 5, hy + 3, cx - 5, hy + 6, HAIR)
        rect(px, cx + 4, hy + 3, cx + 4, hy + 6, HAIR)
        rect(px, cx - 2, hy, cx + 1, hy, HAIR_L)
        px[cx - 2, hy + 5] = EYE + (255,)
        px[cx + 1, hy + 5] = EYE + (255,)
        px[cx - 1, hy + 8] = SKIN_D + (255,)
        px[cx, hy + 8] = SKIN_D + (255,)
    else:
        f = 1 if direction == 1 else -1
        rect(px, cx - 5, hy, cx + 4, hy + 2, HAIR)
        back = cx - 5 if direction == 1 else cx + 2
        rect(px, back, hy + 3, back + 2, hy + 7, HAIR)
        px[cx + 2 * f, hy + 5] = EYE + (255,)
        px[cx + 4 * f if direction == 1 else cx - 5, hy + 6] = SKIN + (255,)
    # pescoço
    rect(px, cx - 1, hy + 10, cx, hy + 10, SKIN_D)
    outline(img)
    return img


def main():
    save_asset("chao/relva", {
        "kind": "object", "name": "relva",
        "sprite_size": [32, 32], "layers": 1, "pattern": [1, 1, 1],
        "groups": [{"name": "initial", "sheet": "frames.png", "frames": 1}],
        "flags": {"bank": 150},
        "item": {"article": "a", "attributes": {"primarytype": "chão"}},
    }, {"frames.png": ground(11, (86, 140, 62), 22, 40, ((70, 122, 50), (108, 162, 74), (62, 110, 46)))})
    save_asset("chao/terra_batida", {
        "kind": "object", "name": "terra batida",
        "sprite_size": [32, 32], "layers": 1, "pattern": [1, 1, 1],
        "groups": [{"name": "initial", "sheet": "frames.png", "frames": 1}],
        "flags": {"bank": 110},
        "item": {"article": "a", "attributes": {"primarytype": "chão"}},
    }, {"frames.png": ground(23, (150, 116, 78), 30, 0, ((128, 98, 64), (168, 134, 94), (118, 92, 62)))})
    save_asset("construcao/muro_de_pedra", {
        "kind": "object", "name": "muro de pedra",
        "sprite_size": [32, 32], "layers": 1, "pattern": [1, 1, 1],
        "groups": [{"name": "initial", "sheet": "frames.png", "frames": 1}],
        "flags": {"bottom": True, "unpass": True, "unmove": True, "unsight": True},
        "item": {"article": "a", "attributes": {"primarytype": "construção"}},
    }, {"frames.png": stone_wall()})

    # visual do aventureiro: largura do padrão = 4 direções (N, L, S, O)
    idle = [hero(d, 0) for d in range(4)]
    moving = [hero(d, s) for s in (1, 2, 3, 4) for d in range(4)]
    save_asset("visual/aventureiro", {
        "kind": "outfit", "name": "aventureiro",
        "sprite_size": [32, 32], "layers": 1, "pattern": [4, 1, 1],
        "groups": [
            {"name": "idle", "sheet": "parado.png", "frames": 1},
            {"name": "moving", "sheet": "andando.png", "frames": 4, "frame_ms": 120},
        ],
    }, {"parado.png": strip(idle), "andando.png": strip(moving)})

    # prévia ampliada para revisão
    prev = Image.new("RGBA", (32 * 4, 32 * 5), (86, 140, 62, 255))
    for d in range(4):
        prev.alpha_composite(idle[d], (d * 32, 0))
        for s in range(4):
            prev.alpha_composite(moving[s * 4 + d], (d * 32, 32 + s * 32))
    os.makedirs(os.path.join(ROOT, "art", "preview"), exist_ok=True)
    prev.resize((prev.width * 4, prev.height * 4), Image.NEAREST).save(os.path.join(ROOT, "art", "preview", "aventureiro.png"))


if __name__ == "__main__":
    main()
