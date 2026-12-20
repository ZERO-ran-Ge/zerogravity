# ZeroGravity - Building Embodied Intelligence Beyond Gravity

**Possibly the world's first open-source Isaac Sim platform for zero gravity simulation dedicated to embodied AI**

Catch a drifting object inside a spacecraft cabin in **NVIDIA Isaac Sim**. Watch the base move as the arm reaches, then follow the object after the fingers open.

**[v0.1.1](https://github.com/ZERO-ran-Ge/zerogravity/releases/tag/v0.1.1)** · Windows 11 x64 · Isaac Sim 6.2.0 · Python 3.12 · PhysX

[Install](docs/setup.md) · [Quick start](#quick-start) · [All guides](docs/README.md) · [Reference results](docs/results.md) · [Troubleshooting](docs/experiments.md#troubleshooting)

![One B601-RS on a floating carrier in the ZG-Lab-01 cabin](media/overview.png)

## Quick start

[Download zerogravity-v0.1.1.zip](https://github.com/ZERO-ran-Ge/zerogravity/releases/download/v0.1.1/zerogravity-v0.1.1.zip) and extract the whole folder. On a new machine, [install and verify Isaac Sim](docs/setup.md) first. Double-click one launcher or run it in PowerShell from the extracted folder.

| Goal | Launcher | What to look for |
| --- | --- | --- |
| Catch and hold one cube | `.\Start-Lab.cmd` | A floating carrier reacts as the fingers close. Use **Reset** to repeat. |
| Catch, carry and release | `.\Grasp-Demo.cmd --seed 8930` | A fixed arm starts with a sphere. Each round lasts six simulated seconds. |

The first launch may download robot assets and compile shaders. Use the **zerogravity** panel for playback. Leave the Kit editor timeline stopped.

| Approach | Carry | Release |
| --- | --- | --- |
| ![Sphere approaching open jaws](media/incoming.png) | ![Sphere between the moving fingers](media/grasp.png) | ![Sphere coasting past the open fingers](media/outgoing.png) |

### Choose the base

Run the following experiment, then change **Demo base** to **carrier** or **fixed** and select **Apply + play**. Watch **Base 1 offset** in **Bench** view. The separate **Lab base** selector controls Start-Lab.

```powershell
.\Grasp-Demo.cmd --mount free --seed 8930
```

![At 4.5 seconds the same incoming sphere leads to different base offsets on fixed, free and carrier mounts](media/bases.png)

The incoming sphere is the same in these three runs. The free arm uses a different interception motion. To isolate the base response under a common joint command, try the [single-joint experiment](docs/results.md#one-joint-in-an-empty-cabin).

### Adjust speed and timing

Open **01 INTERCEPTION**. Set **Lab speed** for a single catch. For repeated rounds, set **Demo min**, **Demo max** and **Round**, then **Apply + play**. [See the controls and examples](docs/experiments.md#grasp-controls).

## Data collection for Sim2Real and foundation models

Record four seeded rounds without a window. The console prints the saved run folder under `$HOME\zerogravity-runs`.

```powershell
.\Grasp-Demo.cmd --headless --seconds 24 --seed 8930
```

Keep `scene.json`, `run.json` and `motion.csv` together. The [60 Hz recorder](docs/experiments.md#trajectories) saves poses, velocities and joint positions. Separate trials by round before building datasets. Action commands, synchronized images, contact forces and grasp labels need additional instrumentation. Simulation-to-real transfer requires independent hardware measurements.

## What moves when the arm reaches?

- [Understand the physics](docs/physics.md). Choose a system boundary and a reference frame before interpreting recoil or slip.
- [Reproduce the results](docs/results.md). Measure base rotation, hand-relative motion and release velocity.
- [Run a two-sphere experiment](docs/results.md#two-spheres-in-microgravity). Study drift or impact without downloading a robot.
- [Extend the simulator](docs/development.md). Find the control loop, body model, recorder and tests.

## Runtime requirements

Windows 11 x64 with an RTX GPU, Python 3.12 and the Isaac Sim 6.2.0 wheel environment. See the [hardware and software checklist](docs/setup.md#runtime-requirements), [clean installation](docs/setup.md#prepare-a-clean-environment) and [runtime checks](docs/setup.md#check-the-runtime-before-loading-a-scene).

## Environment

ZG-Lab-01 supports up to four B601-RS arms, six object shapes and configurable gravity. Each launch exports an [empty cabin](docs/experiments.md#reusing-the-cabin) for reuse. The automatic controller reads simulator state. The [model assumptions](docs/physics.md#numerical-limits) limit what these runs establish about real hardware.

## Roadmap

We plan to add more robotic arm designs, objects with a wider range of shapes and physical properties, and new spacecraft cabin layouts. We also plan to extend the simulator beyond the cabin to support tasks in open space, such as retrieving a drifting object outside a spacecraft.

## License

Original zerogravity software and documentation use the [Apache License 2.0](LICENSE). NVIDIA software and upstream robot assets retain their own terms. See the [robot source and licensing notes](docs/robot-source.md).
