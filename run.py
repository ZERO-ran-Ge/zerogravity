"""Start the desktop lab or run an unattended experiment."""

import argparse
import importlib.metadata
import json
import secrets
import sys
import time
import traceback
from pathlib import Path

from assets import fetch
from settings import DEFAULT, MOUNTS, ROOT, load, validate


def arguments():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--version", action="version", version="zerogravity 0.1.0")
    p.add_argument("--config", type=Path, default=ROOT / "configs/default.json")
    p.add_argument("--output", type=Path, default=Path.home() / "zerogravity-runs")
    p.add_argument(
        "--no-robot", action="store_true", help="Skip asset retrieval and keep the cabin robot-free"
    )
    p.add_argument("--demo", action="store_true", help="Loop randomized zero-g interceptions")
    p.add_argument("--mount", choices=MOUNTS, help="Base mode for the selected lab or demo")
    p.add_argument("--speed", type=float, help="Lab speed, or a constant demo speed (m/s)")
    p.add_argument("--speed-min", type=float, dest="demo_min", help="Minimum demo speed (m/s)")
    p.add_argument("--speed-max", type=float, dest="demo_max", help="Maximum demo speed (m/s)")
    p.add_argument("--interval", type=float, help="Seconds per demo round (6 to 60)")
    p.add_argument("--seed", type=int, help="Reproduce an initial scene or demo sequence")
    p.add_argument(
        "--manual", action="store_true", help="Disable automatic interception in the lab"
    )
    p.add_argument("--headless", action="store_true")
    p.add_argument(
        "--seconds", type=float, help="Headless duration (default: 4 s or one demo round)"
    )
    p.add_argument("--capture", action="store_true", help="Write camera PNGs in headless mode")
    p.add_argument("--test", action="store_true", help="Run integration tests and quit")
    args = p.parse_args()
    if args.test:
        args.headless = True
    if args.test and args.demo:
        p.error("Use --test or --demo separately")
    if args.no_robot and (args.test or args.demo):
        p.error("This preset requires robot assets")
    if args.speed is not None and (args.demo_min is not None or args.demo_max is not None):
        p.error("Use --speed or a range, not both")
    if args.seconds is not None and not 0 < args.seconds <= 3600:
        p.error("Choose a duration in (0, 3600] seconds")
    args.output = args.output.expanduser().resolve()
    args.config = args.config.resolve()
    return args


def scene_config(a):
    """Apply CLI overrides before loading Kit. Tests always start from the reference scene."""
    if a.test:
        return DEFAULT.copy()
    c = load(a.config)
    for key in ("interval", "demo_min", "demo_max", "seed"):
        value = getattr(a, key)
        if value is not None:
            c[key] = value
    if a.demo and a.seed is None and a.config == ROOT / "configs/default.json":
        c["seed"] = secrets.randbits(31)
    if a.mount is not None:
        c["demo_mount" if a.demo else "mount"] = a.mount
    if a.speed is not None:
        if a.demo:
            c["demo_min"] = c["demo_max"] = a.speed
        else:
            c["speed"] = a.speed
    if a.manual:
        c["catch"] = "Manual"
    if a.no_robot:
        c["robots"] = 0
    return validate(c)


def set_view(name):
    from omni.kit.viewport.utility import get_active_viewport

    v = get_active_viewport()
    if v:
        v.camera_path = "/World/" + name if name != "Free" else "/OmniverseKit_Persp"
    return v


def capture(app, path, name):
    from omni.kit.viewport.utility import capture_viewport_to_file

    v = set_view(name)
    if not v:
        raise RuntimeError("No active viewport")
    v.set_texture_resolution((1600, 900))
    for _ in range(32):
        app.update()
    capture_viewport_to_file(v, file_path=str(path))
    for i in range(480):
        if i == 180:
            capture_viewport_to_file(v, file_path=str(path))
        time.sleep(0.005)
        app.update()
        if i >= 10 and path.exists() and path.stat().st_size > 1000:
            return
    raise RuntimeError("Viewport capture failed: " + str(path))


def main(app, a, c, urdf):
    import carb

    from lab import HZ, Lab

    settings = carb.settings.get_settings()
    for key in ("grid", "axis"):
        settings.set(f"/app/viewport/{key}/enabled", False)
    for key in ("motionblur", "dof", "bloom", "histogram"):
        settings.set(f"/rtx/post/{key}/enabled", False)
    lab = Lab(app, urdf, a.output)
    try:
        lab.reset(c, a.demo)
        set_view(lab.initial_view())
        print("Cabin ready:", a.output, flush=True)
        if a.test:
            from check_lab import verify

            verify(lab, app, a.output, capture)
        elif a.headless:
            dest = a.output / time.strftime("run-%Y%m%d-%H%M%S")
            dest.mkdir()
            (dest / "scene.json").write_text(json.dumps(c, indent=2))
            (dest / "run.json").write_text(
                json.dumps({"demo": a.demo, "hz": HZ, "seconds": a.seconds}, indent=2)
            )
            lab.start_csv(dest / "motion.csv")
            if a.capture:
                capture(app, dest / "overview.png", "Overview")
                capture(app, dest / "bench.png", "Bench")
            remaining = max(1, round(a.seconds * HZ))
            while remaining > 0:
                steps = min(12, remaining)
                lab.step(steps)
                remaining -= steps
            if a.capture:
                capture(app, dest / "final.png", lab.initial_view() if a.demo else "Bench")
            print("Saved", dest, lab.frame / HZ, flush=True)
        else:
            from panel import desktop

            desktop(lab, app, a.demo, c)
    finally:
        lab.close()


if __name__ == "__main__":
    a = arguments()
    c = scene_config(a)
    if a.seconds is None:
        a.seconds = c["interval"] if a.demo else 4.0
    try:
        installed = importlib.metadata.version("isaacsim")
    except importlib.metadata.PackageNotFoundError:
        raise SystemExit(
            f"Isaac Sim is missing from {sys.executable}. "
            "Set ZG_PYTHON to the Isaac Sim 6.2.0 Python executable. See README.md."
        ) from None
    if installed != "6.2.0.0":
        raise SystemExit(f"Found isaacsim {installed}. Use NVIDIA Isaac Sim 6.2.0 (pip 6.2.0.0).")
    urdf = None if a.no_robot else fetch()
    sys.argv = sys.argv[:1]
    from isaacsim import SimulationApp

    app = SimulationApp(
        {
            "headless": a.headless,
            "hide_ui": a.headless and not a.test,
            "width": 1440,
            "height": 810,
            "window_width": 1536,
            "window_height": 900,
            "renderer": "RealTimePathTracing",
            "multi_gpu": False,
            "sync_loads": True,
            "display_options": 3094,
            "extra_args": [
                "--/app/window/title=zerogravity | ZG-Lab-01",
                "--/app/window/maximized=false",
                "--/app/viewport/defaults/guide/drawGrid=false",
                "--/app/settings/persistent=false",
            ],
        }
    )
    try:
        main(app, a, c, urdf)
    except BaseException:
        traceback.print_exc()
        app.close(exit_code=1)
        raise
    else:
        app.close()
