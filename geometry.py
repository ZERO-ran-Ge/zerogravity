"""Small OpenUSD building blocks. Units are meters, kilograms and seconds."""

import numpy as np
from pxr import Gf, Sdf
from pxr import UsdGeom as G
from pxr import UsdPhysics as P
from pxr import UsdShade as S

V = Gf.Vec3d
I = Gf.Quatd.GetIdentity()
X, Y, Z = V.XAxis(), V.YAxis(), V.ZAxis()


def rot(axis, degrees):
    return Gf.Rotation(axis, float(degrees)).GetQuat()


def pose(prim, xyz, q=I):
    t = G.Xformable(prim)
    t.AddTranslateOp().Set(V(*xyz))
    t.AddOrientOp(G.XformOp.PrecisionDouble).Set(q)
    return prim


def group(stage, path, xyz=(0, 0, 0), q=I):
    return pose(G.Xform.Define(stage, path).GetPrim(), xyz, q)


def color(stage, prim, name, rgb, metal=0.0, rough=0.45, glow=0.0):
    path = "/World/Looks/" + name
    mat = S.Material.Get(stage, path)
    if not mat:
        mat = S.Material.Define(stage, path)
        shader = S.Shader.Define(stage, path + "/Surface")
        shader.CreateIdAttr("UsdPreviewSurface")
        for key, val in (("metallic", metal), ("roughness", rough)):
            shader.CreateInput(key, Sdf.ValueTypeNames.Float).Set(val)
        for key, factor in (("diffuseColor", 1), ("emissiveColor", glow)):
            shader.CreateInput(key, Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*rgb) * factor)
        mat.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), "surface")
    S.MaterialBindingAPI.Apply(prim).Bind(mat)
    # Use the material as the single source of display color.


PAINT = {
    "white": ((0.76, 0.79, 0.8),),
    "pearl": ((0.57, 0.62, 0.65),),
    "ice": ((0.89, 0.9, 0.91),),
    "grey": ((0.29, 0.34, 0.4), 0.22),
    "steel": ((0.36, 0.43, 0.51), 0.68, 0.28),
    "navy": ((0.016, 0.046, 0.094), 0.26),
    "blue": ((0.019, 0.16, 0.55), 0.26, 0.29),
    "black": ((0.014, 0.021, 0.032),),
    "amber": ((1, 0.37, 0.035),),
    "aqua": ((0.05, 0.8, 0.84), 0, 0.3, 1.4),
    "lamp": ((1, 0.97, 0.92), 0, 0.4, 6.0),
    "rubber": ((0.048, 0.067, 0.083),),
}


def solid(prim):
    P.CollisionAPI.Apply(prim)
    for key, value in (("contactOffset", 0.001), ("restOffset", 0.0)):
        prim.CreateAttribute("physxCollision:" + key, Sdf.ValueTypeNames.Float).Set(value)
    prim.AddAppliedSchema("PhysxCollisionAPI")
    return prim


def dynamic(prim, mass, com=(0, 0, 0), tensor=None):
    rb = P.RigidBodyAPI.Apply(prim)
    for key in ("angularDamping", "linearDamping", "sleepThreshold"):
        prim.CreateAttribute("physxRigidBody:" + key, Sdf.ValueTypeNames.Float).Set(0.0)
    prim.AddAppliedSchema("PhysxRigidBodyAPI")
    m = P.MassAPI.Apply(prim)
    m.CreateMassAttr(float(mass))
    m.CreateCenterOfMassAttr(Gf.Vec3f(*com))
    if tensor is not None:
        vals, axes = np.linalg.eigh(tensor)
        if np.linalg.det(axes) < 0:
            axes[:, 0] *= -1
        m.CreateDiagonalInertiaAttr(Gf.Vec3f(*vals.tolist()))
        q = Gf.Matrix3d(*axes.T.flatten()).ExtractRotation().GetQuat()
        m.CreatePrincipalAxesAttr(Gf.Quatf(q))
    return rb


def shape(stage, path, typ, xyz, dims, paint=None, q=I, collide=False):
    geom = typ.Define(stage, path)
    if typ == G.Cube:
        geom.CreateSizeAttr(1.0)
    elif typ == G.Sphere:
        geom.CreateRadiusAttr(0.5)
    else:
        geom.CreateRadiusAttr(0.5)
        geom.CreateHeightAttr(1.0)
    p = pose(geom.GetPrim(), xyz, q)
    G.Xformable(p).AddScaleOp().Set(Gf.Vec3f(*dims))
    if paint:
        color(stage, p, paint, *PAINT[paint])
    if collide:
        solid(p)
    return p


def box(stage, path, xyz, dims, paint=None, q=I, collide=False):
    return shape(stage, path, G.Cube, xyz, dims, paint, q, collide)


def camera(stage, path, eye, look, focal=22, up=Z):
    cam = G.Camera.Define(stage, path)
    m = Gf.Matrix4d().SetLookAt(V(*eye), V(*look), up).GetInverse()
    G.Xformable(cam).AddTransformOp().Set(m)
    cam.CreateHorizontalApertureAttr(36)
    cam.CreateVerticalApertureAttr(20.25)
    cam.CreateFocalLengthAttr(focal)
    cam.CreateClippingRangeAttr(Gf.Vec2f(0.008, 80))
    return cam


def physical_material(stage, prim, path, friction, bounce):
    mat = S.Material.Define(stage, path)
    api = P.MaterialAPI.Apply(mat.GetPrim())
    api.CreateStaticFrictionAttr(friction)
    api.CreateDynamicFrictionAttr(friction)
    api.CreateRestitutionAttr(bounce)
    S.MaterialBindingAPI.Apply(prim).Bind(mat, S.Tokens.weakerThanDescendants, "physics")
