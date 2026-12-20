"""Interactive and unattended sessions use the same fixed-step PhysX loop."""

import csv
import math
import random
from pathlib import Path

import omni.physx
import omni.usd
from pxr import Gf, PhysxSchema, Usd
from pxr import UsdGeom as G
from pxr import UsdPhysics as P

import cabin
from geometry import (
    X,
    Y,
    Z,
    box,
    color,
    dynamic,
    group,
    physical_material,
    rot,
    solid,
)
from intercept import Catcher, incoming, sample_round
from robot import HOME, install, roll_wrist
from settings import GRAVITY, centers, population, validate

HZ = 240
CONTROL_STRIDE = 2  # 120 Hz
CSV_STRIDE = 4  # 60 Hz

COLUMNS = [
    "time_s",
    "round",
    "shape",
    "rgb",
    "launch_speed_m_s",
    "body",
    "x_m",
    "y_m",
    "z_m",
    "qw",
    "qx",
    "qy",
    "qz",
    "vx_m_s",
    "vy_m_s",
    "vz_m_s",
    "wx_rad_s",
    "wy_rad_s",
    "wz_rad_s",
    *[f"joint{i}_rad" for i in range(1, 7)],
    "left_m",
    "right_m",
    "approach_sector",
]


def object_body(stage, path, o, orientation=None):
    roll, pitch, yaw = o["rpy"]
    q = orientation if orientation is not None else rot(Z, yaw) * rot(Y, pitch) * rot(X, roll)
    body = group(stage, path, o["position"], q)
    rb = dynamic(body, o["mass"])
    rb.CreateVelocityAttr(Gf.Vec3f(*o["velocity"]))
    rb.CreateAngularVelocityAttr(Gf.Vec3f(*[math.degrees(a) for a in o["omega"]]))
    d = o["size"]
    kind = o["shape"]
    if kind in ("Cube", "Cuboid"):
        size = (d, d, d) if kind == "Cube" else (1.5 * d, 0.82 * d, 0.61 * d)
        geom = box(stage, path + "/Body", (0, 0, 0), size)
    else:
        primitive = getattr(G, kind).Define(stage, path + "/Body")
        primitive.CreateRadiusAttr(d / 2)
        if kind != "Sphere":
            primitive.CreateHeightAttr(d)
        geom = primitive.GetPrim()
    solid(geom)
    name = body.GetName()
    color(stage, geom, "Tint" + name, o["color"], 0.13, 0.34)
    physical_material(stage, geom, "/World/Looks/Contact" + name, o["friction"], o["bounce"])


def state(prim):
    mat = G.Xformable(prim).ComputeLocalToWorldTransform(0)
    q = mat.ExtractRotationQuat()
    api = P.RigidBodyAPI(prim)
    v = api.GetVelocityAttr().Get()
    w = api.GetAngularVelocityAttr().Get()
    return [*mat.ExtractTranslation(), q.GetReal(), *q.GetImaginary(), *v, *map(math.radians, w)]


