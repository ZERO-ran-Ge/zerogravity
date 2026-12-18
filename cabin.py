"""ZG-Lab-01. A procedural cabin without robot or experiment dependencies."""

from collections import defaultdict
from math import cos, pi, sin

from pxr import Gf, UsdLux, Vt
from pxr import UsdGeom as G
from pxr import UsdPhysics as P

from geometry import PAINT, I, V, X, Y, Z, box, camera, color, group, rot

# Bitmap lettering is geometry, so the exported USD has no font or texture dependencies.
FONT = dict(
    zip(
        "ZEROGAVITYLB0123456789-",
        (
            "1f0204081f",
            "1f101e101f",
            "1e111e1412",
            "0e1111110e",
            "0f1013110f",
            "0e111f1111",
            "1111110a04",
            "1f0404041f",
            "1f04040404",
            "110a040404",
            "101010101f",
            "1e111e111e",
            "0e1111110e",
            "040c04040e",
            "1e010e101f",
            "1e010e011e",
            "12121f0202",
            "1f101e011e",
            "0f101e110e",
            "1f01020408",
            "0e110e110e",
            "0e110f011e",
            "00001f0000",
        ),
    )
)


class Batch:
    """Batch clipped-corner plates, bars and tubes into one mesh per finish."""

    def __init__(self):
        self.parts = defaultdict(lambda: ([], [], []))

    def prism(self, c, u, v, w, outline, paint):
        points, counts, indices = self.parts[paint]
        start = len(points)
        n = len(outline)
        for sign in [-0.5, 0.5]:
            for x, y in outline:
                points.append(c + u * x + v * y + w * sign)
        counts.extend([n, n] + [4] * n)
        indices.extend(range(start + n - 1, start - 1, -1))
        indices.extend(range(start + n, start + n * 2))
        for i in range(n):
            a, b = start + i, start + (i + 1) % n
            indices.extend([a, b, b + n, a + n])

    def panel(self, c, d, paint, q=I, r=0):
        a, b, h = d
        outline = [(-a / 2, -b / 2), (a / 2, -b / 2), (a / 2, b / 2), (-a / 2, b / 2)]
        if r:
            outline = [
                (-a / 2 + r, -b / 2),
                (a / 2 - r, -b / 2),
                (a / 2, -b / 2 + r),
                (a / 2, b / 2 - r),
                (a / 2 - r, b / 2),
                (-a / 2 + r, b / 2),
                (-a / 2, b / 2 - r),
                (-a / 2, -b / 2 + r),
            ]
        self.prism(V(*c), q.Transform(X), q.Transform(Y), q.Transform(Z) * h, outline, paint)

    def tube(self, a, b, r, paint, n=10):
        a, b = V(*a), V(*b)
        w = b - a
        u = Gf.Cross(w, X if abs(w.GetNormalized()[0]) < 0.9 else Y).GetNormalized()
        v = Gf.Cross(w, u).GetNormalized()
        self.prism(
            (a + b) * 0.5,
            u,
            v,
            w,
            [(r * cos(i * 2 * pi / n), r * sin(i * 2 * pi / n)) for i in range(n)],
            paint,
        )

    def text(self, s, pos, unit, q, paint):
        for i, ch in enumerate(s):
            for j, bits in enumerate(bytes.fromhex(FONT.get(ch, "0000000000"))):
                for k in range(5):
                    if bits & (16 >> k):
                        ctr = V(*pos) + q.Transform(
                            V((i * 6 + k - len(s) * 3 + 1) * unit, (2 - j) * unit, 0)
                        )
                        self.panel(ctr, (unit, unit, 0.002), paint, q)

    def flush(self, stage, path):
        for paint, (vs, cs, idx) in self.parts.items():
            m = G.Mesh.Define(stage, path + "/" + paint)
            m.CreateSubdivisionSchemeAttr("none")
            m.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(v) for v in vs]))
            m.CreateFaceVertexCountsAttr(cs)
            m.CreateFaceVertexIndicesAttr(idx)
            color(stage, m.GetPrim(), paint, *PAINT[paint])


