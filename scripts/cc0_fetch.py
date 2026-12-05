"""Fetch a few CC0 Poly Haven assets (textures + sky HDRI) for the stepwell renders. Only api.polyhaven.com / dl.polyhaven.org (CC0, no login).
Polite: one request per file, 1 s gap, 1k resolution, size cap 40 MB. Writes DIR/<role>_<map>.<ext> and config/cc0-assets.json (name, id, licence, url).
Usage: python -m scripts.cc0_fetch DIR"""
import json
import sys
import time
import urllib.request
from pathlib import Path

UA = "itcodlab-video-system/1.0 (private research tool)"
ROLES = {  # role -> (kind, keywords in order of preference, maps)
    "sandstone": ("textures", ["sandstone_blocks", "sandstone", "sand_stone"], ["Diffuse", "nor_gl", "Rough"]),
    "strata": ("textures", ["layered_rock", "rock_layers", "sedimentary", "rock_face", "cliff_side"], ["Diffuse", "nor_gl", "Rough"]),
    "sand": ("textures", ["aerial_sand", "sand_01", "sand", "desert"], ["Diffuse", "nor_gl", "Rough"]),
    "sky": ("hdris", ["kloofendal_48d_partly_cloudy_puresky", "kloofendal", "qwantani", "sunset", "sky"], ["hdri"]),
}


def get(url, binary=False):
    time.sleep(1.0)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read(40_000_000)
    return data if binary else json.loads(data)


def pick(kind, words):
    lst = get(f"https://api.polyhaven.com/assets?t={kind}")
    for w in words:
        for k, v in lst.items():
            if w in k or w in str(v.get("name", "")).lower() or w in " ".join(v.get("tags", [])).lower():
                return k
    return next(iter(lst))


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    log = []
    for role, (kind, words, maps) in ROLES.items():
        try:
            aid = pick(kind, words)
            files = get(f"https://api.polyhaven.com/files/{aid}")
            for m in maps:
                node = files[m]["1k"]
                fmt = "hdr" if m == "hdri" else ("jpg" if "jpg" in node else sorted(node)[0])
                url = node[fmt]["url"]
                dst = out / f"{role}_{m}.{fmt}"
                dst.write_bytes(get(url, True))
                log.append({"role": role, "asset": aid, "map": m, "file": dst.name, "licence": "CC0 (Poly Haven)", "source": f"https://polyhaven.com/a/{aid}", "url": url})
            print("ok", role, aid)
        except Exception as e:   # one missing asset must not stop the render: the scene falls back to flat colour
            print("FAILED", role, repr(e)[:200])
    Path("config/cc0-assets.json").write_text(json.dumps(log, indent=1), encoding="utf-8")
    (out / "cc0-assets.json").write_text(json.dumps(log, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
