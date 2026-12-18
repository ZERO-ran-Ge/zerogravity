"""B601-RS loader for the pinned SI-unit URDF. No ROS workspace required."""

import math
import xml.etree.ElementTree as ET

import numpy as np
from pxr import Gf, Vt
from pxr import UsdGeom as G
from pxr import UsdPhysics as P

from geometry import (
    I,
    V,
    X,
    Y,
    Z,
    box,
    camera,
    color,
    dynamic,
    group,
    physical_material,
    rot,
    solid,
)

HOME = [0.0, 101.0, 128.0, -23.0, 0.0, 0.0, 0.037]


def vec(tag, key):
    return V(*map(float, tag.get(key).split()))


def joint_frame(j):
    origin = j.find("origin")
    r, p, y = map(math.degrees, vec(origin, "rpy"))
    return vec(origin, "xyz"), rot(Z, y) * rot(Y, p) * rot(X, r)


def mesh(stage, path, source):
    tris = np.fromfile(source, dtype=np.dtype("3f4,(3,3)f4,u2"), offset=84)
    points = np.ascontiguousarray(tris["f1"].reshape(-1, 3))
    m = G.Mesh.Define(stage, path)
    m.CreateSubdivisionSchemeAttr("none")
    m.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(points))
    m.CreateFaceVertexCountsAttr(Vt.IntArray.FromNumpy(np.full(len(tris), 3, dtype=np.int32)))
    m.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(np.arange(len(points), dtype=np.int32)))
    return m.GetPrim()


def joint(stage, path, kind, parent, child, p, q=I, flip=False):
    axis = rot(X, 180) if flip else I
    j = kind.Define(stage, path)
    if parent:
        j.CreateBody0Rel().SetTargets([parent])
    j.CreateBody1Rel().SetTargets([child])
    j.CreateLocalPos0Attr(Gf.Vec3f(*p))
    j.CreateLocalRot0Attr(Gf.Quatf(q * axis))
    j.CreateLocalPos1Attr(Gf.Vec3f(0))
    j.CreateLocalRot1Attr(Gf.Quatf(axis))
    return j


def roll_wrist(stage, angle):
    """Rotate the unloaded demo wrist and its children before attaching PhysX."""
    root = "/World/Arm0/"
    wrist = stage.GetPrimAtPath(root + "link6")
    pivot = wrist.GetAttribute("xformOp:translate").Get()
    axis = wrist.GetAttribute("xformOp:orient").Get().Transform(-Z)
    rotation = rot(axis, angle)
    for name in ("link6", "gripper_end", "gripper_left", "gripper_right"):
        link = stage.GetPrimAtPath(root + name)
        pos = link.GetAttribute("xformOp:translate")
        ori = link.GetAttribute("xformOp:orient")
        pos.Set(pivot + rotation.Transform(pos.Get() - pivot))
        ori.Set(rotation * ori.Get())
    hand = stage.GetPrimAtPath(root + "gripper_end")
    q = hand.GetAttribute("xformOp:orient").Get()
    return hand.GetAttribute("xformOp:translate").Get() + q.Transform(V(-0.023, 0, 0)), q