class Lab:
    def __init__(self, app, urdf, out):
        self.app = app
        self.urdf = urdf
        self.out = Path(out)
        self.out.mkdir(parents=True, exist_ok=True)
        self.ctx = omni.usd.get_context()
        self.phys = omni.physx.get_physx_interface()
        self.sim = omni.physx.get_physx_simulation_interface()
        self.attached = False
        self.playing = False
        self.file = None
        self.frame = 0
        self.empty = cabin.create(Usd.Stage.CreateInMemory())
        self.empty.GetRootLayer().Export(str(self.out / "ZG-Lab-01.usdc"))

    def close(self):
        self.playing = False
        self.stop_csv()
        if self.attached:
            self.sim.detach_stage()
            self.attached = False
            self.catchers = []
            self.bodies = []
            self.drives = []
            self.states = []
            self.stage = None

    def reset(self, config, demo=False):
        c = validate(dict(config))
        if demo:
            c.update(robots=1, mount=c["demo_mount"], count=0, objects=[], gravity="Zero")
        objects = list(population(c))
        if c["robots"] and self.urdf is None:
            raise ValueError("Start with robot assets enabled to add a B601.")
        self.close()
        self.round = 1
        self.template = None
        self.previous = {}
        self.hands = []
        if not self.ctx.get_stage():
            self.ctx.new_stage()
        else:
            self.ctx.get_stage().GetSessionLayer().Clear()
        stage = self.stage = self.ctx.get_stage()
        stage.GetRootLayer().TransferContent(self.empty.GetRootLayer())
        self.config = c
        self.demo = demo
        self.frame = 0
        self.targets = []
        self.drives = []
        self.states = []
        scene = P.Scene.Define(stage, "/World/Physics")
        g = GRAVITY[c["gravity"]]
        scene.CreateGravityMagnitudeAttr(float(c["custom_g"] if g is None else g))
        scene.CreateGravityDirectionAttr(Gf.Vec3f(*c["direction"]).GetNormalized())
        api = PhysxSchema.PhysxSceneAPI.Apply(scene.GetPrim())
        api.CreateTimeStepsPerSecondAttr(HZ)
        api.CreateEnableGPUDynamicsAttr(False)
        api.CreateBroadphaseTypeAttr("MBP")
        api.CreateSolverTypeAttr("TGS")
        physical_material(
            stage, stage.GetPrimAtPath("/World/Cabin/Boundaries"), "/World/Looks/Wall", 0.55, 0.45
        )
        for n, center in enumerate(centers(c)):
            pt, q = install(
                stage,
                self.urdf,
                n,
                c["mount"],
                center,
                c["carrier_mass"],
                c["carrier_inertia"],
                HOME,
            )
            self.hands.append((pt, q))
            self.targets.append(HOME.copy())
            drives, states = [], []
            for i in range(8):
                name = f"joint{i + 1}" if i < 6 else f"gripper_joint{i - 5}"
                joint = stage.GetPrimAtPath(f"/World/Arm{n}/{name}")
                key = "angular" if i < 6 else "linear"
                drives.append(P.DriveAPI.Get(joint, key).GetTargetPositionAttr())
                states.append(PhysxSchema.JointStateAPI.Get(joint, key).GetPositionAttr())
            self.drives.append(drives)
            self.states.append(states)
        if demo:
            self.template = Usd.Stage.CreateInMemory()
            self.template.GetRootLayer().TransferContent(stage.GetRootLayer())
        self.build_objects(objects)
        self.attach()

    def build_objects(self, objects):
        stage = self.stage
        c = self.config
        self.items = {}
        if self.demo:
            spec, rng = sample_round(c, self.round, self.previous)
            pt, q = roll_wrist(stage, spec["roll"])
            self.states[0][5].Set(spec["roll"])
            self.target(0, 5, spec["roll"])
            self.previous = incoming(spec, pt, q, rng, True)
            self.items["/World/Target"] = self.previous
            object_body(stage, "/World/Target", self.previous, q)
            print(
                "ROUND",
                self.round,
                spec["shape"],
                spec["sector"],
                spec["color"],
                round(spec["speed"], 5),
                spec["position"],
                flush=True,
            )
        for i, item in enumerate(objects):
            rot = None
            idx = i - len(c["objects"])
            if c["spawn"] == "Near jaws" and 0 <= idx < len(self.hands):
                pt, rot = self.hands[idx]
                item.update(speed=c["speed"], spin=c["spin"])
                incoming(item, pt, rot, random.Random(c["seed"] + idx), False)
            path = f"/World/Object{i:03d}"
            self.items[path] = item
            object_body(stage, path, item, rot)
        self.catchers = []
        if self.demo or c["catch"] == "Auto":
            self.catchers = [
                Catcher(self, i, list(self.items.items())) for i in range(len(self.hands))
            ]
        self.bodies = [p for p in stage.Traverse() if p.HasAPI(P.RigidBodyAPI)]

    def attach(self):
        stage = self.stage
        for _ in range(3 if self.round == 1 else 1):
            self.app.update()
        if not self.sim.attach_stage(self.ctx.get_stage_id()):
            raise RuntimeError("Could not attach the scene to PhysX")
        self.attached = True
        # Set initial velocities after attaching to a stopped Kit timeline.
        for path in self.items:
            rb = P.RigidBodyAPI(stage.GetPrimAtPath(path))
            for attr in (rb.GetVelocityAttr(), rb.GetAngularVelocityAttr()):
                value = attr.Get()
                attr.Set(Gf.Vec3f(0))
                self.sim.flush_changes()
                attr.Set(value)
        self.sim.flush_changes()

    def next_round(self):
        # Keep the same viewport and recording. Restore only the clean physics
        # scene; no repeated mesh downloads or reconstruction of the robot.
        self.sim.detach_stage()
        self.attached = False
        self.round += 1
        self.stage.GetRootLayer().TransferContent(self.template.GetRootLayer())
        self.targets[0] = HOME.copy()
        self.build_objects([])
        self.attach()

    def initial_view(self):
        c = self.config
        if self.demo:
            return "Grip" if c["mount"] == "fixed" else "Bench"
        near = c["spawn"] == "Near jaws" and c["robots"] == 1 and c["count"] == 1
        return "Grip" if near else "Overview"

    def base_motion(self, arm):
        """Displacement (mm) and shortest rotation (degrees) since the round began."""
        base = self.stage.GetPrimAtPath(f"/World/Arm{arm}/base_link")
        pose = G.Xformable(base).ComputeLocalToWorldTransform(0)
        displacement = math.dist(pose.ExtractTranslation(), centers(self.config)[arm])
        q = pose.ExtractRotationQuat()
        angle = 2 * math.atan2(q.GetImaginary().GetLength(), abs(q.GetReal()))
        return 1000 * displacement, math.degrees(angle)

    def target(self, n, j, value):
        self.targets[n][j] = value
        self.drives[n][j].Set(float(value))
        if j == 6:
            self.drives[n][7].Set(float(value))

    def step(self, steps=1):
        if not self.attached:
            raise RuntimeError("Reset the scene before stepping")
        period = round(self.config["interval"] * HZ)
        for _ in range(steps):
            if self.demo and self.frame and self.frame % period == 0:
                self.next_round()
            t = self.frame / HZ
            if self.catchers and self.frame % CONTROL_STRIDE == 0:
                if self.frame:
                    self.phys.update_transformations(False, True, True, False)
                for ctrl in self.catchers:
                    ctrl.update(t)
            self.sim.simulate(1 / HZ, t)
            self.sim.fetch_results()
            self.frame += 1
            capture = self.file and self.frame % CSV_STRIDE == 0
            if capture or _ == steps - 1:
                self.phys.update_transformations(False, True, True, False)
                if capture:
                    self.sample()

    def start_csv(self, path):
        self.stop_csv()
        # Recording spans multiple frames. stop_csv closes it on reset, stop or exit.
        self.file = Path(path).open("x", newline="", encoding="utf-8")  # noqa: SIM115
        self.writer = csv.writer(self.file)
        self.writer.writerow(COLUMNS)
        self.sample()

    def sample(self):
        angles = [
            [math.radians(a.Get()) if i < 6 else a.Get() for i, a in enumerate(attrs)]
            for attrs in self.states
        ]
        for body in self.bodies:
            parent = body.GetParent().GetName()
            joints = angles[int(parent[3:])] if parent.startswith("Arm") else [""] * 8
            path = str(body.GetPath())
            item = self.items.get(path, {})
            self.writer.writerow(
                [
                    self.frame / HZ,
                    self.round,
                    item.get("shape", ""),
                    str(item.get("color", "")),
                    item.get("speed", ""),
                    path,
                    *state(body),
                    *joints,
                    item.get("sector", ""),
                ]
            )
        self.file.flush()

    def stop_csv(self):
        if self.file:
            self.file.close()
            self.file = None
