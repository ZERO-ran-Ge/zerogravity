# ZG-Lab-01 experiment guide

## Desktop

Use the zerogravity panel to control the fixed-step simulation. The Kit editor timeline is independent. Keep it stopped. Camera controls affect the view only.

- **Play / Pause** advance or hold the physics state. **Reset** reloads the last applied lab configuration and starts immediately, even if you had paused or moved a slider. A reset ends recording. **Apply + play** starts with edited values. **Apply + pause** builds the edited scene at time zero and waits for **Play**.
- **Lab base** and **Demo base** stay below the playback buttons while you scroll. Each has independent fixed, free and carrier choices. Select **Apply + play** to restart the current mode with the new base. The status line shows the active mode and base.
- **Overview / Bench / Side / Top** select fixed cameras. **Grip** frames the demonstration workspace. **Wrist** follows the selected gripper. **Free cam** switches to the perspective camera for viewport navigation. **Cutaway** hides the upper, right and near panels without disabling the collision shell.
- **Arm 1-4** selects an existing arm. Sliders set joint targets in degrees. The jaw slider sets travel per finger in meters. Drive targets only move the mechanism while physics is running. **Open**, **Close** and **Home** provide shortcuts.
- **Grasp demo** starts a continuous sequence. **Return to lab** or **Reset** leaves the demo and starts the configured lab.
- Scroll down for scene and object controls. **New seed** rebuilds random objects. **Clear bodies** removes both explicit and generated bodies. Set arm count to zero to remove robots.
- **Save JSON** writes the settings to user-scene.json in the output directory, replacing the previous settings file. **Load JSON** restores it. This is an initial-condition file, not a checkpoint of live dynamics.
- **Record CSV** starts a new file including the current sample. **Stop CSV** closes it. Reset or exit also closes it. A recording that starts mid-run retains the simulation time.

## Grasp controls

### Start-Lab

![B601 holding a cube on a floating carrier](../media/lab-hold.png)

The default lab starts in the Grip view with a single 38 mm orange cube about 13 cm from the pinch point. It drifts toward the jaws at 0.10 m/s. Set **Lab speed** and press **Apply + play** to try another approach. At zero speed under zero gravity, the cube stays at its starting position.

**Near jaws** assigns one generated target to each available arm, in order. Other generated objects use random cabin placements. **Cabin** scatters all generated objects. Explicit JSON entries keep their specified poses and velocities.

In **Auto**, the controller samples simulated gripper and body states at 120 Hz. Within 23.5 cm, it estimates where an approaching object will cross the jaw plane. It steers joint 1 on fixed and carrier mounts or joint 5 on a free arm to correct small lateral offsets and closes the fingers when the object is aligned and within reach. After a catch the arm sweeps 16 degrees and holds. If the target leaves the grasp during early transport, the controller reopens the jaws. Press **Reset** for another attempt. A slider or **Open**, **Close** or **Home** overrides Auto until reset. An explicit **Lab control** setting of **Manual** persists across resets. Select **Auto**, **Near jaws** and a positive speed, then **Apply + play** to enable interception.

This example assumes a short, nearly straight approach in zero gravity. It uses simulator state without a camera model or a trained policy. Targets wider than 64 mm in the nominal grasp direction are skipped. High speed, spin, gravity, base motion, unusual geometry and collisions can cause misses. Try 0.08 to 0.16 m/s with the default cube first.

### Grasp-Demo

Each round starts with one arm and one freely moving rigid body in zero gravity. The demo defaults to a fixed base. Select **Demo base** below the playback buttons, then **Apply + play**. The **Lab base** setting remains independent. The **Free cam** button only changes the view.

- **fixed** anchors the arm to a column in the cabin.
- **free** lets the bare arm move without a support. Counter-rotation limits the effect of the first joint on gripper position, so the wrist steers the approach and the elbow extends during transport.
- **carrier** attaches the arm to a freely moving platform. Adjust **Carrier kg** and **Inertia** under **Scene Settings**.

Watch **Base 1 offset** in the **Bench** view. The readout measures the distance and shortest angular change of the arm base link relative to its initial pose. With no starting motion, a floating base can appear stationary until the arm moves. The round boundary resets the pose and velocity but keeps the selected mode. Compare the **/World/Arm0/base_link** CSV rows for the same seed across modes.

Shape and color change between consecutive rounds. The generator chooses a cube, cuboid, sphere or cylinder, samples a speed and varies both launch position and approach direction within the capture corridor. Each group of four rounds covers **Above**, **Below**, **+Y** and **-Y** in random order. The side labels refer to cabin axes and may look different from a moving camera. Launch angles and distances vary inside each sector. Consecutive rounds use different sectors, even at the start of the next group.

