import base64
import io
import json

from PIL import Image

from scripts import cfimage


def _img():
    b = io.BytesIO()
    Image.new("RGB", (72, 128), "brown").save(b, "PNG")
    return b.getvalue()


def test_fallback_resume_and_names_engine(tmp_path):
    calls = []

    def post(url, tok, data, ct, timeout=0):
        calls.append(url)
        if "flux-2-dev" in url:
            raise RuntimeError("no access")
        return "application/json", json.dumps({"success": True, "result": {"image": base64.b64encode(_img()).decode()}}).encode()
    spec = {"width": 72, "height": 128, "prompts": [{"id": "a", "prompt": "x"}, {"id": "b", "prompt": "y"}]}
    env = {"CF_ACCOUNT_ID": "a", "CF_API_TOKEN": "t"}
    rep = cfimage.make(spec, tmp_path, env, post)
    assert rep[0]["model"].endswith("lucid-origin") and rep[0]["tried"]
    assert rep[1]["model"].endswith("lucid-origin") and not rep[1]["tried"]   # working engine stays first
    assert (tmp_path / "key_a.png").exists()
    n = len(calls)
    assert cfimage.make(spec, tmp_path, env, post)[0]["model"] == "cached" and len(calls) == n