def install(stage, urdf, index, mode, center, mass, inertia, home):
    root = f"/World/Arm{index}"
    group(stage, root)
    model = ET.parse(urdf)
    palette = {
        a.get("name"): list(map(float, a.find("color").get("rgba").split()[:3]))
        for a in model.findall("material")
    }
    base = root + "/base_link"
    frames = {"base_link": (V(*center), I)}
    if mode == "fixed":
        mount = joint(stage, root + "/mount", P.FixedJoint, None, base, center)
        P.ArticulationRootAPI.Apply(mount.GetPrim())
        height = center[2] + 1.48
        box(
            stage,
            root + "/Column",
            (center[0], center[1], center[2] - height / 2),
            (0.175, 0.225, height),
            "pearl",
            collide=True,
        )
        for i, h in enumerate((0.03, 0.065, height - 0.03)):
            box(
                stage,
                root + f"/Ring{i}",
                (center[0], center[1], center[2] - h),
                (0.184, 0.231, 0.017),
                "blue" if i == 1 else "steel",
                collide=True,
            )
    elif mode == "carrier":
        path = root + "/Carrier"
        body = group(stage, path, V(*center) - 0.11 * Z)
        dynamic(body, mass, tensor=np.diag(inertia))
        P.ArticulationRootAPI.Apply(body)
        box(stage, path + "/Hull", (0, 0, 0), (0.55, 0.43, 0.22), "white", collide=True)
        box(stage, path + "/Belt", (0, 0, -0.014), (0.552, 0.432, 0.047), "navy")
        for k in [-1, 1]:
            box(stage, path + f"/Rail{k + 1}", (k * 0.224, 0, 0.11), (0.032, 0.38, 0.005), "blue")
            box(
                stage, path + f"/Light{k + 1}", (k * 0.18, -0.218, 0), (0.098, 0.005, 0.012), "aqua"
            )
        joint(stage, root + "/attachment", P.FixedJoint, path, base, 0.11 * Z)
    # Position each body at a consistent nonzero articulation pose before startup.
    # Also set the reduced-coordinate joint state for PhysX.
    for j in model.findall("joint"):
        name = j.get("name")
        parent = j.find("parent").get("link")
        child = j.find("child").get("link")
        p, q = joint_frame(j)
        a, b = frames[parent]
        moving = j.get("type")
        axis = vec(j.find("axis"), "xyz")
        kind = {"revolute": P.RevoluteJoint, "prismatic": P.PrismaticJoint, "fixed": P.FixedJoint}[
            moving
        ]
        r = joint(
            stage,
            root + "/" + name,
            kind,
            root + "/" + parent,
            root + "/" + child,
            p,
            q,
            axis[2] < 0,
        )
        pos, ori = a + b.Transform(p), b * q
        if moving != "fixed":
            linear = moving == "prismatic"
            i = 6 if linear else int(name[-1]) - 1
            value = home[i]
            if linear:
                pos += ori.Transform(axis * value)
            else:
                ori = ori * rot(axis, value)
            limits = j.find("limit")
            unit = 1 if linear else 180 / math.pi
            r.CreateAxisAttr("Z")
            r.CreateLowerLimitAttr(float(limits.get("lower")) * unit)
            r.CreateUpperLimitAttr(float(limits.get("upper")) * unit)
            key = "linear" if linear else "angular"
            drive = P.DriveAPI.Apply(r.GetPrim(), key)
            drive.CreateTypeAttr("force")
            drive.CreateStiffnessAttr(3800.0 if linear else 7.0)
            drive.CreateDampingAttr(35.0 if linear else 0.38)
            drive.CreateMaxForceAttr(20.0 if linear else float(limits.get("effort")))
            drive.CreateTargetPositionAttr(value)
            from pxr import PhysxSchema

            state = PhysxSchema.JointStateAPI.Apply(r.GetPrim(), key)
            state.CreatePositionAttr(value)
            state.CreateVelocityAttr(0.0)
        frames[child] = pos, ori
    for link in model.findall("link"):
        name = link.get("name")
        path = root + "/" + name
        body = group(stage, path, *frames[name])
        if name == "base_link" and mode == "free":
            P.ArticulationRootAPI.Apply(body)
        inert = link.find("inertial")
        tensor = inert.find("inertia")
        matrix = np.array(
            [[float(tensor.get("i" + min(a, b) + max(a, b))) for b in "xyz"] for a in "xyz"]
        )
        dynamic(
            body, float(inert.find("mass").get("value")), vec(inert.find("origin"), "xyz"), matrix
        )
        for k, v in enumerate(link.findall("visual")):
            src = urdf.parent / v.find("geometry/mesh").get("filename")
            obj = mesh(stage, path + f"/Skin{k}", src)
            tag = v.find("material").get("name")
            color(
                stage,
                obj,
                tag,
                tuple(a**1.65 for a in palette[tag]),
                0.46 if "silver" in tag else 0.13,
                0.34,
            )
        if name in ("gripper_left", "gripper_right"):
            # Two simple proxies keep the finger pad and rear carriage separate.
            sign = 1 if name.endswith("left") else -1
            for k, (pos, size) in enumerate(
                [
                    ((0, -sign * 0.019, 0.006), (0.036, 0.044, 0.012)),
                    ((0, sign * 0.02, 0.016), (0.038, 0.037, 0.031)),
                ]
            ):
                pad = box(stage, path + f"/Pad{k}", pos, size, collide=True)
                G.Imageable(pad).MakeInvisible()
                physical_material(stage, pad, "/World/Looks/Grip", 1.0, 0.0)
        else:
            src = urdf.parent / link.find("collision/geometry/mesh").get("filename")
            hull = mesh(stage, path + "/Hull", src)
            G.Imageable(hull).MakeInvisible()
            solid(hull)
            P.MeshCollisionAPI.Apply(hull).CreateApproximationAttr("convexHull")
    camera(stage, root + "/gripper_end/Wrist", (-0.14, 0, 0.118), (-0.008, 0, 0), 18, Z)
    p, q = frames["gripper_end"]
    return p + q.Transform(V(-0.023, 0, 0)), q
