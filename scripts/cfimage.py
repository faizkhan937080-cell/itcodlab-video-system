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
         "@cf/black-forest-labs/flux-1-schnell", "hf-flux-schnell", "pollinations-flux", "sdxl-lightning-cpu"]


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


HF_FLUX = "https://router.huggingface.co/hf-inference/models/black-forest-labs/FLUX.1-schnell"


def one(model, prompt, w, h, steps, seed, acct, token, post=_post, hf=None):
    if model == "hf-flux-schnell":   # same FLUX model through the Hugging Face router (HF_TOKEN)
        body = {"inputs": prompt, "parameters": {"width": w, "height": h, "num_inference_steps": min(steps, 8), "seed": seed}}
        return _png(*post(HF_FLUX, hf, json.dumps(body).encode(), "application/json"))
    if model == "pollinations-flux":   # free, no key; FLUX model, any size
        import urllib.parse
        u = ("https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt[:1500]) +
             f"?width={w}&height={h}&model=flux&seed={seed}&nologo=true&private=true")
        req = urllib.request.Request(u, headers={"User-Agent": "itcodlab/1.0"})
        with urllib.request.urlopen(req, timeout=240) as r:
            return _png(r.headers.get("Content-Type", ""), r.read())
    if model == "sdxl-lightning-cpu":   # last resort: runner CPU, slow but always available
        from . import stills_api
        png = stills_api._lightning(prompt, w, h, seed)
        return _png("image/png", png)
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
    acct, token, hf = env.get("CF_ACCOUNT_ID", ""), env.get("CF_API_TOKEN", ""), env.get("HF_TOKEN", "")
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    w, h = int(spec.get("width", 720)), int(spec.get("height", 1280))
    rep, order = [], [m for m in (chain or CHAIN) if (m.startswith("@cf/") and acct and token) or (m == "hf-flux-schnell" and hf)
                      or m in ("sdxl-lightning-cpu", "pollinations-flux")]   # engine without its secret is skipped, never a blind 404
    if not order:
        raise RuntimeError("no engine available: set CF_ACCOUNT_ID+CF_API_TOKEN or HF_TOKEN")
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
                    png, size = one(m, it["prompt"], w, h, int(spec.get("steps", 4)), int(spec.get("seed", 7)) + i, acct, token, post, hf)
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
