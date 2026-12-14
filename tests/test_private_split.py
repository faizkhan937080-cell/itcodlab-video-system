"""Private split guard: the brain (rules, lessons, memory) and local secrets stay out of this public repo,
and no real token is committed in any tracked file. Patterns match real token shapes only, so env-var names,
detector regexes and this file itself do not trip them."""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = ["rulebooks/", "lessons/", "memory/", "CLAUDE.local.md", ".env", ".env.local"]

# Each prefix is split so this file never holds a prefix next to a token-shaped tail.
SECRET = re.compile("|".join([
    "KG" + r"AT_[A-Za-z0-9]{20,}",                  # Kaggle API token
    "GG" + r"LE_[A-Za-z0-9_\-]{20,}",               # Google key with GGLE_ prefix
    "AI" + r"za[0-9A-Za-z_\-]{35}",                 # Google API key
    "gh" + r"p_[A-Za-z0-9]{36}",                    # GitHub classic token
    "github" + r"_pat_[A-Za-z0-9_]{50,}",           # GitHub fine-grained token
    r"(?<![A-Za-z0-9_])" + "h" + r"f_[A-Za-z0-9]{30,}",   # Hugging Face token
    "-----BEGIN " + r"(?:[A-Z]+ )?" + "PRIVATE KEY-----" + r"(?:\s|\\n)+[A-Za-z0-9+/=]{40,}",  # header + key body
]))


def _git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def _tracked():
    return [p for p in _git("ls-files", "-z").split("\0") if p]


def test_private_brain_and_env_files_are_not_tracked():
    tracked = _tracked()
    for item in PRIVATE:
        hits = [p for p in tracked if (p.startswith(item) if item.endswith("/") else p == item or p.endswith("/" + item))]
        assert not hits, f"private item tracked in the public repo: {hits[:3]}"


def test_private_paths_are_gitignored():
    for item in PRIVATE:
        probe = item + "probe.md" if item.endswith("/") else item
        r = subprocess.run(["git", "check-ignore", "-q", probe], cwd=ROOT)
        assert r.returncode == 0, f"{item} is not in .gitignore, so it could be committed by mistake"


def test_detector_catches_real_shapes_and_ignores_names():
    fake = {"KG" + "AT_": "a1" * 16, "GG" + "LE_": "b2" * 12, "AI" + "za": "C" * 35, "gh" + "p_": "d4" * 18,
            "github" + "_pat_": "e5" * 30, "h" + "f_": "Fg" * 17}
    for prefix, tail in fake.items():
        assert SECRET.search(f"token = '{prefix}{tail}'"), prefix
    assert SECRET.search("-----BEGIN " + "RSA PRIVATE KEY-----\n" + "MIIEow" + "Ab9+" * 12)
    assert not SECRET.search("-----BEGIN " + "RSA PRIVATE KEY-----\n...")   # doc sample header, no key in it
    for harmless in ["HF_TOKEN", "hf_hub_download", "os.environ['GITHUB_TOKEN']", "AIza", "ghp_", "KGAT_ prefix"]:
        assert not SECRET.search(harmless), harmless


def test_no_real_secret_in_any_tracked_file():
    leaks = []
    for rel in _tracked():
        p = ROOT / rel
        if not p.is_file():
            continue
        data = p.read_bytes()
        if b"\0" in data[:4096]:
            continue                                   # binary file
        for m in SECRET.finditer(data.decode("utf-8", "replace")):
            leaks.append(f"{rel}: {m.group(0)[:6]}...")  # prefix only, never the value
    assert not leaks, f"possible real secret in tracked files: {leaks[:5]}"
