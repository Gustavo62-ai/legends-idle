#!/usr/bin/env python3
"""assetc: compilador de assets do Legends Idle.

Lê art/source/**/asset.yaml e gera, de uma vez, os arquivos que o cliente e o servidor dividem:

  art/build/appearances.dat          catálogo de objetos, visuais, efeitos e projéteis (protobuf)
  art/build/sprites-<n>.bmp.lzma     folhas de sprites 384x384 no formato que o OTClient lê
  art/build/catalog-content.json     índice que o cliente usa para achar os arquivos acima
  art/build/staticdata.dat           dados estáticos do cliente (bestiário), vazio por enquanto
  engine/client/data/things/1525/    cópia de art/build para o cliente (não versionada)
  content/core/items/items.xml       definição dos itens no servidor (nome, tipo, atributos)
  content/core/items/appearances.dat cópia do catálogo para o servidor

Os IDs ficam gravados em art/ids.lock.json: um objeto nunca muda de número entre versões.

Formato de um asset (art/source/<categoria>/<nome>/asset.yaml):

  kind: object            # object | outfit | effect | missile
  name: Relva de Valeverde
  sprite_size: [32, 32]   # tamanho de cada quadro, em pixels
  layers: 1               # camadas (outfits usam 2: corpo e máscara de cor)
  pattern: [1, 1, 1]      # largura, altura e profundidade do padrão (outfits: 4 direções em largura)
  groups:                 # objetos têm um grupo; outfits têm "idle" e "moving"
    - name: initial       # initial | idle | moving
      sheet: frames.png   # tira horizontal com os quadros, na ordem do índice abaixo
      frames: 1
      frame_ms: 250
  flags:                  # campos de AppearanceFlags (ver appearances.proto)
    bank: 120             # chão: velocidade de passo (waypoints)
    unpass: false
  item:                   # só para objetos: entrada do items.xml
    attributes: {primarytype: chão}

Ordem dos quadros na tira (a mesma do protocolo):
  índice = (((quadro * prof + z) * altura + y) * largura + x) * camadas + camada
"""
import argparse
import io
import json
import lzma
import os
import shutil
import struct
import sys
from xml.sax.saxutils import quoteattr

import yaml
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import appearances_pb2 as pb  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SHEET = 384
LAYOUTS = {}  # (w, h) -> código do layout no cliente
for code, (w, h) in enumerate([
    (32, 32), (32, 64), (64, 32), (64, 64), (32, 96), (32, 128), (32, 192), (32, 384),
    (64, 96), (64, 128), (64, 192), (64, 384), (96, 32), (96, 64), (96, 96), (96, 128),
    (96, 192), (96, 384), (128, 32), (128, 64), (128, 96), (128, 128), (128, 192), (128, 384),
    (192, 32), (192, 64), (192, 96), (192, 128), (192, 192), (192, 384), (384, 32), (384, 64),
    (384, 96), (384, 128), (384, 192), (384, 384)]):
    LAYOUTS[(w, h)] = code

PROTOCOL = 1525  # versão de protocolo que o cliente usa para achar a pasta de assets
FIRST_ID = {"object": 100, "outfit": 1, "effect": 1, "missile": 1}
GROUP_CODE = {"idle": 0, "moving": 1, "initial": 2}


def load_assets(src):
    assets = []
    for dirpath, _, files in os.walk(src):
        if "asset.yaml" in files:
            with open(os.path.join(dirpath, "asset.yaml"), encoding="utf-8") as f:
                data = yaml.safe_load(f)
            data["_dir"] = dirpath
            data["_key"] = data["kind"] + "/" + os.path.relpath(dirpath, src).replace(os.sep, "/")
            assets.append(data)
    assets.sort(key=lambda a: a["_key"])
    return assets


def assign_ids(assets, lock_path):
    lock = {}
    if os.path.exists(lock_path):
        with open(lock_path, encoding="utf-8") as f:
            lock = json.load(f)
    for kind in FIRST_ID:
        used = {v for k, v in lock.items() if k.startswith(kind + "/")}
        nxt = max(used | {FIRST_ID[kind] - 1}) + 1
        for a in assets:
            if a["kind"] == kind and a["_key"] not in lock:
                lock[a["_key"]] = nxt
                nxt += 1
    for a in assets:
        a["id"] = lock[a["_key"]]
    with open(lock_path, "w", encoding="utf-8") as f:
        json.dump(dict(sorted(lock.items())), f, indent=2, ensure_ascii=False)
        f.write("\n")


