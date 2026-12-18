"""Kit desktop controls. Stage mutations are dispatched outside UI callbacks."""

import json
import random
import time
import traceback
from collections import deque
from datetime import datetime

from omni import ui
from omni.kit.viewport.utility import get_active_viewport
from pxr import UsdGeom as G

from lab import HZ
from robot import HOME
from settings import COLORS, GRAVITY, MOUNTS, SHAPES, load, validate

STYLE = {
    "Window": {"background_color": 0xFF282019},
    "Label": {"color": 0xFFE9E3DA, "font_size": 14},
    "Button": {"background_color": 0xFF514032, "border_radius": 4, "font_size": 14},
    "Button:hovered": {"background_color": 0xFF896533},
    "Button:pressed": {"background_color": 0xFF938126},
    "Field": {"background_color": 0xFF372D23, "border_radius": 3},
    "Slider": {"secondary_color": 0xFF95672E, "background_color": 0xFF44372A},
}
TEAL = {"color": 0xFFDFDF67, "font_size": 15}


def camera(lab, name, arm):
    v = get_active_viewport()
    if name == "Wrist":
        name = f"Arm{arm}/gripper_end/Wrist"
    if name == "Free":
        from isaacsim.core.utils.viewports import set_camera_view

        v.camera_path = "/OmniverseKit_Persp"
        set_camera_view(
            eye=[1.3, -2.15, 0.63], target=[0.0, 0.0, 0.05], camera_prim_path=v.camera_path
        )
    else:
        path = "/World/" + name
        if not lab.stage.GetPrimAtPath(path):
            raise ValueError("Select an available arm first")
        v.camera_path = path


