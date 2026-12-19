# ZeroGravity - Building Embodied Intelligence Beyond Gravity

**Possibly the world's first open-source Isaac Sim platform for zero gravity simulation dedicated to embodied AI**

ZeroGravity is a simulation and data generation platform built on **NVIDIA Isaac Sim**. Study how robotic arms work in **zero gravity and microgravity** inside a spacecraft cabin, catch drifting objects and record their motion to train embodied AI models.

What happens when a floating arm reaches for a drifting object? Run the same grasp with a fixed base, a free-floating arm and a floating carrier to see how the base moves in response.

**v0.1.0**  |  **Windows 11 x64**  |  **NVIDIA Isaac Sim 6.2.0**  |  **Python 3.12**  |  **PhysX**

![ZG-Lab-01 with a B601-RS on a floating carrier](media/overview.png)

[Quick start](#quick-start) | [Runtime requirements](#runtime-requirements) | [Experiment guide](docs/experiments.md) | [Physics notes](docs/physics.md) | [Reference results](docs/results.md) | [Troubleshooting](docs/experiments.md#troubleshooting) | [Robot source](docs/robot-source.md)

## Data collection for Sim2Real and foundation models

Use the simulator to collect motion data for **simulation-to-real (Sim2Real) research** and to build training datasets for **embodied AI foundation models**. Vary gravity, object properties and the robot's base, then record how the arm and target move before, during and after contact.

The [trajectory recorder](docs/experiments.md#trajectories) exports body poses, velocities and joint positions to CSV at 60 Hz. Each demo round has an identifier so you can separate trials before training. Training tasks that need actions, contact forces, synchronized images or grasp labels require additional instrumentation. Compare simulated motion with hardware measurements when assessing transfer.

## Roadmap

We plan to add more robotic arm designs, objects with a wider range of shapes and physical properties, and new spacecraft cabin layouts. We also plan to extend the simulator beyond the cabin to support tasks in open space, such as retrieving a drifting object outside a spacecraft.

## Quick start

For the latest documentation, [download the main branch ZIP](https://github.com/ZERO-ran-Ge/zerogravity/archive/refs/heads/main.zip) or clone the repository. The [Releases page](https://github.com/ZERO-ran-Ge/zerogravity/releases) contains versioned snapshots. Extract the entire project before launching. Keep **Start-Lab.cmd**, **Grasp-Demo.cmd** and their shared **Start.cmd** together with the Python files, configs and robot manifest. Both launchers work from this folder with the [required Isaac Sim environment](#runtime-requirements). No additional project folder is needed.

Open PowerShell in the extracted folder and run **one** of the following commands. Start the lab with one cube drifting toward the gripper at 0.10 m/s. The arm tracks the approach, closes its fingers and tries to hold the cube. For a sphere, set **Shape** to **Sphere** under **04 FLOATING OBJECTS** and select **Apply + play**.

```powershell
& ".\Start-Lab.cmd"
```

Start a continuous demo with a new target every six seconds of simulation time. Each round varies the shape, color, speed and starting position. Each block of four rounds covers above, below and both sides of the gripper in a shuffled order. The arm attempts to catch, carry and release the target.

```powershell
& ".\Grasp-Demo.cmd"
```

On Windows, you can also double-click either launcher. Both call **Start.cmd**. It uses **ZG_PYTHON** if set, then an active Python venv, then a **zg620** virtual environment next to the extracted **zerogravity** folder, and finally Python on PATH. If you followed the installation steps below, you can select the interpreter explicitly from the extracted project folder.

```powershell
$env:ZG_PYTHON = (Resolve-Path "..\zg620\Scripts\python.exe").Path
& ".\Grasp-Demo.cmd"
```

The launchers forward extra arguments such as **--output** and **--headless**. A launch with robot assets enabled verifies or retrieves 33 B601 description and mesh files (about 66 MB). Allow time for shader compilation. In the **zerogravity** panel, edit **Lab speed** or **Demo min**, **Demo max** and **Round**, then select **Apply + play**. **Reset** immediately replays the last applied lab scene. In **Auto**, a reset also restores tracking after manual movement. **Return to lab** exits the demo and starts the lab. To inspect the initial state before playing, choose **Apply + pause**.

### Choose the base

The demo defaults to **fixed**. Use the two selectors below **Play / Pause / Reset**. They stay visible when you scroll. Change **Demo base** to **free** for the bare floating arm or **carrier** for an arm on a floating platform. Select **Apply + play** to restart. The selected mode persists across rounds. **Lab base** controls the regular lab independently and defaults to **carrier**.

![Grasp demo and the pinned Lab base and Demo base selectors](media/controls.png)

```powershell
.\Start-Lab.cmd --mount free
.\Grasp-Demo.cmd --mount free --seed 8930
.\Grasp-Demo.cmd --mount carrier --seed 8930
.\Grasp-Demo.cmd --mount fixed --seed 8930
```

Floating demos open in **Bench** view to show the base. Choose **Grip** for a close-up. **Base 1 offset** shows displacement and rotation relative to the start of each round. The three runs below share the same incoming target. The bare arm uses a different interception motion to compensate for base rotation.

![Three base modes at 4.5 seconds](media/bases.png)

### Adjust speed and timing

Open **01 INTERCEPTION** on the right. In Grasp Demo, set **Demo min** and **Demo max** to the same value for a fixed speed or choose two different values for a random speed. In Start Lab, use **Lab speed**. Click **Apply + play** after editing.

In Demo the panel shows the sampled launch speed and incoming sector. The four views below are separate rounds of the same seeded demo (`--seed 8930`).

![Approaches from both sides, above and below](media/directions.png)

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

Demo defaults are 0.07 to 0.14 m/s. Choose a range within 0.04 to 0.22 m/s and a round length of 6 to 60 s. See [grasp controls and limits](docs/experiments.md#grasp-controls).

| Command | Purpose |
| --- | --- |
| `.\Start-Lab.cmd --help` | List command-line options |
| `.\Start-Lab.cmd --no-robot --config configs/collision.json` | Start with two colliding spheres and skip robot downloads |
| `.\Start-Lab.cmd --headless --seconds 4 --capture` | Save a trajectory and three stills without an interactive window |
| `.\Start-Lab.cmd --test` | Run in-engine regression checks including the panel and cameras |

Outputs go to **~/zerogravity-runs** by default. Pass **--output** followed by a different directory to change it. Each launch also exports an independently reusable **ZG-Lab-01.usdc** with no robot, movable objects or gravity field. See [reusing the cabin](docs/experiments.md#reusing-the-cabin).

## Runtime requirements

This setup guide targets **Windows 11 x86-64, the desktop GUI and the Python wheel distribution**. Other platforms have not been validated for this project. The only physics backend is NVIDIA PhysX. Isaac Sim 6.2.0 uses the Python package version **6.2.0.0**.

### Hardware and operating system

The following baseline comes from [NVIDIA's Isaac Sim 6.2.0 system requirements](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/installation/requirements.html). It is a sizing guide for the simulator. The number of robots and cameras that can run in real time still needs scene-level testing.

| Component | Baseline for the Windows setup |
| --- | --- |
| OS and display | Windows 11, 64-bit, interactive desktop with an active RTX GPU |
| Processor | At least 4 cores, 7th-generation Intel Core i7 or AMD Ryzen 5 class |
| Memory | 32 GB RAM minimum. Plan for 64 GB for larger scenes. |
| Graphics | GeForce RTX 4080 class with 16 GB VRAM and hardware ray tracing. GPUs without RT cores are unsupported. |
| NVIDIA driver | NVIDIA lists 595.97 as a tested Windows driver. Use a compatible driver for your GPU and check it below. |
| Storage | 50 GB SSD baseline. Allow extra space for package downloads, caches, robot assets and CSV exports. |
| Network | HTTPS for Python wheels, initial robot assets and any uncached extensions or online assets. |

### Software and assets

| Dependency | Version or purpose |
| --- | --- |
| CPython | 3.12.x, 64-bit, in a dedicated virtual environment |
| PyTorch | 2.11.0, CUDA 13.0 wheel (cu130) for this setup |
| Isaac Sim | `isaacsim[all,extscache]==6.2.0.0` |
| Runtime packages | Kit, the GUI, OpenUSD, PhysX and extension caches come from the Isaac Sim installation. The project reads the B601-RS URDF directly. Keep its dependency pins. The kernel requires urllib3==2.7.0. |
| Scene settings and output | JSON and CSV via the Python standard library. NumPy and the USD Python bindings are supplied by the Isaac Sim environment. No ROS setup is required. |
| B601-RS | [Pinned URDF and mesh source](docs/robot-source.md). Keep the original relative paths. The repository does not bundle robot files. |

Use a short working path. Enable Windows long path support before installing the simulator. The full NVIDIA bundle can resolve optional packages for other backends. This project uses PhysX exclusively. Do not add another simulator or a separate physics environment.

### Prepare a clean environment

Install 64-bit Python 3.12 with the Windows Python launcher. In PowerShell, start in the parent directory of the extracted project. This creates **zg620** alongside the folder that contains **Start-Lab.cmd**. The commands use the environment's interpreter directly, so activation is optional. Follow [NVIDIA's 6.2.0 Python installation guide](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/installation/install_python.html) for the distribution terms and package details.

```powershell
nvidia-smi
py -3.12 -m venv zg620
.\zg620\Scripts\python.exe -m pip install --upgrade pip
.\zg620\Scripts\python.exe -m pip install "torch==2.11.0" --index-url https://download.pytorch.org/whl/cu130
.\zg620\Scripts\python.exe -m pip install "isaacsim[all,extscache]==6.2.0.0" "urllib3==2.7.0" --extra-index-url https://pypi.nvidia.com
```

After installation, run the checks below from this same parent directory. To launch the lab, open the extracted project folder and double-click **Start-Lab.cmd**.

The installation uses PyPI, NVIDIA's package index and the PyTorch wheel server. The robot loader needs access to raw.githubusercontent.com or a local copy of the RS directory. The default NVIDIA asset service uses omniverse-content-production.s3-us-west-2.amazonaws.com. The first launch can take longer while extensions and shaders are cached.

### Check the runtime before loading a scene

```powershell
.\zg620\Scripts\python.exe -m pip check
.\zg620\Scripts\python.exe -c "import sys, torch, importlib.metadata as md; print(sys.version, md.version('isaacsim'), torch.__version__, torch.cuda.is_available())"
.\zg620\Scripts\isaacsim.exe isaacsim.exp.compatibility_check
```

Expect no broken package requirements, Python 3.12, Isaac Sim 6.2.0.0, PyTorch 2.11.0+cu130 and CUDA availability True. Run the first launch interactively so you can review the NVIDIA license prompt. An unattended run in a new environment can stop before startup if the license has not been accepted. Check the GPU, driver, memory and operating system in the [compatibility checker](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/installation/install_workstation.html). A successful CUDA check alone does not test rendering.

If the kernel reports an urllib3 mismatch, reinstall the pinned dependency **inside the dedicated environment** and repeat the checks. For a missing GPU, verify the NVIDIA driver and the CUDA wheel before proceeding.

### Verify the lab

From the extracted project folder, run the two commands below. The first records a two-sphere collision without retrieving a robot. The second runs the simulator regression checks, including grasping, base motion, reset behavior and CSV export. Both require the same GPU and runtime as the desktop app.

```powershell
.\Start-Lab.cmd --no-robot --config configs/collision.json --headless --seconds 3
.\Start-Lab.cmd --test
```

Look for **Saved** after the first run and **PASS** after the second. Test details are in **checks.json** under the timestamped checks folder in your output directory.

## What moves when the arm reaches?

In the empty-cabin test, rotating joint 1 by 30 degrees shifted the fixed robot's center of mass by **62.5 mm**. With a free base, the robot's center of mass ended within **0.001 mm** of its starting position even as the base rotated. The [reference runs](docs/results.md#one-joint-in-an-empty-cabin) explain how to read these values from **checks.json**.

- [Compare all three mounts](docs/results.md#base-motion-during-interception) with the same incoming sphere and measure the peak base motion from CSV.
- [Follow the momentum](docs/results.md#following-the-momentum) from capture to release. Reconstruct the moving center of mass, measure motion within the gripper and predict where the sphere will coast.
- [Try a microgravity experiment](docs/results.md#two-spheres-in-microgravity) with two freely drifting spheres and no robot.
- [Compare automatic and manual control](docs/results.md#a-moving-target-and-an-open-hand) and see [why a constant gap can be misleading](docs/physics.md#what-counts-as-a-grasp).

## Environment

| Incoming drift | Contact and carry | Released drift |
| --- | --- | --- |
| ![Target before contact](media/incoming.png) | ![B601 carrying the target](media/grasp.png) | ![Target after release](media/outgoing.png) |

- A simplified, ISS-inspired closed cabin with colliding walls, decks, hatches and sloping corner panels. Hiding a wall for viewing leaves its collision geometry active.
- One Seeed Studio reBot Arm B601-RS by default. Add or remove arms. Each has six revolute joints and a parallel gripper.
- Mount the arm on a fixed support, let it float freely or attach it to a floating carrier with its own mass and inertia. Neither floating mode uses a hidden pose controller.
- Configurable spheres, cubes, cuboids, cylinders, capsules and cones. Choose count, color, size, mass, pose, linear velocity and angular velocity. Use zero objects for baseline tests and a seed to repeat initial conditions.
- Earth, Mars, Moon, Zero and Custom gravity. The field applies to all dynamic bodies. The cabin stays anchored in the world frame.
- An English control panel for manual joint and gripper control, reset and playback. The short-range controller uses simulated pose and velocity to time its grasp.
- CSV export of round number, target properties, simulation time, body poses, linear and angular velocities, and joint angles in SI units.

Read the [physics notes](docs/physics.md) for experiments and assumptions. See the [robot source](docs/robot-source.md) for the reference mechanical description.

These experiments explore idealized mechanics. The controller uses simulator state and a narrow approach corridor. Results do not measure visual perception, hardware performance or orbital readiness.

## License

Original zerogravity software and documentation use the [Apache License 2.0](LICENSE). NVIDIA software and upstream robot assets retain their own terms. See the [robot source and licensing notes](docs/robot-source.md).