def cut_frames(asset, group):
    w, h = asset.get("sprite_size", [32, 32])
    px, py, pz = asset.get("pattern", [1, 1, 1])
    count = group.get("frames", 1) * pz * py * px * asset.get("layers", 1)
    strip = Image.open(os.path.join(asset["_dir"], group["sheet"])).convert("RGBA")
    if strip.size != (w * count, h):
        raise SystemExit(f"{asset['_key']}: {group['sheet']} tem {strip.size}, esperado {(w * count, h)}")
    return [strip.crop((i * w, 0, (i + 1) * w, h)) for i in range(count)]


class SheetPacker:
    """Agrupa quadros do mesmo tamanho em folhas 384x384 e dá IDs de sprite seguidos."""

    def __init__(self):
        self.sheets = []  # cada folha: {size, first, images}
        self.next_id = 1
        self.open = {}

    def add(self, img):
        size = img.size
        if size not in LAYOUTS:
            raise SystemExit(f"tamanho de sprite não suportado: {size}")
        cap = (SHEET // size[0]) * (SHEET // size[1])
        sheet = self.open.get(size)
        if sheet is None or len(sheet["images"]) >= cap:
            sheet = {"size": size, "first": self.next_id, "images": []}
            self.next_id += cap  # reserva a folha inteira: o cliente calcula o índice pela posição
            self.sheets.append(sheet)
            self.open[size] = sheet
        sheet["images"].append(img)
        return sheet["first"] + len(sheet["images"]) - 1


def sheet_bmp(sheet):
    w, h = sheet["size"]
    cols = SHEET // w
    canvas = Image.new("RGBA", (SHEET, SHEET), (0, 0, 0, 0))
    for i, img in enumerate(sheet["images"]):
        canvas.paste(img, ((i % cols) * w, (i // cols) * h))
    # BMP 32 bits de baixo para cima, BGRA. Transparente vira magenta, que o cliente apaga.
    px = bytearray()
    data = canvas.load()
    for y in range(SHEET - 1, -1, -1):
        for x in range(SHEET):
            r, g, b, a = data[x, y]
            if a == 0:
                r, g, b = 255, 0, 255
            px += bytes((b, g, r, a))
    header_v4 = struct.pack("<IiiHHIIiiII", 108, SHEET, SHEET, 1, 32, 3, len(px), 2835, 2835, 0, 0)
    header_v4 += struct.pack("<IIII", 0x00FF0000, 0x0000FF00, 0x000000FF, 0xFF000000)
    header_v4 += b"BGRs" + b"\0" * 36 + b"\0" * 12
    filehdr = struct.pack("<2sIHHI", b"BM", 14 + 108 + len(px), 0, 0, 14 + 108)
    return filehdr + header_v4 + bytes(px)


def cip_lzma(raw):
    comp = lzma.compress(raw, format=lzma.FORMAT_ALONE, preset=6)
    size = len(comp)
    var = bytearray()
    while True:
        b = size & 0x7F
        size >>= 7
        if size:
            var.append(b | 0x80)
        else:
            var.append(b)
            break
    magic = bytes((0x70, 0x0A, 0xFA, 0x80, 0x24))
    pad = 32 - len(magic) - len(var)
    return b"\0" * pad + magic + bytes(var) + comp


def set_flags(msg, flags):
    for key, val in (flags or {}).items():
        field = msg.DESCRIPTOR.fields_by_name[key]
        if field.message_type is None:
            setattr(msg, key, val)
        elif key == "bank":
            msg.bank.waypoints = int(val)
        elif key == "light":
            msg.light.brightness, msg.light.color = int(val[0]), int(val[1])
        elif key == "shift":
            msg.shift.x, msg.shift.y = int(val[0]), int(val[1])
        elif key == "height":
            msg.height.elevation = int(val)
        elif key == "automap":
            msg.automap.color = int(val)
        else:
            raise SystemExit(f"flag {key} ainda não suportada pelo assetc")


def build(args):
    src = os.path.join(ROOT, "art", "source")
    out = os.path.join(ROOT, "art", "build")
    os.makedirs(out, exist_ok=True)
    assets = load_assets(src)
    assign_ids(assets, os.path.join(ROOT, "art", "ids.lock.json"))

    packer = SheetPacker()
    lib = pb.Appearances()
    bucket = {"object": lib.object, "outfit": lib.outfit, "effect": lib.effect, "missile": lib.missile}
    for a in assets:
        app = bucket[a["kind"]].add()
        app.id = a["id"]
        app.name = a["name"].encode("utf-8")
        w, h = a.get("sprite_size", [32, 32])
        px, py, pz = a.get("pattern", [1, 1, 1])
        for gi, g in enumerate(a["groups"]):
            fg = app.frame_group.add()
            fg.fixed_frame_group = GROUP_CODE[g.get("name", "initial")]
            fg.id = gi
            si = fg.sprite_info
            si.pattern_width, si.pattern_height, si.pattern_depth = px, py, pz
            si.layers = a.get("layers", 1)
            si.bounding_square = max(w, h)
            for img in cut_frames(a, g):
                si.sprite_id.append(packer.add(img))
            frames = g.get("frames", 1)
            if frames > 1:
                anim = si.animation
                anim.default_start_phase = 0
                anim.synchronized = bool(g.get("synchronized", False))
                anim.random_start_phase = bool(g.get("random_start", False))
                anim.loop_type = pb.ANIMATION_LOOP_TYPE_INFINITE
                for _ in range(frames):
                    ph = anim.sprite_phase.add()
                    ph.duration_min = ph.duration_max = int(g.get("frame_ms", 250))
        set_flags(app.flags, a.get("flags"))

    for f in os.listdir(out):
        if f.startswith("sprites-") or f in ("appearances.dat", "catalog-content.json", "staticdata.dat"):
            os.remove(os.path.join(out, f))
    catalog = [{"type": "appearances", "file": "appearances.dat"}]
    for n, sheet in enumerate(packer.sheets):
        name = f"sprites-{n}.bmp.lzma"
        with open(os.path.join(out, name), "wb") as f:
            f.write(cip_lzma(sheet_bmp(sheet)))
        catalog.append({"type": "sprite", "file": name, "spritetype": LAYOUTS[sheet["size"]],
                        "firstspriteid": sheet["first"], "lastspriteid": sheet["first"] + len(sheet["images"]) - 1, "area": 64})
    with open(os.path.join(out, "appearances.dat"), "wb") as f:
        f.write(lib.SerializeToString())
    # staticdata: bestiário do cliente; vazio até as criaturas da F1
    open(os.path.join(out, "staticdata.dat"), "wb").close()
    catalog.append({"type": "staticdata", "file": "staticdata.dat"})
    with open(os.path.join(out, "catalog-content.json"), "w", encoding="utf-8") as f:
        json.dump(catalog, f, indent=1)

    write_items_xml(assets)
    # o servidor lê o mesmo catálogo que o cliente
    shutil.copyfile(os.path.join(out, "appearances.dat"), os.path.join(ROOT, "content", "core", "items", "appearances.dat"))
    # o cliente procura os assets em data/things/<protocolo>/ (cópia, não versionada)
    client_dir = os.path.join(ROOT, "engine", "client", "data", "things", str(PROTOCOL))
    if os.path.isdir(client_dir):
        shutil.rmtree(client_dir)
    shutil.copytree(out, client_dir)
    print(f"assetc: {len(assets)} assets, {sum(len(s['images']) for s in packer.sheets)} sprites, {len(packer.sheets)} folha(s) -> art/build/")


def write_items_xml(assets):
    path = os.path.join(ROOT, "content", "core", "items", "items.xml")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', "<!-- Gerado por tools/assetc a partir de art/source. Não edite à mão. -->", "<items>"]
    for a in sorted((a for a in assets if a["kind"] == "object"), key=lambda a: a["id"]):
        item = a.get("item") or {}
        attrs = item.get("attributes") or {}
        article = item.get("article")
        head = f'\t<item id="{a["id"]}"' + (f" article={quoteattr(article)}" if article else "") + f" name={quoteattr(a['name'])}"
        if not attrs:
            lines.append(head + "/>")
            continue
        lines.append(head + ">")
        for k, v in attrs.items():
            lines.append(f"\t\t<attribute key={quoteattr(str(k))} value={quoteattr(str(v))}/>")
        lines.append("\t</item>")
    lines.append("</items>")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    build(argparse.ArgumentParser(description=__doc__).parse_args())
