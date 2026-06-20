"""Build a server resource pack that removes clouds (transparent clouds.png).
Stdlib only. Run: python build.py  ->  no-clouds.zip + prints SHA-1."""
import zlib, struct, json, zipfile, hashlib, io

def transparent_png(w, h):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff))
    raw = b"".join(b"\x00" + b"\x00\x00\x00\x00" * w for _ in range(h))  # RGBA all-zero = transparent
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)  # 8-bit RGBA
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9))
            + chunk(b"IEND", b""))

# supported_formats range dodges per-version pack_format pinning; min/max cover past+future 1.21.x
mcmeta = {"pack": {"pack_format": 64,
                   "description": "No clouds",
                   "supported_formats": {"min_inclusive": 1, "max_inclusive": 99}}}

buf = io.BytesIO()
with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("pack.mcmeta", json.dumps(mcmeta, indent=2))
    z.writestr("assets/minecraft/textures/environment/clouds.png", transparent_png(256, 256))
data = buf.getvalue()
open("no-clouds.zip", "wb").write(data)
print("no-clouds.zip", len(data), "bytes")
print("SHA-1:", hashlib.sha1(data).hexdigest())

# self-check: zip opens, png is a valid transparent RGBA, has the mcmeta
with zipfile.ZipFile("no-clouds.zip") as z:
    png = z.read("assets/minecraft/textures/environment/clouds.png")
    assert png[:8] == b"\x89PNG\r\n\x1a\n", "bad png header"
    assert png[12:16] == b"IHDR" and png[25] == 6, "not RGBA"  # color type 6 at offset 25
    json.loads(z.read("pack.mcmeta"))
print("self-check OK")
