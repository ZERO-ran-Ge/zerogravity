# Reproducing the reference runs

[Project](../README.md) · [All guides](README.md) · [Setup](setup.md) · [Physics](physics.md) · [CSV fields](experiments.md#trajectories)

These measurements come from the public [v0.1.0 simulator](https://github.com/ZERO-ran-Ge/zerogravity/tree/v0.1.0) on Windows with Python 3.12.14, Isaac Sim 6.2.0, PyTorch 2.11.0+cu130 and CPU PhysX at 240 Hz. The v0.1.1 verification repeated the 41 in-engine checks and the three six-second interception runs with seed 8930. The base motion and capture measurements matched the reference values at the precision shown.

Run the PowerShell commands from the extracted project folder. Times are simulated seconds. Keep the original configs. Use the reported precision to compare scales, and use the checks in [check_lab.py](../check_lab.py) for pass criteria.

## Choose the comparison

| Question | Experiment | Hold constant |
| --- | --- | --- |
| Does moving one joint move the base? | [Empty cabin](#one-joint-in-an-empty-cabin) | The commanded joint angle |
| What happens during a catch? | [Three mounts](#base-motion-during-interception) | The incoming sphere and seed. The controller varies by mount. |
| Does the sphere move within the hand? | [Carry and release](#following-the-momentum) | The time window and reference frame |
| Can the recorder resolve a collision? | [Two spheres](#two-spheres-in-collision) | The initial state and sampling interval |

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

![Three mounts at 4.5 seconds, showing instantaneous displacements and rotations](../media/bases.png)

**Read the labels as a snapshot.** The table below reports peaks over the whole round, so a value in this image may be lower.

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

Use the [analysis command below](#recalculate-both-tables) to calculate both peak values directly from the base link. Each reference run starts with the identity base orientation.

## Following the momentum

The [three six-second runs](#base-motion-during-interception) above start with identical sphere velocities. Follow the speed in the cabin frame through capture, the arm sweep and release. All three curves coincide on approach. The shaded windows mark the intervals analyzed below.

![Sphere speed falls during capture and settles at 152.8, 71.1 and 29.2 mm/s for the fixed, carrier and free runs](../media/target-speed.png)

| Mount | Speed at 6 s (m/s) | Net impulse magnitude (mN s) | Peak shift in hand frame (mm) | Coast prediction error (mm) |
| --- | ---: | ---: | ---: | ---: |
| fixed | 0.152758 | 18.1776 | 0.0052 | 0.00195 |
| free | 0.029197 | 7.5799 | 0.0055 | 0.00637 |
| carrier | 0.071080 | 12.2335 | 0.0063 | 0.00418 |

- **Impulse over 0 to 6 s** uses the [vector velocity change](physics.md#why-the-released-object-can-speed-up) of the 75 g sphere. It combines capture and release. It cannot recover peak finger force.
- **Carry from 1.6 to 3.1 s** measures the largest change of the sphere center from its position at 1.6 s in the [moving hand frame](physics.md#measuring-slip-in-a-moving-hand). The sphere travels across the cabin with very little relative motion. This metric cannot detect spin or establish a force margin.
- **Coast from 4 to 6 s** predicts the endpoint from the 4 s position and velocity. The sampled sphere velocity stayed constant throughout this window in each run. Small residuals describe numerical agreement within this simulation.

### Does the center of mass stay still?

The incoming sphere gives the complete floating system a small initial velocity. The [momentum prediction](physics.md#when-the-target-brings-momentum) includes the sphere, all ten robot links and any carrier. At each of 361 timestamps the analysis transforms the URDF mass offsets into world coordinates and compares the reconstructed COM with the predicted straight line.

| Mount | Total mass including sphere (kg) | Predicted travel in 6 s (mm) | Largest deviation from prediction (mm) |
| --- | ---: | ---: | ---: |
| free | 6.6253 | 6.3397 | 0.00139 |
| carrier | 18.6253 | 2.2551 | 0.00732 |

In the free run the base moves up to 30.58 mm, while the combined COM follows its predicted path to within 0.002 mm at the sampled times. These measurements refer to different points. The fixed run has a support reaction, so it has no row in this table.

### Recalculate both tables

Run the [three demo commands](#base-motion-during-interception) first. From the project root, use Python 3.12. The following PowerShell example uses the interpreter from the [setup guide](setup.md#prepare-a-clean-environment). The [analysis script](analyze_capture.py) uses only the Python standard library. The first command after interpreter selection verifies or downloads the [pinned model](robot-source.md#robot-assets).

```powershell
$python = (Resolve-Path "..\zg620\Scripts\python.exe").Path
$urdf = & $python .\assets.py | Select-Object -Last 1
if ($LASTEXITCODE) { throw "Could not verify robot assets" }
foreach ($mode in 'fixed', 'free', 'carrier') {
    $run = Get-ChildItem ".\measurements\$mode" -Directory -Filter 'run-*' | Sort-Object Name -Descending | Select-Object -First 1
    if (!$run) { throw "Missing run for $mode" }
    & $python .\docs\analyze_capture.py $urdf $run.FullName
    if ($LASTEXITCODE) { throw "Analysis failed for $mode" }
}
```

Check the printed folder, mount, shape and seed. The script reads round 1 of the newest run in each folder. The time windows assume the default six-second demo with seed 8930. For another seed, inspect the motion before treating these windows as carry and coast. The free arm uses different steering and transport commands, so these data compare complete behaviors. They cannot isolate the effect of base inertia alone.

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
