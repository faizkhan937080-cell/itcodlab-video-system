"""Free stills via Cloudflare Workers AI (runs on the runner; local shell cannot reach Cloudflare).
Chain of engines, first that works wins, the report names who made each picture. Resume: finished png is kept."""
import base64
import io
import json
import os
import urllib.request
import uuid
from pathlib import Path

BASE = "https://api.cloudflare.com/client/v4/accounts/{a}/ai/run/"
CHAIN = ["@cf/black-forest-labs/flux-2-dev", "@cf/leonardo/lucid-origin", "@cf/leonardo/phoenix-1.0",
         "@cf/black-forest-labs/flux-1-schnell"]   # best first; schnell last (steps only, may force square)


def _post(url, token, data, ctype, timeout=180):
    req = urllib.request.Request(url, data=data, headers={"Authorization": f"Bearer {token}", "Content-Type": ctype,
                                                          "User-Agent": "itcodlab/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.headers.get("Content-Type", ""), r.read()


def _multipart(fields):
    b = uuid.uuid4().hex
    body = b"".join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in fields.items())
    return body + f"--{b}--\r\n".encode(), f"multipart/form-data; boundary={b}"


def _png(ctype, raw):
    """Workers AI answers JSON {result:{image:b64}} or raw image bytes."""
    if "json" in ctype or raw[:1] == b"{":
        j = json.loads(raw)
        if not j.get("success", True):
            raise RuntimeError(str(j.get("errors"))[:200])
        raw = base64.b64decode(j["result"]["image"])
    from PIL import Image
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    out = io.BytesIO()
    im.save(out, "PNG")
    return out.getvalue(), im.size


def one(model, prompt, w, h, steps, seed, acct, token, post=_post):
    url = BASE.format(a=acct) + model
    if model.endswith("flux-2-dev"):
        data, ct = _multipart({"prompt": prompt, "width": w, "height": h, "steps": steps, "seed": seed})
    else:
        body = {"prompt": prompt, "width": w, "height": h, "steps": min(steps, 8), "seed": seed}
        data, ct = json.dumps(body).encode(), "application/json"
    return _png(*post(url, token, data, ct))


def make(spec, outdir, env=os.environ, post=_post, chain=None):
    """Returns report list [{id, model, s, size, tried}]. Raises only when every engine failed for a picture."""
    from .common import stage
    import time
    acct, token = env["CF_ACCOUNT_ID"], env["CF_API_TOKEN"]
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    w, h = int(spec.get("width", 720)), int(spec.get("height", 1280))
    rep, order = [], list(chain or CHAIN)
    for i, it in enumerate(spec["prompts"]):
        f = out / f"key_{it['id']}.png"
        if f.exists() and f.stat().st_size > 0:   # resume
            rep.append({"id": it["id"], "model": "cached", "s": 0})
            continue
        tried = []
        for m in list(order):
            t = time.time()
            try:
                with stage("cf_image"):
                    png, size = one(m, it["prompt"], w, h, int(spec.get("steps", 4)), int(spec.get("seed", 7)) + i, acct, token, post)
                f.write_bytes(png)
                rep.append({"id": it["id"], "model": m, "s": round(time.time() - t, 1), "size": list(size), "tried": tried})
                order.remove(m)
                order.insert(0, m)   # a working engine stays first: character look stays consistent
                break
            except Exception as e:  # noqa: BLE001
                tried.append(f"{m}: {str(e)[:120]}")
        else:
            raise RuntimeError(f"all engines failed for {it['id']}: {tried}")
    return rep
