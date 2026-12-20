# Robot source

[Project](../README.md) · [All guides](README.md) · [Asset cache](#robot-assets) · [Licensing](#attribution-and-licensing)

The robot is the Seeed Studio reBot Arm B601-RS. The [reference revision](https://github.com/Seeed-Projects/reBot-DevArm/tree/35e9b94cd60e7b5b34b570e0a8e8e86319216ba7/Rebot_Arm_description/RS) is pinned for reproducibility.

- [URDF](https://github.com/Seeed-Projects/reBot-DevArm/blob/35e9b94cd60e7b5b34b570e0a8e8e86319216ba7/Rebot_Arm_description/RS/urdf/ReBot_Arm_RS.urdf)
- The upstream URDF has SHA-256 `537a2f5a4ba71eeefe49f09fb9f56379f63635f44835147a4e44da3cac944425`.
- The description contains ten links, six revolute joints, two prismatic finger joints and a fixed gripper mount. It references 32 distinct mesh paths.

## Robot assets

The launchers run [assets.py](../assets.py) automatically before starting Isaac Sim. To prefetch or check assets separately, run this from the extracted folder with the environment from the [setup guide](setup.md#prepare-a-clean-environment).

```powershell
& "..\zg620\Scripts\python.exe" .\assets.py
```

The final line prints the path of the verified URDF. All 33 files must match the Git blob IDs in [robot-files.json](../robot-files.json). The loader reads only the pinned mechanical files from `raw.githubusercontent.com`.

- **Default cache** uses `$HOME\.cache\zerogravity\<revision>`. To move the cache, set `$env:ZG_CACHE` to a writable parent directory before starting. The loader appends the revision and fetches missing or mismatched files.
- **Existing RS directory** takes precedence over the cache. Set `$env:ZG_B601_RS` to the folder containing `urdf\ReBot_Arm_RS.urdf` and `meshes`. For a prefetched copy, point to the revision directory itself. This override verifies files in place and never replaces them.
- **Verification failed** means you should check the pinned revision, folder nesting and file bytes, including line endings. Use `Remove-Item Env:ZG_B601_RS -ErrorAction SilentlyContinue` to return to cache mode in this PowerShell session. No local asset files are removed.
- **Without a robot** use `.\Start-Lab.cmd --no-robot --config .\configs\collision.json`. This disables adding arms for that session. A local robot cache alone does not guarantee that all Isaac Sim extensions are available offline.

## What the simulation imports

[robot.py](../robot.py) reads link masses, COM offsets, inertia tensors, joint frames, axes and position limits from the pinned URDF. Its ten link masses sum to **6.5503 kg**. The default carrier brings the moving assembly to **18.5503 kg** before any target is included. The support column in fixed mode is static.

[geometry.py](../geometry.py) diagonalizes the inertia tensors to obtain principal moments and axes. The pinned file has zero inertial-frame rotations. Moving joint axes in this model are aligned with local Z or -Z. The loader is specific to this robot. Check frame rotations, joint axes and collisions before adapting it to another URDF.

The lab starts with joint targets of 0, 101, 128, -23, 0 and 0 degrees and 0.037 m travel per finger. Demo changes the initial wrist roll to suit the approach. The slide readings describe individual joint travel. The actual contact gap also depends on pad geometry. The linear drive limit of 20 N per finger is a simulation setting. Actual gripping force depends on the contact.

Visual meshes come from the upstream model. Collision detection uses one convex hull for each non-finger link and two boxes per finger to separate the pad and rear carriage. Self-contact inside the articulation is disabled. See [grasp interpretation](physics.md#what-counts-as-a-grasp) for the limits of this approximation.

## Attribution and licensing

The B601-RS design and the robot shown in the simulation screenshots come from Seeed Studio's reBot-DevArm project. Copyright 2026 Seeed Studio Co., Ltd. The pinned upstream README identifies CERN-OHL-W-2.0 for the hardware design and Apache-2.0 for firmware. Check the upstream terms for the component you use. The Apache license in this repository covers the original zerogravity code and documentation.

The loader resolves assets from the pinned upstream version or a local copy of its RS directory. No robot meshes, converted robot files or third-party runtime binaries are bundled here. See the [upstream licensing notes](https://github.com/Seeed-Projects/reBot-DevArm/blob/35e9b94cd60e7b5b34b570e0a8e8e86319216ba7/README.md#-license) and [license text](https://github.com/Seeed-Projects/reBot-DevArm/blob/35e9b94cd60e7b5b34b570e0a8e8e86319216ba7/LICENSE).
