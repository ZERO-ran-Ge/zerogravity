"""Short-range, state-feedback interception. No object pose or velocity writes during motion."""

import math
import random

from pxr import UsdGeom as G
from pxr import UsdPhysics as P

from geometry import V, Z
from settings import COLORS

DEMO_SHAPES = ("Cube", "Cylinder", "Sphere", "Cuboid")


def approach(seed, index, previous):
    # Sample each quadrant once per block, without repeating across a boundary.
    rng = random.Random(f"{seed}/approach/{index}")
    sectors = {"Above": 0, "+Y": 90, "Below": 180, "-Y": -90}
    pool = previous.get("remaining") or list(sectors)
    sector = rng.choice([s for s in pool if s != previous.get("sector")])
    center = sectors[sector]
    roll = (center + rng.uniform(-32, 32) + 180) % 360 - 180
    return sector, max(-178.0, min(178.0, roll)), [s for s in pool if s != sector]


def sample_round(c, index, previous):
    rng = random.Random((c["seed"] << 32) + index)
    shape = rng.choice([s for s in DEMO_SHAPES if s != previous.get("shape")])
    color = rng.choice([v for v in COLORS.values() if v != previous.get("color")])
    v = rng.uniform(c["demo_min"], c["demo_max"])
    sector, roll, remaining = approach(c["seed"], index, previous)
    return {
        "sector": sector,
        "roll": roll,
        "remaining": remaining,
        "shape": shape,
        "color": color,
        "mass": 0.075,
        "size": 0.038,
        "speed": v,
        "spin": 0.0,
        "friction": 1.0,
        "bounce": 0.0,
    }, rng


def incoming(body, pt, q, rng, demo):
    # Keep the approach within the camera and the available opening. Vary the
    # intercept laterally, as well as the initial range and the approach vector.
    speed = body["speed"]
    span = 0.024 if demo else 0.014
    offset = rng.choice((-1, 1)) * rng.uniform(span * 0.45, span)
    if demo:
        # Limit the steering correction on fast passes and near vertical jaws.
        projection = math.cos(math.radians(body["roll"]))
        offset *= projection * abs(projection) * min(1.0, 0.11 / speed)
    aim = pt + q.Transform(V(rng.uniform(-0.002, 0.002), offset, 0))
    slope = rng.uniform(-0.12, 0.28) if demo else rng.uniform(-0.15, 0.15)
    normal = q.Transform(V(slope, rng.uniform(-0.07, 0.07), 1.0).GetNormalized())
    if demo:
        distance = rng.uniform(max(0.065, min(0.125, speed * 1.32)), min(0.162, speed * 2.12))
    else:
        distance = rng.uniform(0.108, 0.146)
    distance = max(distance, 1.3 * body["size"] + 0.03)
    body.update(
        position=list(aim + normal * distance),
        velocity=list(normal * (-speed)),
        omega=list(q.Transform(Z) * body["spin"]),
        rpy=[0, 0, 0],
    )
    return body


def gap(body):
    return body["size"] * (0.82 if body["shape"] == "Cuboid" else 1.0)


def ease(t):
    f = min(1.0, max(0.0, t))
    return f * f * (3.0 - 2.0 * f)


