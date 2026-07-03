"""Build the Dungeon Looters server resource pack:
  - removes clouds (transparent clouds.png)
  - custom crest item textures (dlforge:crest_<tier>, set via ItemMeta#setItemModel)
Stdlib only. Run: python build.py  ->  no-clouds.zip + prints SHA-1.
Crest PNGs live in crest-textures/<key>.png (32x32). Add a tier = drop in a PNG + add the key below."""
import zlib, struct, json, zipfile, hashlib, io, os

CRESTS  = ["crest_rare", "crest_legendary", "crest_eternal"]  # matches Crest.Tier keys (crest_<key>)
GEMS    = ["gem_atk", "gem_hp", "gem_lifesteal", "gem_leg_atk", "gem_leg_hp", "gem_eternal", "gem_eternal_hp", "gem_eternal_lifesteal"]  # matches Gem.modelKey()/TEXTURED_GEMS; add a key when its <key>.png ships
WEAPONS = ["dagger"]  # dlloot setItemModel("dlforge:<key>") on weapon-class items; handheld parent so it holds like a tool
FOODS   = ["food_miner_platter", "food_spring_cake", "food_warrior_feast", "food_diver_catch"]  # Chef shop foods (MythicMobs ChefFoods.yml Options.ItemModel)
CURRENCY = ["coin_gold", "coin_platinum"]  # GUI icons for gold/platinum rewards (DLPass item-model etc.)
KEYS    = ["key_crypt", "key_orange", "key_red", "key_green", "key_cyan"]  # crate keys; key_crypt = yellow-gem (Vote Cache), rest for future cache colors. Purple original: key_crypt_purple_orig.png.bak
# (folder, [keys], model-parent) — each key needs <folder>/<key>.png; emits dlforge:<key> texture+model+item-definition
ITEM_TEX = [("crest-textures", CRESTS, "item/generated"),
            ("gem-textures", GEMS, "item/generated"),
            ("weapon-textures", WEAPONS, "item/handheld"),
            ("food-textures", FOODS, "item/generated"),
            ("currency-textures", CURRENCY, "item/generated"),
            ("key-textures", KEYS, "item/generated")]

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
                   "description": "Dungeon Looters",
                   "supported_formats": {"min_inclusive": 1, "max_inclusive": 99}}}

here = os.path.dirname(os.path.abspath(__file__))
buf = io.BytesIO()
with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("pack.mcmeta", json.dumps(mcmeta, indent=2))
    z.writestr("assets/minecraft/textures/environment/clouds.png", transparent_png(256, 256))
    # custom items (crests, gems): texture + flat model + 1.21.4 item-definition, under the dlforge namespace
    for folder, keys, parent in ITEM_TEX:
        for c in keys:
            with open(os.path.join(here, folder, c + ".png"), "rb") as f:
                z.writestr(f"assets/dlforge/textures/item/{c}.png", f.read())
            z.writestr(f"assets/dlforge/models/item/{c}.json",
                       json.dumps({"parent": f"minecraft:{parent}",
                                   "textures": {"layer0": f"dlforge:item/{c}"}}))
            z.writestr(f"assets/dlforge/items/{c}.json",
                       json.dumps({"model": {"type": "minecraft:model", "model": f"dlforge:item/{c}"}}))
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
    for _, keys, _p in ITEM_TEX:
        for c in keys:
            cp = z.read(f"assets/dlforge/textures/item/{c}.png")
            assert cp[:8] == b"\x89PNG\r\n\x1a\n", f"bad png {c}"
            w, h = struct.unpack(">II", cp[16:24]); assert w == h and w in (32, 64, 128), f"{c} not 32/64/128 square ({w}x{h})"
            json.loads(z.read(f"assets/dlforge/models/item/{c}.json"))
            assert json.loads(z.read(f"assets/dlforge/items/{c}.json"))["model"]["model"] == f"dlforge:item/{c}"
print("self-check OK")
