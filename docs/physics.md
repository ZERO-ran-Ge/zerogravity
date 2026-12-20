# Physics of a floating manipulator

[Project](../README.md) · [All guides](README.md) · [Reference runs](results.md) · [Configuration](experiments.md#configuration) · [Robot model](robot-source.md)

A free arm rotates its base when it reaches. A nearby object can follow the hand for a while without touching it. To interpret either observation, first choose the system whose motion you want to explain, then identify the forces crossing its boundary.

Explore [base recoil](#why-a-free-base-changes-the-reach), [incoming momentum](#when-the-target-brings-momentum), [contact impulse](#impact-and-friction), [motion in the hand frame](#measuring-slip-in-a-moving-hand) and [release speed](#why-the-released-object-can-speed-up).

## Gravity in the cabin frame

The cabin is stationary in a right-handed, Z-up world. Distances are in meters, time in seconds and mass in kilograms. All dynamic bodies experience the same acceleration $\mathbf a=g\,\mathbf d/\|\mathbf d\|$. The `direction` vector defaults to [0, 0, -1] and applies to **every** gravity preset. Only `Custom` reads `custom_g`.

| Preset | Magnitude (m/s^2) | Time to fall 1 m from rest |
| --- | ---: | ---: |
| Earth | 9.81 | 0.452 s |
| Mars | 3.71 | 0.734 s |
| Moon | 1.62 | 1.111 s |
| Zero | 0 | Stays at rest |
| Custom | 0 to 50 | Depends on the chosen magnitude |

For a body in free flight, the center of mass (COM) follows

$$
\mathbf r(t)=\mathbf r_0+\mathbf v_0 t+\tfrac{1}{2}\mathbf a t^2.
$$

At zero gravity an object retains its mass, inertia and initial velocity. A floating arm also accelerates when gravity is enabled. A fixed mount transmits the reaction to the cabin.

**Microgravity example.** Set `Custom` to 0.0001 m/s^2 along -Z. A sphere with zero initial vertical velocity drops 5 mm in 10 s relative to the cabin. A second freely drifting sphere experiences the same acceleration, so the acceleration cancels in their relative motion. In the [two-sphere experiment](results.md#two-spheres-in-microgravity), both spheres drop together while their surface gap stays at 120 mm.

This is a local model of motion relative to a rigid cabin. Zero gravity approximates shared free fall. A small uniform field models a prescribed residual acceleration. The scene does not integrate an orbit, gravity gradients, rotating-frame forces, vehicle attitude control, air flow or structural vibration.

## Where the reaction goes

| System under study | External interactions to count |
| --- | --- |
| Fixed arm alone | Support reactions, gravity and target or wall contacts |
| Floating arm alone | Gravity and contacts with other bodies |
| Arm plus floating carrier | Gravity and contacts outside the assembly. The attachment forces are internal. |
| Floating assembly plus target | Gravity and cabin contacts. Finger forces on the target are now internal. |

Consider the last system in zero gravity, away from all walls. The motors can do work and redistribute momentum among the links. They cannot change the total linear or angular momentum of this isolated system. If the target arrives with momentum, the combined COM already has a velocity before the grasp.

For link $i$, let $\mathbf p_i$ and $Q_i$ be its world origin and orientation, and $\mathbf c_i$ its local COM offset. With mass $m_i$ and total mass $M$, compute

$$
\mathbf r_i=\mathbf p_i+Q_i\mathbf c_i,\qquad
\mathbf R=\frac{1}{M}\sum_i m_i\mathbf r_i,\qquad
\mathbf P=M\dot{\mathbf R}.
$$

Use each rigid body once. For a carrier run include `/World/Arm0/Carrier`. The CSV provides body origins and orientations. Read local offsets and masses from the model, as the `com()` routine in [check_lab.py](../check_lab.py) does on the live stage. Averaging link origins would give each link equal weight and ignore the offsets.

Angular momentum about the system COM includes both spin and motion of the link centers. Let $I_i^W$ be the inertia tensor about the link COM expressed in world axes and $\mathbf v_i$ the velocity of that COM.

$$
\mathbf H_R=\sum_i \left[I_i^W\boldsymbol\omega_i+
(\mathbf r_i-\mathbf R)\times m_i(\mathbf v_i-\dot{\mathbf R})\right].
$$

The rates of change of $\mathbf P$ and $\mathbf H_R$ equal the net external force and external torque about $\mathbf R$, respectively. This explains how a base can counter-rotate while the COM remains nearly stationary. In the [30-degree joint test](results.md#one-joint-in-an-empty-cabin) the two floating systems each end within 0.001 mm of their initial COM. The test measures endpoint position. A full angular momentum audit would also require all link inertias and velocities throughout the motion.

The default carrier adds 12 kg with principal moments (0.24, 0.35, 0.49) kg m^2. Its center starts 0.11 m below the base. To isolate the effect of inertia, keep mass, mount, initial pose and joint command fixed while varying the moments. Changing from `free` to `carrier` in the demo also changes the interception strategy.

## Why a free base changes the reach

Imagine two coaxial rotors, a base with inertia $I_b$ and an arm with inertia $I_a$. Let $\theta$ be the absolute base angle and $q$ the relative joint angle. Starting from rest with no external torque, their angular momenta sum to zero.

$$
I_b\dot\theta + I_a(\dot\theta+\dot q)=0,\qquad
\dot\theta=-\frac{I_a}{I_b+I_a}\dot q.
$$

With equal inertias, a 30-degree joint motion turns the base by -15 degrees. The arm advances only 15 degrees in the world. If the base has nine times the arm's moment of inertia about that axis, the same command turns the base by -3 degrees. This two-rotor example assumes constant inertias about a shared axis. The B601 changes its mass distribution as it folds and extends.

For the full robot, collect base linear and angular velocity into a six-vector $V_b$. Let $\dot q$ contain all moving joint rates. For the isolated robot starting from rest, express the zero-momentum condition and hand velocity in consistent frames.

$$
0=H_b V_b+H_{bq}\dot q,\qquad
V_h=J_b V_b+J_q\dot q.
$$

Here $H_b$ maps base motion to momentum and $H_{bq}$ maps joint motion to momentum. The two Jacobians map those same motions to hand velocity. Eliminate the base velocity to obtain the **generalized Jacobian**.

$$
V_h=\left(J_q-J_b H_b^{-1}H_{bq}\right)\dot q.
$$

The second term accounts for recoil. It can cancel part of a joint's contribution to hand motion. This helps explain why the demo uses wrist steering on the bare arm. The implementation uses a feedback rule. It does not evaluate this matrix online. When the target pushes back, the robot alone can acquire momentum and the zero-momentum equation above no longer applies. See the [spacecraft-manipulator dynamics tutorial](https://www.frontiersin.org/journals/robotics-and-ai/articles/10.3389/frobt.2018.00041/full) for the general derivation.

## When the target brings momentum

The [empty-cabin test](results.md#one-joint-in-an-empty-cabin) starts from rest. The grasp demo starts with a moving object. To compare them, include the target from the first sample and keep that system boundary even after release.

Let $M_r$ include the arm and any floating carrier. A target with mass $m$ arrives with world velocity $\mathbf u$. In zero gravity without wall contact, the combined COM follows

$$
\mathbf R(t)=\mathbf R(0)+\frac{m\mathbf u}{M_r+m}t.
$$

For a 75 g sphere moving at 0.093338 m/s, the bare arm and sphere together have a COM speed of 1.057 mm/s. Adding a 12 kg carrier changes that speed to 0.376 mm/s. The COM keeps moving through capture, transport and release. A useful conservation check measures the distance from this **moving prediction** at every sample. Comparing each sample with the initial position would mistakenly count the incoming momentum as solver error.

A fixed support can supply an external impulse. The [reconstruction experiment](results.md#following-the-momentum) therefore applies this prediction only to the floating runs.

## Impact and friction

During a brief isolated collision the impulses on the two bodies are opposite. For a central impact along X, take A on the left, moving toward B. Write $u$ for velocity before and $v$ for velocity after impact.

$$
m_A(v_A-u_A)=-m_B(v_B-u_B),\qquad
e=\frac{v_B-v_A}{u_A-u_B}.
$$

In the [collision example](results.md#two-spheres-in-collision), total momentum is conserved to the precision shown, while kinetic energy decreases. The measured speed ratio describes that contact pair. The `bounce` value is a material input. For an oblique impact, compare normal velocities at the contact points, including the contribution of rotation.

Friction can transmit a tangential load while the jaws squeeze. In an ideal Coulomb model a sticking contact requires $\|\mathbf F_t\|\leq\mu F_n$. Two symmetric pads each applying normal force $N$ can supply at most $2\mu N$ of tangential force in this simplified model. Accelerating an 85 g cube at 1 m/s^2 in zero gravity still requires 0.085 N. This estimate neglects torque balance, slip and changes in contact geometry. The finger drive limit alone cannot tell you $N$.

The collision setup in [geometry.py](../geometry.py) uses a 1 mm contact offset and zero rest offset per collider. Keep these distances in mind when comparing visible gaps with solver contacts. The lab sets equal static and dynamic friction coefficients for each configured material. The finger proxies use friction 1.0 and restitution 0.0. The cabin boundaries use 0.55 and 0.45. Effective response depends on both contacting surfaces, geometry and solver settings.

### How much impulse does a contact transmit?

For a frictionless central collision, an impulse of magnitude $j$ changes the separation speed by $j(1/m_A+1/m_B)$. Combining this with restitution gives

$$
m_{\rm eff}=\left(\frac{1}{m_A}+\frac{1}{m_B}\right)^{-1},\qquad
j=(1+e)m_{\rm eff}(u_A-u_B).
$$

With the [two spheres](results.md#two-spheres-in-collision), the effective mass is 0.25455 kg. For $e=0.9$ and approach speed 0.60 m/s, the predicted impulse is 0.29018 N s. Sphere A's measured velocity change gives $0.4(0.300000+0.424896)=0.28996$ N s.

A finger usually contacts an object away from its center. An impulse $\mathbf j$ at offset $\mathbf r$ from the object's COM also changes its spin angular momentum by $\mathbf r\times\mathbf j$. Opposing fingers can give a small net linear impulse while still producing a large rotational effect.

For an articulated system with a single frictionless point contact, let $M$ be the joint-space mass matrix of both systems in independent velocity coordinates, including free base motion where applicable. Let $J_n$ map those velocities to normal separation speed. The inverse effective mass is $J_n M^{-1}J_n^T$. It changes with posture, contact location and direction. An extended wrist and a folded elbow can therefore produce different responses to the same approach speed. Several simultaneous contacts require a coupled solve. See [MIT's multibody dynamics notes](https://underactuated.mit.edu/multibody.html) for impact and contact models.

## How interception works

[intercept.py](../intercept.py) uses simulated body poses and velocities. The nominal pinch point is (-0.023, 0, 0) m in the `gripper_end` frame. At 120 Hz the controller expresses the target offset $\mathbf d$ from that point and the target world velocity $\mathbf v$ in hand axes.

For an incoming body with $v_z<-0.001$ m/s, the controller estimates time to the jaw plane and the projected offset as

$$
\tau=\frac{d_z}{-v_z},\qquad \mathbf b=\mathbf d+\tau\mathbf v.
$$

This short prediction treats the hand as momentarily stationary. It omits hand translation, hand rotation and future acceleration. A free arm can therefore require repeated steering corrections. The controller uses the following gates.

1. Consider nominal widths up to 64 mm within 235 mm of the pinch point. Width is `0.82 * size` for a cuboid and `size` otherwise. An object already within 12 mm can qualify even without an incoming Z velocity.
2. Reject targets more than 9 mm behind the jaw plane or predicted to miss by more than 20 mm along X or 62 mm along Y. Choose the earliest eligible crossing in the time window from -0.04 to 3.8 s. Correct lateral error with joint 1 on fixed and carrier mounts or joint 5 on the bare floating arm.
3. Begin closing when the predicted time is at most 0.222 s, range is at most 60 mm, and projected X and Y errors are within 12 and 5 mm respectively. Ramp the finger targets over 0.265 s. A closing command can precede contact.
4. From 0.48 s until just before 1.95 s after triggering, a distance above 29 mm causes an early miss and reopening. If transport continues, the lab checks for a distance below 30 mm just after 2.3 s and stops updating the controller. The demo starts opening at 2.12 s and withdraws the arm.

The controller commands joint drives. There is no weld, suction constraint or scripted target trajectory after launch. The `Holding` and `Released` indicators describe controller decisions. They do not continuously verify contact.

## Measuring slip in a moving hand

![Two views of an ideal carry. The sphere moves in the cabin while its center stays fixed in the hand.](../media/hand-frame.svg)

**Which motion matters?** Imagine a sphere held between the fingers as the arm turns. In the left view the sphere travels with the gripper. In the right view we align both snapshots with the gripper, so the two centers coincide. This illustration shows an ideal carry. A sphere can still spin about its center.

A target moving rapidly through the cabin can be nearly stationary between the fingers. Let $Q$ rotate from hand axes to world axes, $\mathbf p$ be the world position of the pinch point and $\mathbf x$ the target center. Write $\boldsymbol\omega_h$ in hand axes. The exact rotating-frame position and velocity are

$$
\mathbf d=Q^T(\mathbf x-\mathbf p),\qquad
\dot{\mathbf d}=Q^T(\dot{\mathbf x}-\dot{\mathbf p})-\boldsymbol\omega_h\times\mathbf d.
$$

The last term matters even when the hand origin is stationary. A point 0.10 m perpendicular to a rotation axis moving at 1 rad/s has 0.10 m/s of tangential speed. That is as fast as the default lab approach. If the target moves with the hand, the translation and rotation terms cancel its apparent motion.

For offline analysis, transform the target position into hand coordinates at each sample. Measure the largest change from the first position within a specified carry window. This avoids differentiating noisy pose samples. A constant hand-local offset cancels in this difference, so the analysis can use the `gripper_end` origin directly. For non-spherical targets also track relative orientation $Q^T Q_{\rm target}$. Even a sphere can spin in place with no center displacement.

## Why the released object can speed up

An isolated arm and sphere exchange equal and opposite impulses. The joint motors supply or absorb energy. For the sphere, the net linear impulse and the change in translational kinetic energy over a zero-gravity trial are

$$
\mathbf J=m(\mathbf v_f-\mathbf v_i),\qquad
\Delta K=\frac{m}{2}\left(\lVert\mathbf v_f\rVert^2-\lVert\mathbf v_i\rVert^2\right).
$$

Always subtract the velocity **vectors** before taking the impulse magnitude. A sphere reversing direction at the same speed has zero change in translational energy and nonzero impulse. In the fixed demo the 75 g sphere accelerates from an incoming speed of 93.3 mm/s to an outgoing speed of 152.8 mm/s. Its translational energy increases by about 0.55 mJ. This is only the sphere's energy change. Motor work would also need to account for motion of the links, rotation and losses.

To test free flight, predict the final center from an earlier sample using $\mathbf x(t_1)=\mathbf x(t_0)+(t_1-t_0)\mathbf v(t_0)$. Compare with the recorded endpoint and inspect the intervening velocities. A wall collision, a second touch or residual acceleration can invalidate this prediction. The [six-second comparison](results.md#following-the-momentum) uses the last two seconds of each run.

## What counts as a grasp

For a new object, test three questions separately.

1. **Where is the contact?** Compare collision shapes with the visible finger pads. A single convex hull can bridge a recess and create support across a visible gap. The B601-RS model uses two boxes per finger to represent the pad and carriage separately. Check both sides before attributing support to the pads.
2. **Does the object follow a change in motion?** Compare [Auto and Manual](results.md#a-moving-target-and-an-open-hand) from the same initial state. Track the object in hand coordinates during the sweep. Constant distance at constant velocity is weak evidence. A stronger test varies acceleration and direction while measuring slip and rotation.
3. **Did the transfer finish?** Measure the outgoing velocity and clearance from both fingers after opening. For a delivery task, also measure position and orientation error at the destination. Early separation, a late collision and a missed destination are different failures.

The public recorder contains kinematics. A claim about contact force or retention under a specified load needs additional contact instrumentation and a defined perturbation test. Keep these labels separate when preparing training data.

## Numerical limits

[lab.py](../lab.py) runs CPU PhysX with the TGS solver at 240 Hz. Rigid bodies use zero linear and angular damping and a zero sleep threshold. Joint drives still have damping. Feedback runs every two steps and CSV sampling every four. Over one physics step a body traveling at 3 m/s moves 12.5 mm. Over one CSV interval it moves 50 mm. Short impacts can fall between samples.

Use simulation timestamps to compare runs. Start with the [drop test](results.md#drop-test) to estimate discretization error. The release has no timestep flag. A convergence study requires a code change and control of the feedback and sampling rates as well. Track the largest deviation over time separately from the endpoint error, and never difference samples across a round reset.
