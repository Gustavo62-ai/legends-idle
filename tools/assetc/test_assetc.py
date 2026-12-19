"""Lê as folhas geradas do mesmo jeito que o OTClient (spriteappearances.cpp) e confere os pixels."""
import json
import lzma
import os
import sys

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import appearances_pb2 as pb  # noqa: E402


def decode_like_client(data):
    i = 0
    while data[i] == 0:
        i += 1
    i += 5  # o laço do cliente consome o 0x70 e pula mais 4 bytes
    while data[i] & 0x80:
        i += 1
    i += 1
    lclppb = data[i]
    dict_size = int.from_bytes(data[i + 1:i + 5], "little")
    body = data[i + 13:]
    filt = [{"id": lzma.FILTER_LZMA1, "lc": lclppb % 9, "lp": (lclppb // 9) % 5, "pb": (lclppb // 9) // 5, "dict_size": dict_size}]
    raw = lzma.LZMADecompressor(format=lzma.FORMAT_RAW, filters=filt).decompress(body)
    assert len(raw) <= 384 * 384 * 4 + 122, "maior que o buffer do cliente"
    off = int.from_bytes(raw[10:14], "little")
    px = bytearray(raw[off:off + 384 * 384 * 4])
    rows = [px[y * 1536:(y + 1) * 1536] for y in range(384)][::-1]
    out = bytearray()
    for r in rows:
        for x in range(0, 1536, 4):
            b, g, rr, a = r[x:x + 4]
            out += bytes((0, 0, 0, 0)) if (rr, g, b) == (255, 0, 255) else bytes((rr, g, b, a))
    return Image.frombytes("RGBA", (384, 384), bytes(out))


def main():
    build = os.path.join(ROOT, "art", "build")
    cat = json.load(open(os.path.join(build, "catalog-content.json")))
    lib = pb.Appearances()
    lib.ParseFromString(open(os.path.join(build, "appearances.dat"), "rb").read())
    sheets = [c for c in cat if c["type"] == "sprite"]
    assert sheets, "nenhuma folha"
    for s in sheets:
        img = decode_like_client(open(os.path.join(build, s["file"]), "rb").read())
        first = img.crop((0, 0, 32, 32))
        relva = Image.open(os.path.join(ROOT, "art", "source", "chao", "relva", "frames.png")).convert("RGBA")
        assert first.tobytes() == relva.tobytes(), "primeiro sprite não bate com a relva"
    assert lib.object[0].id == 100 and lib.outfit[0].frame_group[1].sprite_info.animation.sprite_phase
    print(f"ok: {len(sheets)} folha(s) decodificadas como no cliente; {len(lib.object)} objetos, {len(lib.outfit)} visuais")


if __name__ == "__main__":
    main()
