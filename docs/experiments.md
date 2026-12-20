# ZG-Lab-01 experiment guide

[Project](../README.md) · [All guides](README.md) · [Installation](setup.md) · [Grasp controls](#grasp-controls) · [Configuration](#configuration) · [Recording and replay](#trajectories) · [Troubleshooting](#troubleshooting) · [Reference results](results.md)

## Choose a launcher

Open PowerShell in the project folder. Both launchers accept `--help`. Run one at a time.

| Goal | Command | Expected behavior |
| --- | --- | --- |
| Catch and hold | `.\Start-Lab.cmd` | One attempt with an 85 g cube on a floating carrier. Reset for another attempt. |
| Catch and release repeatedly | `.\Grasp-Demo.cmd --seed 8930` | One 75 g target per round, fixed base, six simulated seconds per round. |
| Watch a bare arm react | `.\Grasp-Demo.cmd --mount free --seed 8930` | Bench view shows translation and rotation of the base. |
| Set up a manual experiment | `.\Start-Lab.cmd --manual --mount fixed` | Use the joint and jaw sliders. Physics starts immediately. |
| Run without robot assets | `.\Start-Lab.cmd --no-robot --config .\configs\collision.json` | Two spheres approach each other. Isaac Sim is still required. |

## Desktop

![Playback buttons and the separate Lab base and Demo base selectors](../media/controls.png)

**Start with the two selectors below Play.** Change the base for the active launcher, then choose **Apply + pause** to inspect the starting pose. Choose **Apply + play** to run the new scene.

Use the zerogravity panel to control the fixed-step simulation. The Kit editor timeline is independent. Keep it stopped. Camera controls affect the view only.

- **Play / Pause** advance or hold the physics state. **Reset** reloads the last applied lab configuration and starts immediately, even if you had paused or moved a slider. A reset ends recording. **Apply + play** starts with edited values. **Apply + pause** builds the edited scene at time zero and waits for **Play**.
- **Lab base** and **Demo base** stay below the playback buttons while you scroll. Each has independent fixed, free and carrier choices. Select **Apply + play** to restart the current mode with the new base. The status line shows the active mode and base.
- **Overview / Bench / Side / Top** select fixed cameras. **Grip** frames the demonstration workspace. **Wrist** follows the selected gripper. **Free cam** switches to the perspective camera for viewport navigation. **Cutaway** hides the upper, right and near panels without disabling the collision shell.
- In Lab, **Arm 1-4** selects an existing arm. Demo controls the joints automatically. Sliders set joint targets in degrees. The jaw slider sets travel per finger in meters. Drive targets only move the mechanism while physics is running. **Open**, **Close** and **Home** provide shortcuts.
- **Grasp demo** starts a continuous sequence. **Return to lab** or **Reset** leaves the demo and starts the configured lab.
- Scroll down for scene and object controls. **New seed** rebuilds the current mode with a new sequence. **Clear bodies** removes explicit and generated objects and opens the lab paused. Set arm count to zero to remove robots.
- **Save JSON** writes the settings to user-scene.json in the output directory, replacing the previous settings file. **Load JSON** returns to the lab paused. The file stores initial conditions. It omits elapsed time, live poses and slider movements. Use **Grasp demo** after loading to start the saved demo sequence.
- **Record CSV** starts a new file including the current sample. **Stop CSV** closes it. Rebuilding the scene or exiting closes the file. Automatic demo round changes keep it open. A recording that starts mid-run retains the simulation time.

### Which camera should I use?

| Bench | Wrist |
| --- | --- |
| ![Bench view of an orange cube above the arm on a floating carrier](../media/bench.png) | ![Wrist view of the opening between the fingers](../media/wrist.png) |
| Check the base against the cabin and follow the approaching cube. | Check the opening and local alignment. The cube can start outside this view. |

These views come from the same initial lab scene. Switch cameras before changing the scene if a target appears to be missing. **Grip** gives an external close-up.

## Grasp controls

### Start-Lab

![B601 holding a cube on a floating carrier](../media/lab-hold.png)

For a first run, keep **Lab spawn** on **Near jaws**. Under **04 FLOATING OBJECTS**, use **Random count** for the number of generated bodies and **Shape** and **Color** for their appearance. For a single ball, choose **1**, **Sphere** and a color. Set **Lab speed** in **01 INTERCEPTION**, then select **Apply + play**. For an individually specified position or velocity, use an [explicit JSON object](#configuration).

The default lab starts in the Grip view with a single 38 mm orange cube about 13 cm from the pinch point. It drifts toward the jaws at 0.10 m/s. Set **Lab speed** and press **Apply + play** to try another approach. At zero speed under zero gravity, the cube stays at its starting position.

**Near jaws** assigns one generated target to each available arm, in order. Other generated objects use random cabin placements. **Cabin** scatters all generated objects. Explicit JSON entries keep their specified poses and velocities.

In **Auto**, the controller samples simulated gripper and body states at 120 Hz. Within 23.5 cm, it estimates where an approaching object will cross the jaw plane. It steers joint 1 on fixed and carrier mounts or joint 5 on a free arm to correct small lateral offsets and closes the fingers when the object is aligned and within reach. After closing, the controller commands a 16-degree sweep of joint 1 and attempts to hold the object. If the target leaves the grasp during early transport, the controller reopens the jaws. Press **Reset** for another attempt. A slider or **Open**, **Close** or **Home** overrides Auto until reset. An explicit **Lab control** setting of **Manual** persists across resets. Select **Auto**, **Near jaws** and a positive speed, then **Apply + play** to enable interception.

This example assumes a short, nearly straight approach in zero gravity. It uses simulator state without a camera model or a trained policy. Targets wider than 64 mm in the nominal grasp direction are skipped. High speed, spin, gravity, base motion, unusual geometry and collisions can cause misses. Try 0.08 to 0.16 m/s with the default cube first.

### Grasp-Demo

Each round starts with one arm and one freely moving rigid body in zero gravity. The demo defaults to a fixed base. To vary shape, color and launch position while keeping speed fixed, run `.\Grasp-Demo.cmd --speed 0.10 --interval 8`. Select **Demo base** below the playback buttons, then **Apply + play**. The **Lab base** setting remains independent. The **Free cam** button only changes the view.

- **fixed** anchors the arm to the world at the top of a support column.
- **free** lets the bare arm move without a support. Counter-rotation limits the effect of the first joint on gripper position, so the wrist steers the approach and the elbow extends during transport.
- **carrier** attaches the arm to a freely moving platform. Adjust **Carrier kg** and **Inertia** under **Scene Settings**.

Watch **Base 1 offset** in the **Bench** view. The readout measures the distance and shortest angular change of the arm base link relative to its initial pose. With no starting motion, a floating base can appear stationary until the arm moves. The round boundary resets the pose and velocity but keeps the selected mode. Compare the **/World/Arm0/base_link** CSV rows for the same seed across modes.

Shape and color change between consecutive rounds. The generator chooses a cube, cuboid, sphere or cylinder, samples a speed and varies both launch position and approach direction within the capture corridor. Each group of four rounds covers **Above**, **Below**, **+Y** and **-Y** in random order. The side labels refer to cabin axes and may look different from a moving camera. Launch angles and distances vary inside each sector. Consecutive rounds use different sectors, even at the start of the next group.

Before physics starts, the wrist rolls to present the opening toward the incoming object. During the catch, the controller compensates for the wrist angle and levels the fingers for release. The controller commands a 32-degree sweep of joint 1 and opens the fingers during motion. Contact and momentum determine the outgoing trajectory. The controller never attaches the target to the fingers or writes its pose during a round.

Edit **Demo min**, **Demo max** and **Round**. Use equal speeds for a constant launch speed. The default round lasts 6 simulated seconds, including time for release and withdrawal. Rounds restart automatically even after a miss. Pausing also pauses the countdown. Use **New seed** for a different sequence or pass **--seed 8930** to repeat one. Without a seed or custom configuration the demo launcher chooses a fresh seed.

### Repeat a speed or vary the approach

![Four separate rounds approach from the two sides, above and below, using seed 8930](../media/directions.png)

Run any one example from PowerShell. Speeds are in m/s. The desktop demo loops until you pause, switch to the lab or exit.

```powershell
# Catch one incoming object on a floating carrier
.\Start-Lab.cmd --speed 0.12

# Control the arm yourself
.\Start-Lab.cmd --manual --speed 0.06

# Sample a new approach speed every eight simulated seconds
.\Grasp-Demo.cmd --speed-min 0.08 --speed-max 0.16 --interval 8

# Keep speed fixed and repeat the same sequence on each launch
.\Grasp-Demo.cmd --speed 0.10 --seed 8930

# Record four six-second rounds and exit
.\Grasp-Demo.cmd --headless --seconds 24 --seed 8930
```

Demo defaults are 0.07 to 0.14 m/s. Choose a range within 0.04 to 0.22 m/s and a round length of 6 to 60 s. See [grasp controls and limits](#grasp-controls).

| Command | Purpose |
| --- | --- |
| `.\Start-Lab.cmd --help` | List command-line options |
| `.\Start-Lab.cmd --no-robot --config configs/collision.json` | Start with two colliding spheres and skip robot downloads |
| `.\Start-Lab.cmd --headless --seconds 4 --capture` | Save a trajectory and three stills without an interactive window |
| `.\Start-Lab.cmd --test` | Run in-engine regression checks including the panel and cameras |

## Which settings apply

- **Lab** uses `mount`, `speed`, `spawn`, `catch`, gravity, the arm count and both generated and explicit objects. `--speed` changes generated objects. An explicit `velocity` stays in effect.
- **Demo** uses `demo_mount`, `demo_min`, `demo_max`, `seed` and `interval`. It always builds one arm in Zero gravity and one new target. Each target uses size 0.038 m, mass 0.075 kg, friction 1, restitution 0 and zero initial spin. Lab object settings and `--manual` do not change the demo. Both modes use the carrier settings when mounted on a carrier.
- **Overrides** apply after loading a valid JSON file. `--mount` sets the base for the selected mode. In Demo, `--speed` sets both bounds. Use `--speed-min` and `--speed-max` for a range. Combining `--speed` with either bound is an error.
- **Robot assets** are checked even for a lab with zero arms unless you pass `--no-robot`. That flag also prevents adding an arm during the session. Demo and `--test` require assets.

## Configuration

Start with [default.json](../configs/default.json) or [collision.json](../configs/collision.json). Pass a JSON file with **--config**. Missing top-level keys use the default values. Keys and option names are case sensitive. Unknown keys are rejected. See the [complete microgravity example](results.md#two-spheres-in-microgravity) for a small scene with two explicit targets. Use **count = 0** if you only want explicit bodies.

| Field | Meaning |
| --- | --- |
| gravity | Zero, Moon, Mars, Earth or Custom |
| custom_g, direction | 0 to 50 m/s^2 and a normalized direction computed from an XYZ vector with components from -100 to 100 and length above 0.000001. Direction applies to every preset. |
| robots, mount | Lab only. 0 to 4 arms, all fixed, free or carrier. Default is one arm on a carrier. |
| demo_mount | fixed (default), free or carrier. The --mount argument overrides the setting for the selected mode only. |
| carrier_mass, carrier_inertia | 1-500 kg and three principal moments of 0.001-500 kg m^2 each about the carrier center. The moments must satisfy the strict triangle inequalities. |
| count, seed | Number of generated bodies and an integer seed from 0 to 2147483647. At most 100 movable objects including explicit entries, subject to placement space. |
| shape | Mixed, Sphere, Cube, Cuboid, Cylinder, Capsule or Cone |
| color | Mixed, Orange, Teal, Blue, Gold, Red or Violet. Explicit objects use linear RGB triples between 0 and 1. |
| size | 0.02-0.35 m. Cube edge or round cross-section diameter. Cuboids scale XYZ by 1.5, 0.82, 0.61. Cylinder and cone heights equal size. Capsule total length is twice size. |
| mass, friction, bounce | 0.005-50 kg, friction 0-2, restitution 0-1. Effective contact properties also depend on the other surface and the solver. |
| spawn, catch | Near jaws or Cabin. Auto or Manual. Applies to the lab. |
| speed, spin | Lab speed 0-3 m/s, spin 0-20 rad/s. Near targets approach the jaws and spin around the local gripper Z axis. Other generated objects use random directions. |
| demo_min, demo_max | Demo speed limits in m/s, each between 0.04 and 0.22. Minimum must be at most maximum. Defaults are 0.07 and 0.14. |
| interval | Demo round length in simulation seconds, 6-60. |
| objects | Array of bodies with required shape, color and position. Optional velocity (m/s), omega (rad/s) and rpy (degrees) default to zero. Size, mass, friction and bounce can override scene defaults. |

Give each explicit object a concrete shape and an RGB array. Use three components for each vector. Position components must be within +/-3 m and must pass the cabin placement test. Component limits for `velocity`, `omega` and `rpy` are +/-3 m/s, +/-20 rad/s and +/-360 degrees. The orientation is composed as Rz(yaw) Ry(pitch) Rx(roll).

The generator reserves conservative volumes around arms, pedestals and walls. A rejected placement may still look visually feasible. Repeat the seed to reproduce initial poses. Different drivers or solver versions can still lead to different contact trajectories.

## Trajectories

For a desktop run, use **Apply + pause**, **Record CSV**, **Play**, then **Stop CSV**. Look for `motion-*.csv` in the output directory. Save the settings separately with **Save JSON**. The recorder takes a sample as soon as you start it, including when you start mid-run.

For an unattended run, try the following commands in PowerShell from the project folder. The second command selects the latest run from the first command's output directory. The last command replays it with the same launcher and duration.

```powershell
.\Grasp-Demo.cmd --headless --interval 7 --seconds 21 --seed 733 --capture --output .\runs\demo
$run = Get-ChildItem .\runs\demo -Directory -Filter 'run-*' | Sort-Object Name -Descending | Select-Object -First 1
.\Grasp-Demo.cmd --headless --config "$($run.FullName)\scene.json" --seconds 21 --output .\runs\replay
```

The default output root is `$HOME\zerogravity-runs`. Each unattended run creates a timestamped `run-*` folder in the chosen root. `--seconds` and `--capture` apply to headless runs. Choose a positive duration up to 3600 s. Defaults are 4 s in Lab and one interval in Demo. Durations round to physics steps with a minimum of one step.

| File | What to keep |
| --- | --- |
| `scene.json` | Input settings after command-line overrides, including the seed. Demo applies its one-arm, zero-gravity rules at runtime. Read `demo_mount` for the demo base. |
| `run.json` | Mode (`demo`), physics frequency (`hz`) and requested seconds. For `demo: false`, replay with Start-Lab. |
| `motion.csv` | Kinematic samples. Keep the two JSON files alongside this file. |
| `overview.png`, `bench.png`, `final.png` | Optional inspection stills from `--capture`. The first two show the starting scene. The last shows the final Bench view in Lab or the demo's starting camera at the end. |

### Reading the CSV

![Eight physics steps, four feedback updates and three recorded states including the initial state](../media/sampling.svg)

**Follow one recording from rest.** Each bar is one physics step. For automatic tracking, each dot marks a controller update before a step. Each square marks a recorded state. At the eighth boundary the next update would start a new block. An impact between two squares can go unobserved in the CSV.

One sample contains a row per rigid body, including each robot link and any carrier. The solver advances at 240 Hz and the recorder samples every fourth step (60 Hz). Parse with a CSV reader because RGB triples contain commas.

| Columns | Interpretation |
| --- | --- |
| `time_s`, `round`, `body` | Simulation time, one-based round, and USD path. Lab objects start at `/World/Object000` with explicit objects first. The demo reuses `/World/Target`. Arm 1 is `/World/Arm0`. |
| `shape`, `rgb`, `launch_speed_m_s`, `approach_sector` | Object metadata. Launch speed is populated for near-jaw launches and demo targets. A blank entry does not imply zero speed. Compute speed from the three velocity components. Only demo targets have sectors. |
| `x_m`, `y_m`, `z_m`, `qw`, `qx`, `qy`, `qz` | World position of the body origin in meters and scalar-first orientation quaternion. The origin can differ from the center of mass. |
| `vx_m_s` through `vz_m_s`, `wx_rad_s` through `wz_rad_s` | Linear velocity in m/s and angular velocity in rad/s along world axes in this scene. |
| `joint1_rad` through `joint6_rad`, `left_m`, `right_m` | Measured joint angles in radians and finger slides in meters. These repeat on each row of that arm, including its carrier. Select one link per arm to avoid duplicates. Independent objects have blank joint fields. |

The example gives **1,261 target samples** across three rounds (421, 420, 420). Time runs continuously. The sample at 7 s belongs to round 1. Round 2 first appears at about 7.0167 s. Group by run, round and body before differentiating. A reset replaces the target and restores the robot, so crossing the boundary produces a spurious velocity or acceleration.

For training, keep paired seeds and replays together when splitting data. The CSV omits commanded actions, contact forces, camera streams and verified success labels. Add those channels separately if your learning task needs them. A replay regenerates the initial conditions and runs the controller again. It cannot reproduce manual slider movements from the settings file.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| A launcher exits before a window appears | Start it from PowerShell. Check `ZG_PYTHON`, [runtime versions and license setup](setup.md#check-the-runtime-before-loading-a-scene). For asset errors see the [cache guide](robot-source.md#robot-assets). |
| The base seems fixed | Check the top status line for **LAB** or **DEMO** and the active mount. Change the corresponding selector and press **Apply + play**. Use **Bench** and watch **Base 1 offset** during the sweep. **Free cam** affects only the camera. |
| The gripper stays open after Reset | Select **Lab control / Auto**, **Lab spawn / Near jaws**, one arm, one generated 0.038 m cube, **Zero** gravity and **Lab speed** 0.10. Choose **Apply + play**. Reset discards unapplied edits and keeps an explicitly applied Manual setting. |
| Demo ends when resetting | **Reset** and **Return to lab** both start the lab. To restart Demo at round 1, use **Apply + play** while still in Demo. |
| Object placement fails | Reduce size or count, or move explicit positions away from the walls, other objects and the reserved arm volumes. Use **Near jaws** for a generated close approach. |
| A headless run saved only one round | Set `--seconds` to the desired number of rounds times `--interval`. A shorter final interval produces a partial round. |

## Reusing the cabin

Every launch writes ZG-Lab-01.usdc to the output directory. Archive a separate copy before editing it. Its default prim is /World. The stage is Z-up and uses meters and kilograms. The cabin is 4 m across X, 6 m along Y and 3 m high, with clipped corners. Static collider primitives are under /World/Cabin/Boundaries. Lighting, camera poses and materials are self-contained. There is no physics scene, robot or mobile object in the exported layer.

In a fresh Isaac Sim stage with the same units, reference the cabin under a dedicated prim. Add your own physics scene and experiment objects separately.

```python
from pathlib import Path
import omni.usd
from pxr import UsdGeom

stage = omni.usd.get_context().get_stage()
asset = Path.home() / "zerogravity-runs" / "ZG-Lab-01.usdc"
lab = UsdGeom.Xform.Define(stage, "/World/Lab01")
lab.GetPrim().GetReferences().AddReference(asset.resolve().as_posix())
```

Check existing lights, gravity, duplicate colliders and camera calibration when combining stages. Use a distinct scene identifier in experiments and keep paired initial conditions together across dataset splits.

## Interpretation

Read the [physics notes](physics.md) before interpreting results. The floor, walls, sloping corners and hatch use simplified static colliders. Handles, cables and small trim are visual details. The collision hulls and finger proxies are approximations. The model omits flexible cables, calibrated force sensing, atmospheric effects, thrusters and full orbital dynamics. A change in object position alone is insufficient to certify a grasp.

`.\Start-Lab.cmd --test` writes checks.json, demo.csv, a test configuration and viewport captures. Checks include free fall, directional gravity, wall contact, sphere impact, base reaction, center-of-mass drift, multi-arm control, grasp transport, CSV shape and UI configuration round-trip. Compare your results with the [reference runs](results.md). Hardware validation requires independent measurements.
