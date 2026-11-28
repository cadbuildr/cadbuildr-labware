"""Small geometry layer for labware: revolve (r, z) profiles, extrude closed
outlines (straight edges and 3-point arcs) on any plane, grid patterns of a
seed operation, anchors, and the closed-form areas / volumes the BOM, the
checks and the tests use.

Parts keep a running ``solid_volume`` from the same numbers (additions
disjoint, cuts inside material), so ``volume_mm3()`` is exact without a
kernel. Builders return the operation they added."""

from __future__ import annotations

import math
from typing import List, Optional, Sequence, Tuple, Union

from cadbuildr.foundation import (
    Arc,
    Axis,
    Circle,
    CustomClosedShape,
    Extrusion,
    Lathe,
    LinearPattern,
    Line,
    Point,
    Point3D,
    Sketch,
    make_anchor,
)
from cadbuildr.foundation.helpers import plane_from_normal

Vec = Tuple[float, float, float]
# A loop vertex: (u, v) or ("arc", (u_mid, v_mid), (u_end, v_end)).
Vertex = Union[
    Tuple[float, float], Tuple[str, Tuple[float, float], Tuple[float, float]]
]


# --------------------------------------------------------------------------- #
# vectors
# --------------------------------------------------------------------------- #


def sub(a: Sequence[float], b: Sequence[float]) -> Vec:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def scale(a: Sequence[float], k: float) -> Vec:
    return (a[0] * k, a[1] * k, a[2] * k)


def dot(a: Sequence[float], b: Sequence[float]) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a: Sequence[float], b: Sequence[float]) -> Vec:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def unit(a: Sequence[float]) -> Vec:
    n = math.sqrt(dot(a, a))
    if n < 1e-12:
        raise ValueError("zero-length direction")
    return scale(a, 1.0 / n)


def any_perpendicular(a: Sequence[float]) -> Vec:
    a = unit(a)
    ref = (1.0, 0.0, 0.0) if abs(a[0]) < 0.9 else (0.0, 1.0, 0.0)
    return unit(cross(cross(a, ref), a))


# --------------------------------------------------------------------------- #
# sketches and operations
# --------------------------------------------------------------------------- #


def plane(
    part, origin: Sequence[float], x_dir: Sequence[float], y_dir: Sequence[float]
):
    """Sketch plane through ``origin``: sketch u along ``x_dir``, v along
    ``y_dir`` (part coordinates), normal ``x_dir x y_dir``."""
    normal = unit(cross(x_dir, y_dir))
    return plane_from_normal(
        part, tuple(float(v) for v in origin), normal, tuple(unit(x_dir))
    )


def closed_shape(sketch: Sketch, loop: Sequence[Vertex]) -> CustomClosedShape:
    """Closed sketch shape from straight vertices and 3-point arcs."""
    first = loop[0]
    start = Point(sketch, float(first[0]), float(first[1]))
    f0 = (float(first[0]), float(first[1]))
    current = start
    prims: List = []

    def point(uv):
        if abs(uv[0] - f0[0]) < 1e-9 and abs(uv[1] - f0[1]) < 1e-9:
            return start
        return Point(sketch, float(uv[0]), float(uv[1]))

    for vertex in list(loop[1:]):
        if isinstance(vertex[0], str):
            _, mid, end = vertex
            m = Point(sketch, float(mid[0]), float(mid[1]))
            e = point(end)
            prims.append(Arc(current, m, e))
        else:
            e = point(vertex)
            prims.append(Line(current, e))
        current = e
    if current is not start:
        prims.append(Line(current, start))
    return CustomClosedShape(prims)


def revolve(
    part,
    profile_rz: Sequence[Vertex],
    *,
    base: Sequence[float] = (0.0, 0.0, 0.0),
    axis: Sequence[float] = (0.0, 0.0, 1.0),
    radial: Optional[Sequence[float]] = None,
    cut: bool = False,
    add: bool = True,
) -> Lathe:
    """Revolve a closed (r, z) profile 360 deg about ``base + t * axis``.
    ``add=False`` builds the operation without adding it (a pattern seed)."""
    a = unit(axis)
    radial = radial if radial is not None else any_perpendicular(a)
    r = unit(sub(radial, scale(a, dot(radial, a))))
    sk = Sketch(plane(part, base, r, a))
    shape = closed_shape(sk, profile_rz)
    ax = Axis(Line(Point(sk, 0.0, 0.0), Point(sk, 0.0, 1.0)))
    op = Lathe(shape, ax, cut=cut)
    if add:
        part.add_operation(op)
    return op


def extrude(
    part,
    loop: Sequence[Vertex],
    z0: float,
    z1: float,
    *,
    origin: Sequence[float] = (0.0, 0.0, 0.0),
    u: Sequence[float] = (1.0, 0.0, 0.0),
    v: Sequence[float] = (0.0, 1.0, 0.0),
    cut: bool = False,
    add: bool = True,
) -> Extrusion:
    """Extrude a closed (u, v) outline from ``z0`` to ``z1`` along ``u x v``
    on the plane through ``origin``."""
    sk = Sketch(plane(part, origin, u, v))
    op = Extrusion(closed_shape(sk, loop), float(z1), float(z0), cut=cut)
    if add:
        part.add_operation(op)
    return op