Before physics starts, the wrist rolls to present the opening toward the incoming object. During the catch, the controller compensates for the wrist angle and levels the fingers for release. A successful interception leads to a 32-degree sweep and release during motion. Contact and momentum determine the outgoing trajectory. The controller never attaches the target to the fingers or writes its pose during a round.

Edit **Demo min**, **Demo max** and **Round**. Use equal speeds for a constant launch speed. The default round lasts 6 simulated seconds, including time for release and withdrawal. Rounds restart automatically even after a miss. Pausing also pauses the countdown. Use **New seed** for a different sequence or pass **--seed 8930** to repeat one. Without a seed or custom configuration the demo launcher chooses a fresh seed.

## Configuration

Start with [default.json](../configs/default.json) or [collision.json](../configs/collision.json). Pass a JSON file with **--config**. Missing top-level keys use the default values. Unknown keys are rejected. Use **count = 0** if you only want explicit bodies.

| Field | Meaning |
| --- | --- |
| gravity | Zero, Moon, Mars, Earth or Custom |
| custom_g, direction | 0 to 50 m/s^2 and a nonzero XYZ vector, normalized at runtime. Direction applies to every preset. |
| robots, mount | Lab only. 0 to 4 arms, all fixed, free or carrier. Default is one arm on a carrier. |
| demo_mount | fixed (default), free or carrier. The --mount argument overrides the setting for the selected mode only. |
| carrier_mass, carrier_inertia | Kilograms and three principal moments in kg m^2 about the carrier center. The moments must satisfy the strict triangle inequalities. |
| count, seed | Number of generated bodies and an integer seed. At most 100 movable objects including explicit entries, subject to placement space. |
| shape | Mixed, Sphere, Cube, Cuboid, Cylinder, Capsule or Cone |
| color | Mixed, Orange, Teal, Blue, Gold, Red or Violet. Explicit objects use linear RGB triples between 0 and 1. |
| size | 0.02-0.35 m. Cube edge or round cross-section diameter. Cuboids scale XYZ by 1.5, 0.82, 0.61. Cylinder and cone heights equal size. Capsule total length is twice size. |
| mass, friction, bounce | 0.005-50 kg, friction 0-2, restitution 0-1. Effective contact properties also depend on the other surface and the solver. |
| spawn, catch | Near jaws or Cabin. Auto or Manual. Applies to the lab. |
| speed, spin | Lab speed 0-3 m/s, spin 0-20 rad/s. Near targets approach the jaws and spin around the local gripper Z axis. Other generated objects use random directions. |
| demo_min, demo_max | Demo speed limits in m/s, each between 0.04 and 0.22. Defaults are 0.07 and 0.14. |
| interval | Demo round length in simulation seconds, 6-60. |
| objects | Array of bodies with required shape, color and position. Optional velocity (m/s), omega (rad/s) and rpy (degrees) default to zero. Size, mass, friction and bounce can override scene defaults. |

The generator reserves conservative volumes around arms, pedestals and walls. A rejected placement may still look visually feasible. Repeat the seed to reproduce initial poses. Different drivers or solver versions can still lead to different contact trajectories.

## Trajectories

The solver advances at 240 Hz. CSV sampling occurs every fourth step (60 Hz), with one row per link, carrier or independent rigid body. Time is in seconds. XYZ and quaternion (w,x,y,z) describe the body frame in world space. Linear and angular velocities use world axes, meters per second and radians per second. Joint positions are measured from the articulation, in radians for arm joints and meters for finger slides. They repeat across the corresponding robot rows. Unrelated bodies have blank joint columns.

For an unattended run, use **python run.py --headless --capture --seconds 4**. The timestamped output directory contains scene.json, run.json, motion.csv and, with **--capture**, three inspection PNGs. To replay a demo use **--demo --config** followed by the saved scene.json path, with the same duration. A headless demo runs for one round by default.

```powershell
.\Grasp-Demo.cmd --headless --interval 7 --seconds 21 --seed 733 --capture
```

This records three rounds. Automatic transitions keep a single CSV open. Group rows by **round** and **body**. The time column continues across rounds. Inspect **/World/Target** for shape, RGB, launch_speed_m_s, approach_sector and measured velocities before contact and after release. A new round resets the bodies, so exclude transitions when estimating acceleration.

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

`.\Start-Lab.cmd --test` writes checks.json, demo.csv, a test configuration and viewport captures. Checks include free fall, directional gravity, wall contact, sphere impact, base reaction, center-of-mass drift, multi-arm control, grasp transport, CSV shape and UI configuration round-trip. These are simulation regression checks, not hardware validation.
