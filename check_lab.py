"""In-engine regression checks. Execute with python run.py --test."""

import csv
import json
import math
import time

from pxr import Gf, Usd
from pxr import UsdGeom as G
from pxr import UsdPhysics as P

from lab import HZ, state
from settings import DEFAULT, GRAVITY, MOUNTS, ROOT, load


def verify(lab, app, output, capture):
    dest = output / time.strftime("checks-%Y%m%d-%H%M%S")
    dest.mkdir()
    results = {}

    def body(name):
        return state(lab.stage.GetPrimAtPath("/World/" + name))

    def record(key, ok, value):
        results[key] = {"pass": bool(ok), "measured": value}
        print("CHECK", key, results[key], flush=True)
        (dest / "checks.json").write_text(json.dumps(results, indent=2))

    def com():
        center = Gf.Vec3d(0)
        total = 0
        for link in lab.bodies:
            m = P.MassAPI(link)
            scalar = m.GetMassAttr().Get()
            tf = G.Xformable(link).ComputeLocalToWorldTransform(0)
            center += tf.Transform(Gf.Vec3d(m.GetCenterOfMassAttr().Get())) * scalar
            total += scalar
        return list(center / total)

    def shot(view, label):
        capture(app, dest / (label + ".png"), view)

    blank = Usd.Stage.Open(str(output / "ZG-Lab-01.usdc"))
    record(
        "cabin",
        not any(p.HasAPI(P.RigidBodyAPI) for p in blank.Traverse()),
        len(list(blank.Traverse())),
    )
    shot("Overview", "overview")
    shot("Bench", "bench")
    shot("Arm0/gripper_end/Wrist", "wrist")
    positions = [body(f"Object{i:03d}")[:3] for i in range(lab.config["count"])]
    lab.step(48)
    distances = [math.dist(body(f"Object{i:03d}")[:3], p) for i, p in enumerate(positions)]
    record("initial drift", min(distances) > 0.01, distances)
    lab.step(4 * HZ - 48)
    ctrl = lab.catchers[0]
    error = ctrl.local(lab.stage.GetPrimAtPath("/World/Object000"))[0].GetLength()
    record(
        "lab active grasp",
        ctrl.phase == "Holding" and error < 0.012 and abs(ctrl.yaw) > 0.2,
        [ctrl.trigger, ctrl.phase, ctrl.yaw, error],
    )
    shot("Grip", "lab-hold")
    trigger = ctrl.trigger
    lab.reset(dict(DEFAULT, speed=0.16))
    lab.step(4 * HZ)
    faster = lab.catchers[0]
    record(
        "lab speed response",
        faster.phase == "Holding" and faster.trigger < trigger - 0.25,
        [trigger, faster.trigger],
    )
    lab.reset(dict(DEFAULT, speed=0.0))
    lab.step(2 * HZ)
    record(
        "no blind closure",
        lab.catchers[0].trigger is None and lab.states[0][6].Get() > 0.035,
        lab.states[0][6].Get(),
    )
    lab.reset(dict(DEFAULT, catch="Manual"))
    lab.step(2 * HZ)
    record(
        "manual override",
        not lab.catchers and lab.states[0][6].Get() > 0.035,
        lab.states[0][6].Get(),
    )
    base = dict(DEFAULT, robots=0, count=0)
    for label, g in GRAVITY.items():
        ob = {"shape": "Sphere", "position": [0, 0, 0.6], "color": [1, 0, 0], "size": 0.1}
        lab.reset(dict(base, gravity=label, custom_g=2.0, objects=[ob]))
        lab.step(HZ // 4)
        z = body("Object000")[2]
        record(label, abs(z - (0.6 - (2 if g is None else g) / 32)) < 0.009, z)
        if label == "Earth":
            lab.step(HZ)
            z = body("Object000")[2]
            record("floor", -1.455 < z < -0.8, z)
    lab.reset(load(ROOT / "configs/collision.json"))
    lab.step(3 * HZ)
    a, b = body("Object000")[7], body("Object001")[7]
    record("impact", a < 0 < b and abs(0.4 * a + 0.7 * b + 0.09) < 0.003, [a, b])
    lab.reset(dict(base, objects=[ob], gravity="Custom", custom_g=2.0, direction=[1, 0, 0]))
    lab.step(60)
    x = body("Object000")[0]
    record("horizontal gravity", abs(x - 0.0625) < 0.002, x)
    lab.reset(dict(base, objects=[dict(ob, position=[1.65, 0, 0], velocity=[1.0, 0, 0])]))
    lab.step(HZ // 2)
    vx = body("Object000")[7]
    record("side wall", vx < 0, vx)
    for mode in ["fixed", "free", "carrier"]:
        lab.reset(dict(base, robots=1, mount=mode))
        center = com()
        lab.target(0, 0, 30.0)
        for _ in range(10):
            lab.step(36)
            app.update()
        theta = lab.states[0][0].Get()
        pose = body("Arm0/base_link")
        change = math.dist(com(), center)
        record(
            mode,
            abs(theta - 30) < 2
            and (
                abs(pose[6]) < 0.001 if mode == "fixed" else abs(pose[6]) > 0.01 and change < 0.005
            ),
            [theta, pose[6], change],
        )
    lab.reset(dict(base, robots=2, mount="free"))
    lab.step(20)
    record("two arms", len(lab.bodies) == 20, len(lab.bodies))
    shot("Side", "pair")
    lab.reset(DEFAULT, True)
    from panel import Panel

    ui_panel = Panel(lab, True)
    ui_panel.config = DEFAULT.copy()
    ui_panel.sync()
    ui_panel.update()
    lab.start_csv(dest / "demo.csv")
    start = body("Target")
    interval = round(lab.config["interval"] * HZ)
    spec = lab.previous
    shot("Grip", "incoming")
    lab.step(HZ)
    incoming = body("Target")
    record(
        "incoming free drift",
        abs(math.dist(incoming[:3], start[:3]) - spec["speed"]) < 0.001
        and math.dist(start[7:10], incoming[7:10]) < 0.001,
        [start[:3], incoming[:3], incoming[7:10]],
    )
    lab.step(round(0.58 * HZ))
    caught = body("Target")
    lab.step(round(1.56 * HZ))
    end = body("Target")
    left, right = body("Arm0/gripper_left"), body("Arm0/gripper_right")
    center = [(a + b) / 2 for a, b in zip(left[:3], right[:3])]
    record(
        "contact transport",
        math.dist(caught[:3], end[:3]) > 0.13
        and math.dist(end[:3], center) < 0.033
        and math.hypot(*caught[7:10]) < 0.01,
        [caught[:3], end[:3], math.dist(end[:3], center)],
    )
    ui_panel.show_pose()
    ui_panel.update()
    shot("Grip", "grasp")
    import omni.appwindow
    import omni.kit.renderer.capture as cap

    cap.acquire_renderer_capture_interface().capture_next_frame_swapchain_to_file(
        str(dest / "window.png"), omni.appwindow.get_default_app_window()
    )
    for _ in range(20):
        app.update()
    from omni import ui

    print(
        "WINDOWS",
        [(w.title, w.visible) for w in ui.Workspace.get_windows() if w.visible],
        flush=True,
    )
    lab.step(4 * HZ - lab.frame)
    released = body("Target")
    lab.step(interval - lab.frame)
    final = body("Target")

    travel = math.dist(final[:3], released[:3])
    record(
        "outgoing free drift",
        travel > 0.25
        and math.dist(released[7:10], final[7:10]) < 0.001
        and math.dist(final[:3], body("Arm0/gripper_left")[:3]) > 0.15
        and math.dist(final[:3], body("Arm0/gripper_right")[:3]) > 0.15,
        [travel, released[7:10], final[7:10]],
    )
    shot("Grip", "outgoing")
    lab.step(1)
    spec2 = lab.previous
    record(
        "randomized reset",
        lab.round == 2
        and all(spec[k] != spec2[k] for k in ["shape", "color", "speed", "position"]),
        [spec["shape"], spec2["shape"], spec["speed"], spec2["speed"]],
    )
    lab.step(interval - 1)
    lab.stop_csv()
    record("repeat release", lab.catchers[0].phase == "Released", lab.catchers[0].phase)
    with (dest / "demo.csv").open() as f:
        rows = list(csv.DictReader(f))
    record(
        "csv",
        len(rows) == (2 * interval // 4 + 1) * 11
        and float(rows[-1]["time_s"]) == 2 * interval / HZ
        and rows[-1]["round"] == "2"
        and {row["approach_sector"] for row in rows if row["body"] == "/World/Target"}
        == {spec["sector"], spec2["sector"]}
        and float(rows[-2]["joint1_rad"]) > 0.3
        and float(rows[-2]["left_m"]) > 0.032,
        len(rows),
    )
    record(
        "default fixed demo",
        lab.config["mount"] == "fixed" and max(lab.base_motion(0)) < 0.01,
        lab.base_motion(0),
    )
    # Verify actual world-space launch vectors for the four directions,
    # including the starts restored from the clean round template.
    launches = [spec, spec2]
    for _ in range(2):
        lab.step(1)
        launches.append(lab.previous)
        lab.step(interval - 1)
    axes = {"Above": (2, 1), "Below": (2, -1), "+Y": (1, 1), "-Y": (1, -1)}
    center = lab.hands[0][0]
    sectors = [item["sector"] for item in launches]
    valid = set(sectors) == set(axes)
    for item in launches:
        axis, sign = axes[item["sector"]]
        valid &= sign * (item["position"][axis] - center[axis]) > 0.04
        valid &= sign * item["velocity"][axis] < -0.6 * item["speed"]
        valid &= abs(math.hypot(*item["velocity"]) - item["speed"]) < 1e-6
    record("four incoming directions", valid, sectors)
    for mode in ("free", "carrier"):
        ui_panel.opts["demo_mount"][0].set_value(MOUNTS.index(mode))
        ui_panel.do("launch")
        lab.step(3 * HZ)
        distance, angle = lab.base_motion(0)
        ui_panel.update()
        ctrl = lab.catchers[0]
        error = ctrl.local(lab.stage.GetPrimAtPath("/World/Target"))[0].GetLength()
        record(
            "demo contact " + mode,
            ctrl.phase == "Carrying"
            and error < 0.012
            and distance > 1
            and angle > 1
            and not lab.stage.GetPrimAtPath("/World/Arm0/mount")
            and bool(lab.stage.GetPrimAtPath("/World/Arm0/Carrier")) == (mode == "carrier"),
            [ctrl.phase, error, distance, angle],
        )
        lab.step(interval - lab.frame)
        released = ctrl.local(lab.stage.GetPrimAtPath("/World/Target"))[0].GetLength()
        lab.step(1)
        record(
            "demo restart " + mode,
            released > 0.06
            and ctrl.phase == "Released"
            and lab.round == 2
            and lab.config["mount"] == mode
            and max(lab.base_motion(0)) < 0.1,
            [released, lab.round, lab.config["mount"], lab.base_motion(0)],
        )
    ui_panel.opts["demo_mount"][0].set_value(MOUNTS.index("fixed"))
    ui_panel.opts["interval"][0].set_value(7.0)
    for key in ("demo_min", "demo_max"):
        ui_panel.opts[key][0].set_value(0.12)
    ui_panel.do("launch")
    lab.step(7 * HZ)
    first = lab.round == 1 and lab.previous["speed"] == 0.12
    lab.step(1)
    record(
        "panel demo interval and speed",
        first and lab.playing and lab.round == 2 and lab.previous["speed"] == 0.12,
        [lab.round, lab.previous["speed"]],
    )
    ui_panel.do("reset")
    record(
        "independent bases",
        lab.playing
        and not lab.demo
        and lab.config["mount"] == "carrier"
        and ui_panel.read()["demo_mount"] == "fixed",
        lab.config["mount"],
    )
    for mount in MOUNTS:
        ui_panel.opts["mount"][0].set_value(MOUNTS.index(mount))
        ui_panel.do("launch")
        ui_panel.do("open")
        manual = lab.catchers[0].phase == "Manual"
        ui_panel.actions.extend(["pause", "reset"])
        ui_panel.update()
        for tick in range(80):
            if lab.playing:
                lab.step(12)
                ui_panel.show_pose()
            if tick % 10 == 0:
                app.update()
                ui_panel.update()
        ctrl = lab.catchers[0]
        offset = ctrl.local(lab.stage.GetPrimAtPath("/World/Object000"))[0].GetLength()
        record(
            "lab reset " + mount,
            manual
            and lab.playing
            and lab.frame == 4 * HZ
            and lab.config["mount"] == mount
            and ctrl.phase == "Holding"
            and offset < 0.012,
            [lab.frame, ctrl.phase, ctrl.trigger, offset],
        )
    ui_panel.opts["catch"][0].set_value(1)
    ui_panel.do("apply")
    paused = not lab.playing
    ui_panel.do("reset")
    record(
        "reset respects explicit manual",
        paused and lab.playing and not lab.catchers,
        [paused, lab.playing, lab.config["catch"]],
    )
    ui_panel.opts["catch"][0].set_value(0)
    ui_panel.opts["speed"][0].set_value(0.15)
    ui_panel.do("launch")
    record(
        "panel lab speed",
        not lab.demo and lab.playing and abs(math.hypot(*body("Object000")[7:10]) - 0.15) < 1e-5,
        body("Object000")[7:10],
    )
    print("PANEL", ui_panel.read(), flush=True)
    ui_panel.do("Free")
    for event in [
        "Wrist",
        "Bench",
        "Side",
        "Top",
        "Overview",
        "cut",
        "cut",
        "play",
        "open",
        "home",
        "pause",
    ]:
        ui_panel.do(event)
        app.update()
    config = ui_panel.read()
    ui_panel.path = dest / "test-scene.json"
    ui_panel.do("save")
    ui_panel.do("load")
    record("panel save/load", ui_panel.read() == config, ui_panel.read())
    ui_panel.config = dict(DEFAULT, robots=4, mount="carrier", count=6)
    ui_panel.sync()
    ui_panel.do("apply")
    ui_panel.do(3)
    ui_panel.knobs[0].set_value(12.0)
    lab.step(160)
    angle = lab.states[3][0].Get()
    record("four arms and manual controls", len(lab.bodies) == 50 and abs(angle - 12) < 1, angle)
    ui_panel.do("clear")
    record("clear bodies", len(lab.bodies) == 44, len(lab.bodies))
    ui_panel.window.destroy()
    if not all(v["pass"] for v in results.values()):
        raise RuntimeError("Review failing checks in " + str(dest))
    print("PASS", dest, flush=True)