def ring(
    part, outer: Sequence[Vertex], inner: Sequence[Vertex], z0: float, z1: float, **kw
) -> Extrusion:
    """A hollow wall: ``outer`` extruded, ``inner`` cut over the same span."""
    extrude(part, outer, z0, z1, **kw)
    return extrude(part, inner, z0 - 0.01, z1 + 0.01, cut=True, **kw)


def circles(
    part,
    centers: Sequence[Tuple[float, float]],
    radius: float,
    z0: float,
    z1: float,
    *,
    origin: Sequence[float] = (0.0, 0.0, 0.0),
    cut: bool = False,
) -> Extrusion:
    """Extrude many equal circles (XY plane) in one operation."""
    sk = Sketch(plane(part, origin, (1, 0, 0), (0, 1, 0)))
    shapes = [Circle(Point(sk, float(x), float(y)), float(radius)) for x, y in centers]
    op = Extrusion(
        shapes if len(shapes) > 1 else shapes[0], float(z1), float(z0), cut=cut
    )
    part.add_operation(op)
    return op


def grid(part, seed, nx: int, ny: int, px: float, py: float):
    """Pattern ``seed`` (a solid or cut operation placed at the first grid
    position) ``nx`` times along +X at ``px`` and ``ny`` times along -Y at
    ``py`` (rows run from A at +Y downwards), as one ``LinearPattern``."""
    nx, ny = int(nx), int(ny)
    if nx <= 1 and ny <= 1:
        part.add_operation(seed)
        return seed
    dirs = [
        d for d in (((1.0, 0.0, 0.0), nx, px), ((0.0, -1.0, 0.0), ny, py)) if d[1] > 1
    ]
    kwargs = {}
    if len(dirs) == 2:
        kwargs = {
            "direction2": Point3D(*dirs[1][0]),
            "count2": dirs[1][1],
            "spacing2": float(dirs[1][2]),
        }
    direction, count, spacing = dirs[0]
    op = LinearPattern(seed, Point3D(*direction), count, float(spacing), **kwargs)
    part.add_operation(op)
    return op


# --------------------------------------------------------------------------- #
# outlines
# --------------------------------------------------------------------------- #


def rect(
    w: float, h: float, cx: float = 0.0, cy: float = 0.0
) -> List[Tuple[float, float]]:
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def rounded_rect(
    w: float, h: float, r: float, cx: float = 0.0, cy: float = 0.0
) -> List[Vertex]:
    """Rectangle ``w`` x ``h`` with corner radius ``r`` (exact arcs)."""
    r = min(float(r), w / 2.0 - 1e-6, h / 2.0 - 1e-6)
    if r <= 1e-6:
        return rect(w, h, cx, cy)
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2
    k = r * (1 - math.sqrt(0.5))
    return [
        (x0 + r, y0),
        (x1 - r, y0),
        ("arc", (x1 - k, y0 + k), (x1, y0 + r)),
        (x1, y1 - r),
        ("arc", (x1 - k, y1 - k), (x1 - r, y1)),
        (x0 + r, y1),
        ("arc", (x0 + k, y1 - k), (x0, y1 - r)),
        (x0, y0 + r),
        ("arc", (x0 + k, y0 + k), (x0 + r, y0)),
    ]


def rounded_rect_area(w: float, h: float, r: float) -> float:
    r = min(float(r), w / 2.0, h / 2.0)
    return w * h - (4.0 - math.pi) * r * r


def disk(cx: float, cy: float, r: float) -> List[Vertex]:
    """A full circle as a closed loop of two 3-point arcs."""
    return [
        (cx + r, cy),
        ("arc", (cx, cy + r), (cx - r, cy)),
        ("arc", (cx, cy - r), (cx + r, cy)),
    ]


def anchor(
    part,
    name: str,
    at: Sequence[float],
    z_axis: Sequence[float] = (0, 0, 1),
    x_axis=None,
):
    """Add anchor ``name`` at ``at`` with +Z along ``z_axis``; returns it."""
    z = unit(z_axis)
    x = unit(x_axis) if x_axis is not None else any_perpendicular(z)
    part.add_anchor(make_anchor(name, tuple(float(v) for v in at), z_axis=z, x_axis=x))
    return part.anchor(name)


# --------------------------------------------------------------------------- #
# closed-form areas and volumes
# --------------------------------------------------------------------------- #


def polygon_area(points: Sequence[Tuple[float, float]]) -> float:
    pts = list(points)
    s = 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        s += x0 * y1 - x1 * y0
    return abs(s) / 2.0