def create(stage):
    G.SetStageUpAxis(stage, "Z")
    G.SetStageMetersPerUnit(stage, 1.0)
    P.SetStageKilogramsPerUnit(stage, 1.0)
    stage.SetDefaultPrim(group(stage, "/World"))
    root = "/World/Cabin"
    group(stage, root)
    walls = root + "/Boundaries"
    group(stage, walls)

    def shell(name, center, d, q=I):
        p = box(stage, walls + "/" + name, center, d, None, q, True)
        G.Imageable(p).MakeInvisible()

    # Clear volume 4 x 6 x 3 m with 45-degree chamfers.
    for side in (-1, 1):
        suffix = "A" if side == 1 else "B"
        shell("Side" + suffix, (side * 2.04, 0, 0), (0.08, 6, 3))
        shell("Deck" + suffix, (0, 0, side * 1.54), (4, 6, 0.08))
        shell("End" + suffix, (0, side * 3.04, 0), (4, 0.08, 3))
        shell("Hatch" + suffix, (0, side * 2.945, 0), (1.39, 0.11, 1.39))
        shell("Hub" + suffix, (0, side * 2.85, 0.035), (0.39, 0.08, 0.39))
        wall = Batch()
        b = wall.panel
        q = rot(Z, -side * 90) * rot(X, 90)

        def pl(y, z, w, h, x, paint, r=0.01, depth=0.014, *, b=b, side=side, q=q):
            b((side * x, y, z), (w, h, depth), paint, q, min(r, w / 4, h / 4))

        pl(0, 0, 6, 2.18, 2.125, "grey", 0, 0.06)
        for i in range(6):
            yy = i - 2.5
            pl(yy, 0, 0.974, 2.045, 2.085, "pearl", 0.045, 0.04)
            pl(yy, 0, 0.925, 1.984, 2.056, "rubber", 0.034)
            for j, (zz, h) in enumerate(
                [(-0.72, 0.486), (-0.15, 0.624), (0.51, 0.65), (0.91, 0.11)]
            ):
                pl(yy, zz, 0.902, h, 2.041, "ice" if j % 2 else "white", 0.024, 0.016)
                for k in [-1, 1]:
                    pl(yy + k * 0.414, zz, 0.017, min(0.087, h * 0.4), 2.025, "steel")
                if j == 3:
                    pl(yy, 0.91, 0.52, 0.045, 2.026, "grey")
                    for k in range(14):
                        pl(yy - 0.23 + k * 0.035, 0.91, 0.012, 0.033, 2.018, "black", 0.001)
            wall.text("L" + str(i + 1), (side * 2.015, yy + 0.347, 0.91), 0.011, q, "navy")
            for z in (-0.53, 0.096, 0.78):
                pl(yy + 0.21, z, 0.18, 0.032, 2.025, "steel")
                pl(yy + 0.21, z, 0.12, 0.015, 2.014, "black")
                pl(yy - 0.27, z, 0.14, 0.036, 2.025, "blue" if i % 2 else "grey")
            if i in (0, 2, 5) or (i == 3 and side == 1):
                pl(yy, 0.475, 0.62, 0.415, 2.022, "steel", 0.025)
                pl(yy, 0.475, 0.565, 0.366, 2.009, "navy", 0.019)
                for k in range(4):
                    pl(yy - 0.18 + k * 0.116, 0.41, 0.071, 0.052, 1.999, "grey")
                    pl(
                        yy - 0.18 + k * 0.116,
                        0.539,
                        0.04,
                        0.014,
                        1.997,
                        "aqua" if k != 3 else "amber",
                    )
                for k in range(5):
                    pl(yy - 0.175 + k * 0.08, 0.596, 0.054, 0.005, 1.997, "pearl")
            else:
                pl(yy, 0.46, 0.5, 0.34, 2.02, "pearl", 0.033)
                pl(yy, 0.46, 0.47, 0.31, 2.011, "white", 0.025)
            for z in (-0.665, 0.274):
                a = V(side * 2.012, yy - 0.22, z)
                d = V(-side * 0.051, 0, 0)
                wall.tube(a, a + d, 0.015, "steel")
                wall.tube(a + d, a + d + 0.44 * Y, 0.014, "blue")
                wall.tube(a + 0.44 * Y, a + d + 0.44 * Y, 0.015, "steel")
            if i in (1, 4):
                for k in range(3):
                    a = V(side * 1.991, yy - 0.32, -0.09 + k * 0.04)
                    last = a
                    for j in range(1, 15):
                        f = j / 14
                        end = a + V(-side * 0.043 * sin(pi * f), 0.59 * f, -0.182 * sin(pi * f))
                        wall.tube(last, end, 0.008, ["rubber", "steel", "blue"][k], 7)
                        last = end
        wall.flush(stage, root + "/Wall" + suffix)
        deck = Batch()
        b = deck.panel
        b((0, 0, 1.562 * side), (3.22, 6, 0.06), "grey")
        for j in range(8):
            y = -2.625 + j * 0.75
            for k in [-1, 0, 1]:
                x = k * 0.993
                b(
                    (x, y, side * 1.521),
                    (0.983, 0.739, 0.04),
                    "white" if k == 0 else "pearl",
                    r=0.023,
                )
                for h in [-1, 1]:
                    b(
                        (x + h * 0.39, y + 0.287, side * 1.499),
                        (0.084, 0.024, 0.005),
                        "grey",
                        r=0.004,
                    )
            for h in [-1, 1]:
                b((h * 0.532, y, side * 1.498), (0.014, 0.71, 0.003), "blue")
                b((h * 1.378, y, side * 1.489), (0.115, 0.59, 0.022), "steel", r=0.018)
                for k in range(12):
                    b(
                        (h * 1.378, y - 0.25 + k * 0.044, side * 1.476),
                        (0.082, 0.014, 0.006),
                        "navy",
                    )
            if side == 1:
                b((0, y, 1.486), (0.68, 0.47, 0.021), "ice", r=0.038)
                b((0, y, 1.47), (0.46, 0.018, 0.012), "blue")
        for h in [-1, 1]:
            q = rot(Y, 45 * h * side)
            shell("Slope" + suffix + str(h + 1), (1.75 * h, 0, 1.25 * side), (0.86, 6, 0.08), q)
            center = V(1.783 * h, 0, 1.283 * side)
            b(center, (0.812, 6, 0.08), "white", q)
            for i in range(6):
                a = center + Y * (i - 2.5)

                def strip(off, width, drop, paint, length=0.94, *, b=b, a=a, q=q, side=side):
                    b(
                        a + q.Transform(V(off, 0, -side * drop)),
                        (width, length, 0.024),
                        paint,
                        q,
                        0.008,
                    )

                strip(0, 0.68, 0.044, "pearl")
                strip(-h * 0.166, 0.232, 0.066, "steel")
                strip(-h * 0.166, 0.176, 0.081, "lamp" if side > 0 else "ice", 0.85)
                strip(h * 0.12, 0.02, 0.067, "blue")
                p = a + q.Transform(V(h * 0.262, -0.35, -side * 0.117))
                deck.tube(p, p + Y * 0.7, 0.016, "blue")
                for y in [0, 0.7]:
                    deck.tube(p + Y * y, p + Y * y + q.Transform(Z * side * 0.07), 0.019, "steel")
        deck.flush(stage, root + "/Deck" + suffix)

        end = Batch()
        q = rot(Z, 0 if side == 1 else 180) * rot(X, 90)

        def door(x, z, w, h, y, paint, r=0.015, *, end=end, side=side, q=q):
            end.panel((side * x, side * y, z), (w, h, 0.028), paint, q, r)

        door(0, 0, 4, 3, 3.08, "pearl", 0.47)
        for a in [-1, 1]:
            door(a * 1.43, 0, 0.924, 2.15, 3.05, "white", 0.08)
            for z in [-0.81, -0.26, 0.29, 0.84]:
                door(a * 1.427, z, 0.77, 0.478, 3.025, "ice", 0.024)
                door(a * 1.427, z, 0.28, 0.039, 3.008, "steel")
        for size, y, paint, r in [
            (1.94, 3.04, "white", 0.24),
            (1.72, 3.012, "steel", 0.224),
            (1.62, 2.984, "navy", 0.215),
            (1.52, 2.957, "grey", 0.205),
            (1.44, 2.932, "pearl", 0.192),
            (1.36, 2.904, "white", 0.182),
        ]:
            door(0, -0.022, size, size, y, paint, r)
        for r, y, paint in [
            (0.238, 2.88, "steel"),
            (0.206, 2.85, "black"),
            (0.182, 2.83, "navy"),
            (0.14, 2.81, "grey"),
        ]:
            end.tube((0, side * y, 0.035), (0, side * (y + 0.036), 0.035), r, paint, 48)
        for a in [-1, 1]:
            door(a * 0.523, 0, 0.038, 0.47, 2.871, "blue")
            for z in [-0.42, 0.42]:
                door(a * 0.56, z, 0.064, 0.14, 2.87, "steel")
                door(a * 0.56, z, 0.034, 0.084, 2.842, "amber")
        door(0, 1.105, 1.456, 0.243, 3.012, "navy", 0.032)
        end.text("ZEROGRAVITY", (0, side * 2.994, 1.11), 0.019, q, "ice")
        end.text("LAB-01", (0, side * 2.883, -0.456), 0.014, q, "blue")
        end.flush(stage, root + "/End" + suffix)

    for i, y in enumerate([-2.0, 0.0, 2.0]):
        light = UsdLux.RectLight.Define(stage, root + f"/Light{i}")
        light.CreateWidthAttr(2.45)
        light.CreateHeightAttr(1.26)
        light.CreateIntensityAttr(970.0)
        light.CreateColorAttr(Gf.Vec3f(0.965, 0.985, 1.0))
        light.AddTranslateOp().Set(V(0, y, 1.431))
    for i, x in enumerate([-1, 1]):
        light = UsdLux.RectLight.Define(stage, root + f"/Fill{i}")
        light.CreateWidthAttr(1.65)
        light.CreateHeightAttr(4.7)
        light.CreateIntensityAttr(520.0)
        light.AddTranslateOp().Set(V(x * 1.892, 0, 0.12))
        light.AddRotateYOp().Set(90.0 * x)
    for k, side in enumerate([-1, 1]):
        light = UsdLux.RectLight.Define(stage, root + f"/EndFill{k}")
        light.CreateWidthAttr(2.8)
        light.CreateHeightAttr(1.6)
        light.CreateIntensityAttr(450.0)
        light.AddTranslateOp().Set(V(0, side * 2.81, 0.18))
        light.AddRotateXOp().Set(-90.0 * side)
    camera(stage, "/World/Overview", (0.15, -2.69, 0.295), (0, 0.23, 0.01), 17)
    camera(stage, "/World/Bench", (0.94, -1.59, 0.55), (0.08, 0, -0.055), 26)
    camera(stage, "/World/Grip", (0.89, -0.31, 0.49), (0.16, -0.177, 0.231), 29)
    camera(stage, "/World/Top", (0, 0, 1.395), (0, 0, -0.3), 16, Y)
    camera(stage, "/World/Side", (1.79, -1.9, 0.88), (0, 0.1, -0.07), 18)
    return stage