class Catcher:
    """Track the closest reachable approach, then use joint drives only."""

    def __init__(self, lab, arm, items):
        self.lab = lab
        self.arm = arm
        self.items = [
            (lab.stage.GetPrimAtPath(path), gap(body)) for path, body in items if gap(body) <= 0.064
        ]
        self.hand = lab.stage.GetPrimAtPath(f"/World/Arm{arm}/gripper_end")
        self.phase = "Watching"
        self.enabled = True
        self.trigger = None
        self.closest = None
        self.yaw = 0.0
        self.wrist = 0.0
        self.free = lab.config["mount"] == "free"
        # Wrist roll changes the projection of lateral motion onto the jaw axis.
        self.roll = lab.targets[arm][5]
        self.steering = math.cos(math.radians(self.roll))

    def local(self, prim):
        hand = G.Xformable(self.hand).ComputeLocalToWorldTransform(0)
        p = G.Xformable(prim).ComputeLocalToWorldTransform(0).ExtractTranslation()
        off = p - hand.Transform(V(-0.023, 0, 0))
        vel = V(P.RigidBodyAPI(prim).GetVelocityAttr().Get())
        inv = hand.ExtractRotationQuat().GetInverse()
        return inv.Transform(off), inv.Transform(vel)

    def update(self, t):
        if not self.enabled:
            return
        n = self.arm
        lab = self.lab
        if self.trigger is None:
            best = None
            for prim, width in self.items:
                d, v = self.local(prim)
                if d.GetLength() > 0.235 or d[2] < -0.009:
                    continue
                if v[2] < -0.001:
                    eta = d[2] / (-v[2])
                elif d.GetLength() < 0.012:
                    eta = 0.0
                else:
                    continue
                if not -0.04 <= eta <= 3.8:
                    continue
                intercept = d + v * eta
                if abs(intercept[0]) > 0.02 or abs(intercept[1]) > 0.062:
                    continue
                if best is None or eta < best[0]:
                    best = eta, intercept, prim, width, d
            if not best:
                self.phase = "Watching"
                return
            eta, p, prim, width, d = best
            self.phase = "Tracking"
            if self.free:
                # On a bare arm, base counter-rotation cancels most of joint 1.
                # Steer with the wrist instead, using the measured miss distance.
                rate = max(-0.38, min(0.38, p[1] * 42.0 * self.steering))
                self.wrist = max(-18.0, min(18.0, self.wrist + rate))
                lab.target(n, 4, self.wrist)
            else:
                rate = max(-0.12, min(0.12, -p[1] * 6.0 * self.steering))
                self.yaw = max(-10.0, min(10.0, self.yaw + rate))
                lab.target(n, 0, self.yaw)
            if eta > 0.222 or abs(p[1]) > 0.005 or abs(p[0]) > 0.012 or d.GetLength() > 0.06:
                return
            self.trigger = t
            self.closest = prim
            self.aperture = max(0.001, width / 2 - 0.002)
            self.phase = "Closing"
        age = t - self.trigger
        lab.target(n, 6, 0.037 - (0.037 - self.aperture) * ease(age / 0.265))
        if age < 0.48:
            return
        offset, _ = self.local(self.closest)
        if age < 1.95 and offset.GetLength() > 0.029:
            self.phase = "Miss"
            lab.target(n, 6, 0.045)
            self.enabled = False
            return
        self.phase = "Carrying"
        if self.free:
            # Extend the elbow to carry the target out of the finger opening.
            lab.target(n, 2, 128 + 24 * ease((age - 0.55) / 2.65))
        if lab.demo:
            # Clear the release path before lowering the arm. The nearest
            # horizontal jaw orientation keeps the required roll below 90 deg.
            level = max(-178.0, min(178.0, 180.0 * round(self.roll / 180.0)))
            lab.target(n, 5, self.roll + (level - self.roll) * ease((age - 0.48) / 1.48))
            lab.target(n, 0, self.yaw + 32 * ease((age - 0.55) / 2.65))
            if age >= 2.12:
                self.phase = "Released"
                lab.target(
                    n, 6, self.aperture + (0.047 - self.aperture) * ease((age - 2.12) / 0.24)
                )
                retract = ease((age - 2.37) / 0.63)
                lab.target(n, 1, 101 + 16 * retract)
                if self.free:
                    lab.target(n, 3, -23 - 20 * retract)
        else:
            lab.target(n, 0, self.yaw + 16 * ease((age - 0.55) / 1.6))
            if age > 2.3:
                self.phase = "Holding" if offset.GetLength() < 0.03 else "Miss"
                self.enabled = False
