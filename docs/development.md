# Developer guide

[Project](../README.md) · [All guides](README.md) · [Installation](setup.md) · [Reference runs](results.md)

## Trace one catch

The desktop and headless runners share one simulation loop. To explain an unexpected catch, start with the saved scene and identify the launcher. The same settings file contains both Lab and Demo fields.

| Stage | Source | Check first |
| --- | --- | --- |
| Start | [Start.cmd](../Start.cmd) · [run.py](../run.py) | Which interpreter runs? Which CLI arguments override the JSON? |
| Prepare | [settings.py](../settings.py) · [assets.py](../assets.py) | Validate ranges and verify the pinned robot files before loading the scene. |
| Build | [cabin.py](../cabin.py) · [robot.py](../robot.py) · [geometry.py](../geometry.py) | Inspect collision geometry, mass and joint drives separately from visual meshes. |
| Intercept | [intercept.py](../intercept.py) | Find the sampled approach, hand coordinates and controller phase. The controller receives simulator state. |
| Advance and record | [lab.py](../lab.py) | Follow `Lab.step`, then `Lab.sample`. Each CSV timestamp has one row per tracked body. |
| Interact | [panel.py](../panel.py) | Check whether the user applied edits, reset the scene or entered manual control. |
| Verify | [check_lab.py](../check_lab.py) · [analyze_capture.py](analyze_capture.py) | The first runs inside Isaac Sim. The second reads exported CSV files with standard Python. |

## Respect the three clocks

![PhysX advances every step. The automatic controller updates every other step, and CSV recording samples every fourth step.](../media/sampling.svg)

The physics rate is 240 Hz. Feedback runs at 120 Hz and the recorder samples at 60 Hz. Starting a recording emits the current state immediately. For a six-second recording beginning at time zero, expect 361 timestamps including both endpoints. A force spike can fit between recorded states.

When modifying the recorder, retain round boundaries, units and quaternion order. Changes to the clock or column names also affect [the analysis](analyze_capture.py) and [the CSV field guide](experiments.md#reading-the-csv).

## Test a change

Run these commands from the extracted project folder. The first two use the standard library only. The final command needs the [configured Isaac Sim environment](setup.md).

```powershell
py -3.12 -B -m unittest discover -s tests
py -3.12 -B run.py --help
.\Start-Lab.cmd --test
```

Look for **PASS** and inspect `checks.json`. For controller changes, run the [three seeded demos](results.md#base-motion-during-interception) and compare the peak base motion, speed at six seconds and hand-relative displacement. For a common joint command, use the [empty cabin](results.md#one-joint-in-an-empty-cabin).

## Keep experiments reproducible

Record the revision, launcher, seed, simulation duration and resolved scene settings. Keep the three [output files](experiments.md#trajectories) together in a fresh directory. Compare each observation with the same frame, sample window and unit. Report failed attempts alongside successes. Changing mount also changes the interception motion in the free-arm demo, so the comparison cannot isolate the effect of carrier mass.
