# Robot source

The robot is the Seeed Studio reBot Arm B601-RS. The [reference revision](https://github.com/Seeed-Projects/reBot-DevArm/tree/35e9b94cd60e7b5b34b570e0a8e8e86319216ba7/Rebot_Arm_description/RS) is pinned for reproducibility.

- [URDF](https://github.com/Seeed-Projects/reBot-DevArm/blob/35e9b94cd60e7b5b34b570e0a8e8e86319216ba7/Rebot_Arm_description/RS/urdf/ReBot_Arm_RS.urdf)
- SHA-256 of the upstream URDF bytes: 537a2f5a4ba71eeefe49f09fb9f56379f63635f44835147a4e44da3cac944425
- The description contains ten links, six revolute joints, two prismatic finger joints and a fixed gripper mount. It references 32 distinct mesh paths.

The importer uses the pinned link masses, principal inertias, inertial offsets, joint axes and position limits. It generates one convex collision hull per rigid arm link and two simplified proxies per finger. Self-contact inside the articulation is not modeled. The display geometry comes from the upstream visual meshes.

Run **python assets.py** to prefetch the 33 files. Each is checked against the Git blob ID in robot-files.json. The default cache is ~/.cache/zerogravity. Set ZG_CACHE to move it, or set ZG_B601_RS to your pinned RS directory with urdf and meshes subdirectories. A local override never downloads or replaces files. On a machine without robot assets, **--no-robot** skips retrieval and disables adding robots for that session.

## Attribution and licensing

The B601-RS design and the robot shown in the simulation screenshots come from Seeed Studio's reBot-DevArm project. Copyright 2026 Seeed Studio Co., Ltd. The pinned upstream README identifies CERN-OHL-W-2.0 for the hardware design and Apache-2.0 for firmware. Check the upstream terms for the component you use. The Apache license in this repository covers the original zerogravity code and documentation.

The loader resolves assets from the pinned upstream version or a local copy of its RS directory. No robot meshes, converted robot files or third-party runtime binaries are bundled here. See the [upstream licensing notes](https://github.com/Seeed-Projects/reBot-DevArm/blob/35e9b94cd60e7b5b34b570e0a8e8e86319216ba7/README.md#-license) and [license text](https://github.com/Seeed-Projects/reBot-DevArm/blob/35e9b94cd60e7b5b34b570e0a8e8e86319216ba7/LICENSE).
