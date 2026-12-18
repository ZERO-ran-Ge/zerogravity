"""Validate configuration before replacing a running scene."""

import json
import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEFAULT = json.loads((ROOT / "configs/default.json").read_text())
GRAVITY = {"Zero": 0.0, "Moon": 1.62, "Mars": 3.71, "Earth": 9.81, "Custom": None}
MOUNTS = ["fixed", "free", "carrier"]
SHAPES = ["Mixed", "Sphere", "Cube", "Cuboid", "Cylinder", "Capsule", "Cone"]
COLORS = {
    "Orange": [0.94, 0.16, 0.028],
    "Teal": [0.018, 0.55, 0.49],
    "Blue": [0.02, 0.18, 0.88],
    "Gold": [1.0, 0.59, 0.022],
    "Red": [0.83, 0.023, 0.061],
    "Violet": [0.44, 0.06, 0.85],
}


def load(path):
    return validate({**DEFAULT, **json.loads(Path(path).read_text(encoding="utf-8-sig"))})


def check(ok, message):
    if not ok:
        raise ValueError(message)


def number(x, a, b):
    return type(x) in (int, float) and a <= x <= b


def vector(v, a, b):
    return isinstance(v, list) and len(v) == 3 and all(number(x, a, b) for x in v)


def validate(c):
    check(set(c) == set(DEFAULT), "Check the configuration keys")
    for key, options in [
        ("mount", MOUNTS),
        ("demo_mount", MOUNTS),
        ("spawn", ["Near jaws", "Cabin"]),
        ("catch", ["Auto", "Manual"]),
        ("shape", SHAPES),
        ("gravity", GRAVITY),
        ("color", ["Mixed", *COLORS]),
    ]:
        check(c[key] in options, "Unknown " + key)
    for key, a, b in [("robots", 0, 4), ("count", 0, 100), ("seed", 0, 2147483647)]:
        check(type(c[key]) is int and a <= c[key] <= b, f"{key} must be {a} to {b}")
    for key, a, b in [
        ("custom_g", 0, 50),
        ("demo_min", 0.04, 0.22),
        ("demo_max", 0.04, 0.22),
        ("interval", 6, 60),
        ("carrier_mass", 1, 500),
        ("speed", 0, 3),
        ("spin", 0, 20),
        ("friction", 0, 2),
        ("bounce", 0, 1),
        ("size", 0.02, 0.35),
        ("mass", 0.005, 50),
    ]:
        check(number(c[key], a, b), f"{key} must be {a} to {b}")
    check(c["demo_min"] <= c["demo_max"], "Demo minimum exceeds maximum")
    d = c["direction"]
    check(vector(d, -100, 100) and math.hypot(*d) > 1e-6, "Supply a nonzero gravity direction")
    i = c["carrier_inertia"]
    check(
        vector(i, 0.001, 500) and 2 * max(i) < sum(i),
        "Use positive principal moments satisfying the triangle inequality",
    )
    check(
        isinstance(c["objects"], list) and len(c["objects"]) + c["count"] <= 100,
        "Limit: 100 bodies",
    )
    for ob in c["objects"]:
        check(
            isinstance(ob, dict)
            and set(ob)
            <= {
                "shape",
                "color",
                "position",
                "velocity",
                "omega",
                "rpy",
                "size",
                "mass",
                "friction",
                "bounce",
            },
            "Unknown body property",
        )
        check(
            ob.get("shape") in SHAPES[1:] and vector(ob.get("position"), -3, 3),
            "Specify shape and position",
        )
        check(vector(ob.get("color"), 0, 1), "Set RGB values in 0..1")
        for k, b in [("velocity", 3), ("omega", 20), ("rpy", 360)]:
            check(vector(ob.get(k, [0, 0, 0]), -b, b), "Invalid " + k)
        for k, a, b in [
            ("size", 0.02, 0.35),
            ("mass", 0.005, 50),
            ("friction", 0, 2),
            ("bounce", 0, 1),
        ]:
            check(number(ob.get(k, c[k]), a, b), "Invalid body " + k)
    return c


def centers(c):
    n = c["robots"]
    if n == 1:
        return [(-0.26, 0, -0.37)]
    return [
        (-0.26, y, -0.37)
        for y in {0: [], 2: [-0.87, 0.87], 3: [-1.55, 0, 1.55], 4: [-2.1, -0.7, 0.7, 2.1]}[n]
    ]


def population(c):
    rng = random.Random(c["seed"])
    placed = []

    def clear(pos, r):
        x, y, z = map(abs, pos)
        if x + r > 1.90 or y + r > 2.77 or z + r > 1.44 or x + z + 1.42 * r > 2.883:
            return False
        for a, b, h in centers(c):
            if math.dist(pos, (a, b, h)) < 0.85 + r or (
                c["mount"] == "fixed" and math.hypot(pos[0] - a, pos[1] - b) < r + 0.17
            ):
                return False
        return all(math.dist(pos, p) > r + other + 0.01 for p, other in placed)

    def velocity(speed):
        v = [rng.gauss(0, 1) for _ in range(3)]
        return [speed * t / math.hypot(*v) for t in v]

    for i in range(len(c["objects"]) + c["count"]):
        explicit = i < len(c["objects"])
        item = c["objects"][i] if explicit else {}
        body = {
            k: item.get(k, c[k]) for k in ["shape", "size", "mass", "bounce", "friction", "color"]
        }
        if body["shape"] == "Mixed":
            body["shape"] = rng.choice(SHAPES[1:])
        if isinstance(body["color"], str):
            key = body["color"]
            body["color"] = COLORS[key if key != "Mixed" else rng.choice(list(COLORS))]
        r = body["size"] * (0.5 if body["shape"] == "Sphere" else 1.06)
        if explicit:
            pos = item["position"]
            check(clear(pos, r), f"Object {i} overlaps a reserved region")
        else:
            for _ in range(500):
                pos = [rng.uniform(-b, b) for b in [1.57, 1.97, 1.16]]
                if clear(pos, r):
                    break
            else:
                raise ValueError("Too crowded. Reduce size or count.")
        placed.append((pos, r))
        yield dict(
            body,
            position=pos,
            velocity=item.get("velocity", [0] * 3) if explicit else velocity(c["speed"]),
            omega=item.get("omega", [0] * 3) if explicit else velocity(c["spin"]),
            rpy=item.get("rpy", [0] * 3)
            if explicit
            else [rng.uniform(-180, 180) for _ in range(3)],
        )
