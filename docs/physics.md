# Physics notes

## 1. Gravity changes acceleration

Use a right-handed world frame with +Z up. Each preset represents a uniform downward field in a stationary cabin. Custom gravity takes a finite, nonnegative magnitude in meters per second squared.

| Preset | Approximate g (m/s^2) |
| --- | ---: |
| Earth | 9.81 |
| Mars | 3.71 |
| Moon | 1.62 |
| Zero | 0 |
| Custom | User-defined |

For an object released from rest, the drop before contact is g t^2 / 2. A sphere with 1 meter of clearance below its lowest point reaches the floor after about 0.45 s on Earth, 0.73 s on Mars and 1.11 s on the Moon. Collision margins and time stepping affect the first reported contact.

In zero gravity, removing weight does not remove inertia. A body at rest stays at rest without other forces. Give it an initial velocity to see it drift. This approximation omits orbital gradients, drag and spacecraft disturbances. With gravity enabled, an unsupported robot falls along with the other bodies.

## 2. A free arm moves its own base

Consider the robot alone, with total mass M and center of mass R. Its linear momentum is P = M dR/dt. The rate of change of P equals the sum of external forces. The rate of change of angular momentum about R equals the external torque about R.

In zero gravity, start at rest with no contacts or external damping. Internal joint torques can rotate and translate the base while leaving the whole robot's center of mass stationary. Track all links, including the gripper. Measuring only the base origin gives a different result. A fixed mount exchanges forces and torques with the cabin, so the robot alone is no longer isolated.

## 3. A collision exchanges momentum

For two isolated bodies, the impulse on A is equal and opposite to the impulse on B. Compare mA vA + mB vB immediately before and after impact. Kinetic energy can decrease in a dissipative contact. Include external impulses when either object touches a wall or a mounted robot.

## 4. A steady gap can be misleading

Two bodies with the same velocity can drift together without touching. A short interval of constant separation alone cannot establish a grasp. Change the motion of one body and observe whether the other follows. This observation illustrates one limitation of visual inspection. It does not establish load capacity or grasp reliability.

## Measurement practice

Record the initial state, gravity, time step and base constraint. Compare physics time rather than rendered frames. Repeat the run with a smaller step before interpreting small discrepancies. Treat contacts, joint limits and collision geometry as part of the experiment.
