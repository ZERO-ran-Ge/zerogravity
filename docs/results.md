# Reproducing the reference runs

[Setup](../README.md#runtime-requirements) | [Physics](physics.md) | [CSV fields](experiments.md#trajectories)

These measurements come from the public [v0.1.0 simulator](https://github.com/ZERO-ran-Ge/zerogravity/tree/v0.1.0) on Windows with Python 3.12.14, Isaac Sim 6.2.0, PyTorch 2.11.0+cu130 and CPU PhysX at 240 Hz. Run the PowerShell commands from the extracted project folder. Times are simulated seconds. Keep the original configs. Use the reported precision to compare scales, and use the checks in [check_lab.py](../check_lab.py) for pass criteria.

## One joint in an empty cabin

Which point stays still when a floating robot moves? Run the regression suite once for this test, the drop test and the interception timing below.

```powershell
.\Start-Lab.cmd --test --output .\measurements\checks
```

Look for `PASS`. Our run passed 41 checks. In `measurements\checks\checks-*\checks.json`, the entries `fixed`, `free` and `carrier` each report three values in order. They are the measured angle of joint 1 in degrees, the Z component of the base quaternion and the distance between initial and final system centers of mass (COM).

One B601-RS starts at rest in zero gravity with no target. Command joint 1 from 0 to 30 degrees. Measure after 360 steps (1.5 s). Include all ten links and, when present, the 12 kg carrier. Exclude the cabin and support.

| Mount | Joint 1 (deg) | Base quaternion Z | COM displacement (mm) |
| --- | ---: | ---: | ---: |
| fixed | 29.9997 | 0.0000 | 62.512 |
| free | 29.9963 | 0.2417 | 0.000228 |
| carrier | 29.9993 | 0.0400 | 0.000307 |

The anchored arm moves its COM by about 6.25 cm. Both floating systems rotate their bases while their COM endpoints stay within 0.001 mm of the starting points. These small residuals describe numerical behavior in one run. The check allows 5 mm of endpoint displacement for floating systems. A quaternion component is dimensionless. Use all four components for a rotation angle.

## Base motion during interception

Run a complete six-second demo round for each mount. Seed 8930 produces the same incoming sphere in all three runs (38 mm diameter, 75 g, sector -Y, speed 0.093338 m/s). The free arm steers with the wrist and extends the elbow. For a comparison with identical joint commands, use the empty-cabin test above.

```powershell
foreach ($mode in 'fixed', 'free', 'carrier') {
    .\Grasp-Demo.cmd --mount $mode --seed 8930 --headless --seconds 6 --output ".\measurements\$mode"
    if ($LASTEXITCODE) { throw "Demo failed for $mode" }
}
```

| Mount | Peak base displacement (mm) | Peak base rotation (deg) |
| --- | ---: | ---: |
| fixed | 0.00 | 0.00 |
| free | 30.58 | 39.63 |
| carrier | 22.89 | 15.06 |

Each column takes a separate maximum over 361 samples at 60 Hz. The peaks may occur at different times. Displacement measures the distance from the initial base origin. Rotation measures the shortest angle from the initial orientation. Neither measures COM drift or grasp reliability.

To calculate the table, save this as `measurements/compare.py` and run `py -3.12 compare.py` from inside `measurements`. It reads the latest run in each folder using only the Python standard library.

```python
from pathlib import Path
import csv, math

def pose(row):
    return tuple(float(row[k]) for k in ("x_m", "y_m", "z_m"))

for mode in ("fixed", "free", "carrier"):
    path = max(Path(mode).glob("run-*/motion.csv"))
    with path.open(newline="") as stream:
        rows = [r for r in csv.DictReader(stream)
                if r["body"] == "/World/Arm0/base_link" and r["round"] == "1"]
    start = pose(rows[0])
    mm = max(1000 * math.dist(start, pose(r)) for r in rows)
    # The base starts at the identity rotation in these scenes.
    deg = max(math.degrees(2 * math.atan2(
        math.hypot(float(r["qx"]), float(r["qy"]), float(r["qz"])),
        abs(float(r["qw"])))) for r in rows)
    print(f"{mode:7} {len(rows)} samples  {mm:.2f} mm  {deg:.2f} deg")
```

## A moving target and an open hand

Run the default lab twice. Both trials start with the same 85 g cube on the same approach to the carrier-mounted arm. Manual mode leaves the hand open throughout this unattended trial.

```powershell
.\Start-Lab.cmd --seed 8930 --speed 0.10 --manual --headless --seconds 4 --output .\measurements\manual
.\Start-Lab.cmd --seed 8930 --speed 0.10 --headless --seconds 4 --output .\measurements\auto
```

Read `z_m` and `vz_m_s` for `/World/Object000` in the last sample of each `motion.csv`.

| Mode | Initial Z (m) | Final Z (m) | Final Z velocity (m/s) |
| --- | ---: | ---: | ---: |
| Manual | 0.31627 | -0.07427 | -0.09763 |
| Auto | 0.31627 | 0.19289 | -0.00114 |

In Manual the cube keeps its launch velocity. In Auto its trajectory changes during the reach and sweep. The separate `lab active grasp` check reports `Holding` and a 0.10 mm distance from the cube origin to the nominal pinch point at 4 s. This measures alignment. It cannot establish the load the fingers could resist.

The `lab speed response` check changes the approach speed from 0.10 to 0.16 m/s. The controller starts closing at 1.033 s and 0.567 s respectively. Those are command times. Actual contact can occur later. With a stationary target, `no blind closure` finds no trigger in the first 2 s.

### Transport and release

For the fixed-base demo with seed 8930, the `contact transport` check measured 144.0 mm of target displacement between steps 379 and 753. At the second sample the sphere was 17.4 mm from the midpoint of the two finger link origins. In `outgoing free drift` it traveled 305.5 mm from 4 to 6 s with unchanged velocity at the two endpoints. These checks cover different parts of the same trial. The finger midpoint and the nominal pinch point used by the lab controller are different reference points.

## Drop test

Release a 100 mm sphere from rest at Z = 0.600 m. Read the sphere center after 60 steps (0.25 s) with gravity along -Z. The `Custom` check explicitly selects 2.0 m/s^2. The default config stores 2.5 for that field.

| Check | Gravity (m/s^2) | Continuous Z (m) | Measured Z (m) |
| --- | ---: | ---: | ---: |
| Zero | 0 | 0.600000 | 0.600000 |
| Moon | 1.62 | 0.549375 | 0.548531 |
| Mars | 3.71 | 0.484063 | 0.482130 |
| Earth | 9.81 | 0.293438 | 0.288328 |
| Custom | 2.00 | 0.537500 | 0.536458 |

The Earth case falls about 5.11 mm farther than the continuous solution. A simple velocity-first update with step $h$ gives $z_n=z_0-gh^2 n(n+1)/2$. At $h=1/240$ s and $n=60$ it predicts 0.288328 m, consistent with the observation. This comparison applies to unconstrained motion under constant acceleration. The check allows a 9 mm difference from the continuous solution.

## Two spheres in microgravity

Save the following as `micro.json` in the project folder. This is an example of a small residual acceleration relative to the cabin. Both spheres receive the same initial velocity.

```json
{
  "gravity": "Custom", "custom_g": 0.0001, "direction": [0, 0, -1],
  "robots": 0, "count": 0,
  "objects": [
    {"shape": "Sphere", "size": 0.08, "color": [0.1, 0.7, 0.8],
     "position": [-0.5, 0, 0], "velocity": [0.05, 0, 0]},
    {"shape": "Sphere", "size": 0.08, "color": [0.9, 0.4, 0.1],
     "position": [-0.5, 0.2, 0], "velocity": [0.05, 0, 0]}
  ]
}
```

```powershell
.\Start-Lab.cmd --no-robot --config .\micro.json --headless --seconds 10 --output .\measurements\micro
```

At 10 s both centers reached Z = -0.005002 m, close to the predicted -0.005000 m. Their separation remained 0.200 m despite a 0.120 m surface gap. They never touched. This gives a useful negative control for any grasp detector based on constant distance.

## Two spheres in collision

```powershell
.\Start-Lab.cmd --no-robot --config .\configs\collision.json --headless --seconds 3 --output .\measurements\collision
```

The [scene](../configs/collision.json) starts two 180 mm spheres 1.2 m apart center to center, approaching at 0.60 m/s relative speed. Geometric contact is expected near (1.2 - 0.18) / 0.60 = 1.70 s. Use the first and last `vx_m_s` samples before either sphere reaches a wall.

| Body | Mass (kg) | Initial velocity (m/s) | Final velocity (m/s) |
| --- | ---: | ---: | ---: |
| `/World/Object000` | 0.4 | +0.300000 | -0.424896 |
| `/World/Object001` | 0.7 | -0.300000 | +0.114226 |

Total X momentum rounds to -0.090000 kg m/s at both endpoints. Translational kinetic energy drops from 0.04950 to 0.04067 J. Dividing the separation speed by the approach speed gives an effective restitution of 0.8985, close to the configured 0.9. See [impact mechanics](physics.md#impact-and-friction) for the calculation.

These are individual simulation runs. Repeat across seeds, shapes and speeds before estimating success rates. Report the mount, controller, simulator version, sampling rate and failure criteria alongside any aggregate result.
