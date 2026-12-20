# ZeroGravity guides

[Project home](../README.md) · [Install](setup.md) · [Run a scene](experiments.md) · [Interpret a result](physics.md) · [Reproduce a run](results.md)

## First experiment

1. [Verify the environment](setup.md#verify-the-lab). For a quick check without robot assets, start the two-sphere collision.
2. [Catch a cube](experiments.md#start-lab). Watch **Bench** for motion of the carrier, then use **Grip** for a closer view of the fingers.
3. [Run a six-second demo](experiments.md#grasp-demo). Select a base and keep the seed fixed when comparing runs.
4. [Recalculate the measurements](results.md#recalculate-both-tables). Compare the moving base, the target and the center of mass separately.

## Find the right measurement

| Question | What to inspect | Where to go |
| --- | --- | --- |
| Why does the arm turn when it reaches? | Motion of the base origin and all link centers of mass | [Recoil](physics.md#where-the-reaction-goes) · [Single joint](results.md#one-joint-in-an-empty-cabin) |
| Did the object slip? | Change of the target center in hand coordinates and a separate check for spin | [Moving frames](physics.md#measuring-slip-in-a-moving-hand) · [Carry window](results.md#following-the-momentum) |
| Why is the object faster after release? | Change in the velocity vector of the target | [Impulse](physics.md#why-the-released-object-can-speed-up) · [Coasting](results.md#following-the-momentum) |
| Can I trust one frame of contact? | Sampling interval, missing impacts and available signals | [Recorder timing](experiments.md#reading-the-csv) · [Grasp limits](physics.md#what-counts-as-a-grasp) |
| What if I remove the arm? | Gravity direction and sphere trajectories | [Drop](results.md#drop-test) · [Drift](results.md#two-spheres-in-microgravity) · [Impact](results.md#two-spheres-in-collision) |

## Build on the project

- **Change a scene** with the [JSON field guide](experiments.md#configuration). For a clean USD stage, [reuse the empty cabin](experiments.md#reusing-the-cabin).
- **Collect trajectories** using the [record and replay guide](experiments.md#trajectories). Save the scene, timing and motion together.
- **Change code** with the [developer guide](development.md). It maps the controller, solver and recorder to their source files.
- **Check provenance** in [robot source and licensing](robot-source.md). For launch, cache and placement problems, see [troubleshooting](experiments.md#troubleshooting).
