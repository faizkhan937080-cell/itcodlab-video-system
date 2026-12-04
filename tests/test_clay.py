"""Smoke test for scripts/clay: every character builds, stays human-sized, heads differ. Skips when bpy is missing."""
import pytest
bpy = pytest.importorskip("bpy")

def _dims(name):
    from scripts.clay import characters as C, scene as sc
    sc.reset(); C.build(name, 0, 0, yaw=0); bpy.context.view_layer.update()
    pts = [o.matrix_world @ __import__("mathutils").Vector(c) for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(name) and "_" in o.name or o.type == "MESH" for c in o.bound_box]
    zs = [p.z for p in pts]; return min(zs), max(zs)

@pytest.mark.parametrize("name", ["ramesh", "padosan", "chacha", "beti", "doctor"])
def test_character_builds_human_sized(name):
    lo, hi = _dims(name)
    assert -0.05 < lo < 0.05 and .8 < hi < 1.25

def test_heads_are_distinct():
    from scripts.clay import characters as C
    abcs = {tuple(s["H"]["abc"]) for s in C.SPECS.values()}
    assert len(abcs) == 5
