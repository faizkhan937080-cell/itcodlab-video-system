import copy
import json

from scripts import cutaway_check as c

EV = {"start": 0, "flood": 3.5, "wall": 10, "two": 12, "back": 17, "valves": 20, "flip": 24, "strings": 27, "starve": 31,
      "coronary": 34, "desync": 38, "node": 41, "count": 45, "life": 50, "closer": 54, "follow": 58, "end": 58}
PLAN = {"scenes": [{"template": "cutaway", "props": {"ev": EV, "end_s": 62}}]}


def test_heart_cutaway_plan_has_no_block():
    assert not [r for r in c.check_plan(PLAN) if r[1] == "BLOCK"]


def test_ventricle_pivot_at_centre_sinks_into_pedestal():
    spec = copy.deepcopy(c.load())
    spec["chambers"]["lv"]["pivot"] = "centre"
    res = c.check_plan(PLAN, spec)
    assert any("sinks" in m for _, v, ms in res if v == "BLOCK" for m in ms)


def test_tiny_object_blocks():
    spec = copy.deepcopy(c.load())
    for k in ("single", "rv", "lv", "ra", "la"):
        spec["chambers"][k]["r"] = [x * 0.3 for x in spec["chambers"][k]["r"]]
    assert any("too small" in m for _, v, ms in c.check_plan(PLAN, spec) for m in ms)


def test_person_walking_through_pedestal_blocks():
    spec = copy.deepcopy(c.load())
    spec["people"][0].update({"x0": -0.5, "x1": 0.5, "z": 0.2})
    assert any("through" in m for _, v, ms in c.check_plan(PLAN, spec) for m in ms)


def test_tsx_reads_the_spec_file():
    assert "cutaway/heart.json" in c.TSX.read_text(encoding="utf-8")
    json.loads(c.SPEC.read_text(encoding="utf-8"))
