"""Reconstruct the six-second B601 demo in docs/results.md using only Python 3.12."""

import argparse
import csv
import json
import math
import xml.etree.ElementTree as ET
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


def analyze(folder, urdf):
    run = json.loads((folder / "run.json").read_text())
    scene = json.loads((folder / "scene.json").read_text())
    if not run["demo"] or run["hz"] != 240 or scene["interval"] != 6:
        raise ValueError("Use Grasp-Demo with a six-second interval.")
    model = dict(centers(urdf, scene))
    total = sum(mass for mass, _ in model.values())
    frames = {}
    with (folder / "motion.csv").open(newline="") as stream:
        for row in csv.DictReader(stream):
            if row["round"] != "1":
                break
            frames.setdefault(float(row["time_s"]), {})[row["body"]] = row
    if set(frames) != {i / 60 for i in range(361)} or any(
        frame.keys() != model.keys() for frame in frames.values()
    ):
        raise ValueError("Expected a complete first round with the pinned B601-RS model.")

    target = frames[0][TARGET]
    initial = velocity(target)
    final = velocity(frames[6][TARGET])
    print(folder, scene["demo_mount"], target["shape"], "seed", scene["seed"])
    print(f"Speed at 6 s (m/s): {math.hypot(*final):.6f}")
    print(f"Net target impulse (mN s): {1000 * MASS * math.dist(initial, final):.4f}")
    reference = relative(frames[1.6])
    drift = max(
        math.dist(reference, relative(frame))
        for t, frame in frames.items()
        if 1.6 <= t <= 3.1
    )
    print(f"Peak hand-frame change from 1.6 to 3.1 s (mm): {1000 * drift:.4f}")
    start = frames[4][TARGET]
    prediction = add(position(start), velocity(start), 2)
    error = math.dist(prediction, position(frames[6][TARGET]))
    print(f"Coast prediction error at 6 s (mm): {1000 * error:.5f}")
    change = max(
        math.dist(velocity(start), velocity(frame[TARGET]))
        for t, frame in frames.items()
        if t >= 4
    )
    print(f"Peak velocity change from 4 to 6 s (mm/s): {1000 * change:.6f}")

    if scene["demo_mount"] != "fixed":
        origin = center_of_mass(frames[0], model, total)
        # All arm links and the optional carrier start at rest.
        residual = max(
            math.dist(center_of_mass(frame, model, total), add(origin, initial, t * MASS / total))
            for t, frame in frames.items()
        )
        print(f"Predicted COM travel (mm): {6000 * MASS * math.hypot(*initial) / total:.4f}")
        print(f"Peak COM residual (mm): {1000 * residual:.5f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("urdf", type=Path, help="Verified B601-RS URDF from assets.py")
    parser.add_argument("folder", type=Path, help="Headless run folder containing motion.csv")
    args = parser.parse_args()
    analyze(args.folder, args.urdf)