class Panel:
    def __init__(self, lab, demo=False):
        self.lab = lab
        self.actions = deque()
        self.error = ""
        self.opts = {}
        self.arm = 0
        self.knobs = []
        self.mute = False
        self.config = lab.config.copy()
        self.path = lab.out / "user-scene.json"
        self.demo = demo
        self.live = True
        self.cut = False
        for w in ui.Workspace.get_windows():
            if w.title in (
                "Content",
                "Property",
                "Stage",
                "Console",
                "Main ToolBar",
                "Render Settings",
                "Status Bar",
            ):
                w.visible = False
        self.window = ui.Window(
            "zerogravity   /   ZG-Lab-01", width=340, height=760, flags=ui.WINDOW_FLAGS_NO_CLOSE
        )
        self.window.position_x = 16
        self.window.position_y = 22
        self.window.frame.set_style(STYLE)
        with self.window.frame, ui.VStack(spacing=6):
            self.status = ui.Label("Ready", height=34, word_wrap=True, style=TEAL)
            self.motion = ui.Label("", height=20)
            self.row(["Play", "Pause", "Reset"], ["play", "pause", "reset"])
            self.field("mount", "Lab base", MOUNTS)
            self.field("demo_mount", "Demo base", MOUNTS)
            self.row(["Apply + play", "Return to lab"], ["launch", "reset"])
            self.row(["Overview", "Bench", "Side", "Grip"], ["Overview", "Bench", "Side", "Grip"])
            self.row(["Top", "Wrist", "Free cam", "Cutaway"], ["Top", "Wrist", "Free", "cut"])
            self.row(["Grasp demo", "Record CSV", "Stop CSV"], ["demo", "csv", "stop"])
            self.info = ui.Label("", height=32, word_wrap=True)
            with (
                ui.ScrollingFrame(
                    horizontal_scrollbar_policy=ui.ScrollBarPolicy.SCROLLBAR_ALWAYS_OFF
                ),
                ui.VStack(spacing=5, height=0),
            ):
                self.title("01   INTERCEPTION")
                self.field("speed", "Lab speed  m/s")
                self.field("demo_min", "Demo min  m/s")
                self.field("demo_max", "Demo max  m/s")
                self.field("interval", "Round  s")
                self.field("spawn", "Lab spawn", ["Near jaws", "Cabin"])
                self.field("catch", "Lab control", ["Auto", "Manual"])
                self.title("02   MANUAL CONTROL")
                self.row(["Arm 1", "Arm 2", "Arm 3", "Arm 4"], [0, 1, 2, 3])
                for i, (lo, hi) in enumerate(
                    [
                        (-160, 160),
                        (0, 179),
                        (0, 179),
                        (-89, 89),
                        (-89, 89),
                        (-179, 179),
                        (0, 0.05),
                    ]
                ):
                    with ui.HStack(height=25):
                        ui.Label(f"J{i + 1}  deg" if i < 6 else "Jaw  m", width=70)
                        m = ui.FloatSlider(
                            min=lo,
                            max=hi,
                            step=0.1 if i < 6 else 0.0005,
                            format="%.1f" if i < 6 else "%.4f",
                        ).model
                        m.set_value(HOME[i])
                        m.add_value_changed_fn(lambda model, k=i: self.move(k, model.as_float))
                        self.knobs.append(m)
                self.row(["Open", "Close", "Home"], ["open", "close", "home"])
                self.title("03   SCENE SETTINGS")
                self.field("gravity", "Gravity", list(GRAVITY))
                self.field("custom_g", "Custom  m/s2")
                self.vector("direction", "Direction  XYZ")
                self.field("robots", "Arm count  0-4")
                self.field("carrier_mass", "Carrier  kg")
                self.vector("carrier_inertia", "Inertia  kg m2")
                self.title("04   FLOATING OBJECTS")
                self.field("count", "Random count")
                self.field("shape", "Shape", SHAPES)
                self.field("color", "Color", ["Mixed", *COLORS])
                for key, label in [
                    ("size", "Size  m"),
                    ("mass", "Mass  kg"),
                    ("spin", "Spin  rad/s"),
                    ("friction", "Friction"),
                    ("bounce", "Restitution"),
                    ("seed", "Seed"),
                ]:
                    self.field(key, label)
                self.row(["New seed", "Clear bodies"], ["seed", "clear"])
                self.row(["Save JSON", "Load JSON"], ["save", "load"])
                ui.Label("user-scene.json in the output folder", height=21)
            self.row(["Apply + pause", "Exit"], ["apply", "exit"])
        self.message = "Change settings with Apply + play."
        lab.app.update()
        viewport = ui.Workspace.get_window("Viewport")
        if viewport:
            self.window.dock_in(viewport, ui.DockPosition.RIGHT, 0.23)

    def title(self, s):
        ui.Label(s, height=27, style=TEAL)

    def row(self, labels, events):
        with ui.HStack(spacing=4, height=29):
            for label, event in zip(labels, events):
                ui.Button(label, clicked_fn=lambda e=event: self.actions.append(e))

    def field(self, key, label, choices=None):
        with ui.HStack(height=24):
            ui.Label(label, width=135)
            x = self.config[key]
            if choices:
                model = ui.ComboBox(choices.index(x), *choices).model.get_item_value_model()
            else:
                model = (
                    ui.IntField() if key in ("robots", "seed", "count") else ui.FloatField()
                ).model
                model.set_value(x)
            self.opts[key] = (model, choices)

    def vector(self, key, label):
        with ui.HStack(height=24, spacing=3):
            ui.Label(label, width=126)
            models = []
            for value in self.config[key]:
                model = ui.FloatField().model
                model.set_value(value)
                models.append(model)
            self.opts[key] = (models, None)

    def read(self):
        c = self.config.copy()
        for k, (m, choices) in self.opts.items():
            if choices:
                c[k] = choices[m.as_int]
            elif isinstance(m, list):
                c[k] = [item.as_float for item in m]
            else:
                c[k] = m.as_int if k in ("robots", "seed", "count") else round(m.as_float, 6)
        return validate(c)

    def sync(self):
        for k, (m, choices) in self.opts.items():
            x = self.config[k]
            if isinstance(m, list):
                for item, v in zip(m, x):
                    item.set_value(v)
            else:
                m.set_value(choices.index(x) if choices else x)

    def move(self, i, value):
        if not self.mute and not self.lab.demo and self.arm < len(self.lab.targets):
            if self.lab.catchers:
                ctrl = self.lab.catchers[self.arm]
                ctrl.phase = "Manual"
                ctrl.enabled = False
            self.lab.target(self.arm, i, value)
            if not self.lab.playing:
                self.message = "Target updated. Press Play to move."

    def show_pose(self):
        self.mute = True
        vals = self.lab.targets[self.arm] if self.lab.targets else HOME
        for knob, x in zip(self.knobs, vals):
            knob.set_value(x)
        self.mute = False

    def rebuild(self, c, demo=False, *, play=True):
        self.lab.reset(c, demo)
        self.demo = demo
        self.arm = 0
        self.cut = False
        self.config = c
        self.sync()
        self.show_pose()
        camera(self.lab, self.lab.initial_view(), 0)
        self.lab.playing = play
        self.message = (
            "Scene ready. Press Play."
            if not play
            else ("Manual control." if c["catch"] == "Manual" else "Auto enabled.")
        )

    def do(self, a):
        lab = self.lab
        if a == "exit":
            self.live = False
        elif a == "play":
            lab.playing = True
        elif a == "pause":
            lab.playing = False
        elif a == "reset":
            self.rebuild(self.config)
        elif a in ("apply", "launch"):
            self.rebuild(self.read(), self.lab.demo, play=a == "launch")
        elif a == "demo":
            self.rebuild(self.read(), True)
        elif a == "load":
            self.rebuild(load(self.path), play=False)
        elif a == "save":
            self.path.write_text(json.dumps(self.read(), indent=2) + "\n", encoding="utf8")
            self.message = "Saved user-scene.json"
        elif a == "seed":
            self.opts["seed"][0].set_value(random.randint(0, 999999))
            self.rebuild(self.read(), self.lab.demo, play=self.lab.playing)
        elif a == "clear":
            self.opts["count"][0].set_value(0)
            self.rebuild(dict(self.read(), objects=[]), play=False)
        elif a == "csv":
            file = lab.out / ("motion-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f") + ".csv")
            lab.start_csv(file)
            self.message = file.name
        elif a == "stop":
            lab.stop_csv()
            self.message = "CSV closed."
        elif a == "cut":
            self.cut = not self.cut
            for path in ("WallA", "DeckA", "EndB"):
                obj = G.Imageable(lab.stage.GetPrimAtPath("/World/Cabin/" + path))
                obj.MakeInvisible() if self.cut else obj.MakeVisible()
            self.message = "Hidden walls still collide." if self.cut else "Cabin restored."
        elif isinstance(a, int):
            if a >= len(lab.targets):
                raise ValueError("Add this arm in Scene Settings first.")
            self.arm = a
            self.show_pose()
        elif a in ("open", "close", "home"):
            if lab.demo or not lab.targets:
                raise ValueError("Use manual mode with an arm.")
            if a == "home":
                for i, x in enumerate(HOME):
                    self.move(i, x)
            else:
                self.move(6, 0.047 if a == "open" else 0.0)
            self.show_pose()
        else:
            camera(lab, a, self.arm)

    def update(self):
        while self.actions:
            try:
                self.error = ""
                self.do(self.actions.popleft())
            except Exception as exc:  # noqa: BLE001 - Show errors without closing the Kit window.
                traceback.print_exc()
                self.error = str(exc)[:90]
        lab = self.lab
        mode = "DEMO" if lab.demo else "LAB"
        mode += "  RUN" if lab.playing else "  PAUSED"
        if lab.file:
            mode += "  REC"
        self.status.text = (
            f"{mode}   {lab.frame / HZ:6.2f} s    {lab.config['gravity']}    {lab.config['mount']}"
        )
        if self.arm < len(lab.targets):
            distance, angle = lab.base_motion(self.arm)
            self.motion.text = f"Base {self.arm + 1} offset    {distance:.1f} mm    {angle:.2f} deg"
        else:
            self.motion.text = "No active arm"
        note = self.message
        if lab.demo:
            item = lab.previous
            note = f"#{lab.round}  {item['shape']}  {item['speed']:.3f} m/s\nFrom {item['sector']}  |  {lab.catchers[0].phase}"
        elif lab.catchers and self.arm < len(lab.catchers):
            phase = lab.catchers[self.arm].phase
            if phase == "Manual":
                note = "Reset to resume Auto."
            note = f"Arm {self.arm + 1}   {phase}  |  {note}"
        self.info.text = self.error or note


def desktop(lab, app, demo, initial):
    ui_panel = Panel(lab, demo)
    if demo:
        ui_panel.config = initial.copy()
        ui_panel.sync()
        ui_panel.message = "Looping demo. Reset to return."
    lab.playing = True
    last = time.perf_counter()
    pending = 0.0
    try:
        while app.is_running() and ui_panel.live:
            ui_panel.update()
            now = time.perf_counter()
            pending += min(now - last, 0.05) * HZ if lab.playing else 0
            last = now
            if lab.playing and pending >= 1:
                steps = int(pending)
                pending -= steps
                lab.step(steps)
                if lab.catchers and not ui_panel.actions:
                    ui_panel.show_pose()
            app.update()
    finally:
        ui_panel.window.destroy()
