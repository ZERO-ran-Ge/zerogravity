"""Reconstruct the six-second B601 demo in docs/results.md using only Python 3.12."""

import argparse
import csv
import json
import math
import xml.etree.ElementTree as ET
from itertools import groupby
from pathlib import Path

TARGET = "/World/Target"
HAND = "/World/Arm0/gripper_end"
MASS = 0.075  # Demo target in intercept.sample_round, independent of Lab settings.


def vector(row, columns):
    return tuple(float(row[k]) for k in columns.split())


def position(row):
    return vector(row, "x_m y_m z_m")


def velocity(row):
    return vector(row, "vx_m_s vy_m_s vz_m_s")


def cross(a, b):
    x, y, z = a
    u, v, w = b
    return y * w - z * v, z * u - x * w, x * v - y * u


def rotate(row, v, inverse=False):
    """Rotate a vector by the normalized body-to-world quaternion or its inverse."""
    w, *xyz = vector(row, "qw qx qy qz")
    scale = 2 / (w * w + sum(a * a for a in xyz))
    a = cross(xyz, v)
    b = cross(xyz, a)
    sign = -1 if inverse else 1
    return tuple(x + scale * (sign * w * u + t) for x, u, t in zip(v, a, b))


def add(a, b, scale=1):
    """Return a + scale * b for vectors in the same frame."""
    return tuple(x + scale * y for x, y in zip(a, b))


def centers(urdf, scene):
    for link in ET.parse(urdf).findall("link"):
        mass = float(link.find("inertial/mass").get("value"))
        offset = tuple(map(float, link.find("inertial/origin").get("xyz").split()))
        yield "/World/Arm0/" + link.get("name"), (mass, offset)
    if scene["demo_mount"] == "carrier":
        yield "/World/Arm0/Carrier", (scene["carrier_mass"], (0, 0, 0))
    yield TARGET, (MASS, (0, 0, 0))


def center_of_mass(frame, model, total):
    result = (0, 0, 0)
    for name, (mass, offset) in model.items():
        row = frame[name]
        center = add(position(row), rotate(row, offset))
        result = add(result, center, mass / total)
    return result


def relative(frame):
    # The constant pinch offset cancels in differences between hand-frame positions.
    delta = add(position(frame[TARGET]), position(frame[HAND]), -1)
    return rotate(frame[HAND], delta, inverse=True)


def first_round(path, model):
    """Read a single complete round in recorder order, retaining one frame at a time."""
    with path.open(newline="") as stream:
        rows = csv.DictReader(stream)
        count = 0
        for (trial, t), group in groupby(rows, lambda r: (r["round"], float(r["time_s"]))):
            if trial != "1":
                break
            frame = {}
            for row in group:
                if row["body"] in frame:
                    raise ValueError(f"Duplicate body at {t} s")
                frame[row["body"]] = row
            if t != count / 60 or frame.keys() != model.keys():
                raise ValueError(f"Unexpected timestamp or bodies at {t} s")
            yield t, frame
            count += 1
    if count != 361:
        raise ValueError("Expected 361 samples in the first six-second round.")


def analyze(folder, urdf):
    run = json.loads((folder / "run.json").read_text())
    scene = json.loads((folder / "scene.json").read_text())
    if not run["demo"] or run["hz"] != 240 or scene["interval"] != 6:
        raise ValueError("Use Grasp-Demo with a six-second interval.")
    model = dict(centers(urdf, scene))
    total = sum(mass for mass, _ in model.values())
    floating = scene["demo_mount"] != "fixed"
    drift = change = residual = displacement = rotation = 0.0
    for t, frame in first_round(folder / "motion.csv", model):
        target = frame[TARGET]
        base = frame["/World/Arm0/base_link"]
        if t == 0:
            initial = velocity(target)
            shape = target["shape"]
            base_start = position(base)
            if floating:
                origin = center_of_mass(frame, model, total)

        # All three reference runs start with identity base orientation.
        displacement = max(displacement, math.dist(base_start, position(base)))
        w, *xyz = vector(base, "qw qx qy qz")
        rotation = max(rotation, 2 * math.atan2(math.hypot(*xyz), abs(w)))
        if floating:
            predicted = add(origin, initial, t * MASS / total)
            residual = max(residual, math.dist(center_of_mass(frame, model, total), predicted))
        if t == 1.6:
            reference = relative(frame)
        if 1.6 <= t <= 3.1:
            drift = max(drift, math.dist(reference, relative(frame)))
        if t == 4:
            coast = velocity(target)
            prediction = add(position(target), coast, 2)
        if t >= 4:
            change = max(change, math.dist(coast, velocity(target)))

    final = velocity(target)
    error = math.dist(prediction, position(target))
    print(folder, scene["demo_mount"], shape, "seed", scene["seed"])
    print(f"Peak base displacement (mm): {1000 * displacement:.2f}")
    print(f"Peak base rotation (deg): {math.degrees(rotation):.2f}")
    print(f"Speed at 6 s (m/s): {math.hypot(*final):.6f}")
    print(f"Net target impulse (mN s): {1000 * MASS * math.dist(initial, final):.4f}")
    print(f"Peak hand-frame change from 1.6 to 3.1 s (mm): {1000 * drift:.4f}")
    print(f"Coast prediction error at 6 s (mm): {1000 * error:.5f}")
    print(f"Peak velocity change from 4 to 6 s (mm/s): {1000 * change:.6f}")
    if floating:
        print(f"Predicted COM travel (mm): {6000 * MASS * math.hypot(*initial) / total:.4f}")
        print(f"Peak COM residual (mm): {1000 * residual:.5f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("urdf", type=Path, help="Verified B601-RS URDF from assets.py")
    parser.add_argument("folder", type=Path, help="Headless run folder containing motion.csv")
    args = parser.parse_args()
    analyze(args.folder, args.urdf)