def revolved_polygon_volume(points: Sequence[Tuple[float, float]]) -> float:
    """Volume of a closed (r, z) polygon revolved about z (Pappus)."""
    pts = list(points)
    area2 = cr = 0.0
    for (r0, z0), (r1, z1) in zip(pts, pts[1:] + pts[:1]):
        c = r0 * z1 - r1 * z0
        area2 += c
        cr += (r0 + r1) * c
    if abs(area2) < 1e-12:
        return 0.0
    return abs(2 * math.pi * (cr / (3.0 * area2)) * area2 / 2.0)


def _circle_through(p1, p2, p3):
    (x1, y1), (x2, y2), (x3, y3) = p1, p2, p3
    d = 2 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    ux = (
        (x1 * x1 + y1 * y1) * (y2 - y3)
        + (x2 * x2 + y2 * y2) * (y3 - y1)
        + (x3 * x3 + y3 * y3) * (y1 - y2)
    ) / d
    uy = (
        (x1 * x1 + y1 * y1) * (x3 - x2)
        + (x2 * x2 + y2 * y2) * (x1 - x3)
        + (x3 * x3 + y3 * y3) * (x2 - x1)
    ) / d
    return ux, uy


def densify(loop: Sequence[Vertex], n: int = 256) -> List[Tuple[float, float]]:
    """Straight-segment version of a loop with 3-point arcs."""
    pts: List[Tuple[float, float]] = [(float(loop[0][0]), float(loop[0][1]))]
    for v in loop[1:]:
        if isinstance(v[0], str):
            _, mid, end = v
            start = pts[-1]
            cx, cy = _circle_through(start, mid, end)
            r = math.hypot(start[0] - cx, start[1] - cy)
            a0 = math.atan2(start[1] - cy, start[0] - cx)
            am = math.atan2(mid[1] - cy, mid[0] - cx)
            a1 = math.atan2(end[1] - cy, end[0] - cx)
            sweep = (a1 - a0) % (2 * math.pi)
            if (am - a0) % (2 * math.pi) > sweep:
                sweep -= 2 * math.pi
            for i in range(1, n + 1):
                a = a0 + sweep * i / n
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        else:
            pts.append((float(v[0]), float(v[1])))
    if abs(pts[-1][0] - pts[0][0]) < 1e-9 and abs(pts[-1][1] - pts[0][1]) < 1e-9:
        pts.pop()
    return pts


def loop_area(loop: Sequence[Vertex]) -> float:
    return polygon_area(densify(loop))


def profile_volume(loop: Sequence[Vertex]) -> float:
    """Revolved volume of an (r, z) profile with arcs."""
    return revolved_polygon_volume(densify(loop))


def cyl(r: float, h: float) -> float:
    return math.pi * r * r * h


def frustum(r0: float, r1: float, h: float) -> float:
    return math.pi * h / 3.0 * (r0 * r0 + r0 * r1 + r1 * r1)


def arc_point(c: Tuple[float, float], r: float, deg: float) -> Tuple[float, float]:
    a = math.radians(deg)
    return (c[0] + r * math.cos(a), c[1] + r * math.sin(a))


def fillet_corner(
    prev: Sequence[float], corner: Sequence[float], nxt: Sequence[float], radius: float
):
    """Round the corner ``prev -> corner -> nxt`` with an arc of ``radius``
    tangent to both edges: returns ``[t1, ("arc", mid, t2)]`` to splice into
    a loop in place of ``corner``."""
    ax, ay = prev[0] - corner[0], prev[1] - corner[1]
    bx, by = nxt[0] - corner[0], nxt[1] - corner[1]
    la, lb = math.hypot(ax, ay), math.hypot(bx, by)
    ax, ay, bx, by = ax / la, ay / la, bx / lb, by / lb
    cos_t = max(-1.0, min(1.0, ax * bx + ay * by))
    theta = math.acos(cos_t)
    d = radius / math.tan(theta / 2.0)
    if d > min(la, lb) - 1e-6:
        raise ValueError(
            f"fillet radius {radius:g} too large for the corner at {tuple(corner)}"
        )
    t1 = (corner[0] + ax * d, corner[1] + ay * d)
    t2 = (corner[0] + bx * d, corner[1] + by * d)
    bis = (ax + bx, ay + by)
    nb = math.hypot(*bis)
    h = radius / math.sin(theta / 2.0)
    cx, cy = corner[0] + bis[0] / nb * h, corner[1] + bis[1] / nb * h
    mid = (cx - bis[0] / nb * radius, cy - bis[1] / nb * radius)
    return [t1, ("arc", mid, t2)]


def clip_below(
    points: Sequence[Tuple[float, float]], z: float
) -> List[Tuple[float, float]]:
    """Sutherland-Hodgman clip of a closed (r, z) polygon to ``z' <= z``."""
    out: List[Tuple[float, float]] = []
    pts = list(points)
    for i, cur in enumerate(pts):
        prev = pts[i - 1]
        cin, pin = cur[1] <= z, prev[1] <= z
        if cin != pin:
            t = (z - prev[1]) / (cur[1] - prev[1])
            out.append((prev[0] + t * (cur[0] - prev[0]), z))
        if cin:
            out.append(cur)
    return out
