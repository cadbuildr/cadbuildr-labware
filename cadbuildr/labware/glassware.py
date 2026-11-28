"""Laboratory glassware: beakers (ISO 3819), conical / Erlenmeyer flasks
(ISO 1773), graduated measuring cylinders (ISO 4788) and 90 mm Petri dishes.

Frame: origin at the centre of the base on the bench, +Z up; spouts point
to +X. Every vessel is a real hollow glass solid revolved from its wall
section, with the base radius and the wall thickness the standard states.
"""

from __future__ import annotations

import math
from typing import List, Tuple

from cadbuildr.foundation import Assembly
from cadbuildr.foundation.library import OneOf, assembly, part

from . import _geom as g
from ._base import COLORS, LabPart
from .errors import lookup
from .interfaces import BenchFoot, PlateLidSkirt, PlateTop
from .tables import BEAKERS, CYLINDERS, FLASKS
from .tubes import block_cylinder_overlap

__all__ = [
    "Beaker",
    "ErlenmeyerFlask",
    "GraduatedCylinder",
    "PetriDish",
    "PetriDishBase",
    "PetriDishLid",
]

C45 = math.sqrt(0.5)


def _arc_quarter(center, radius, a0_deg, a1_deg):
    """A 3-point arc vertex from angle a0 to a1 (degrees) about ``center``."""
    mid = g.arc_point(center, radius, (a0_deg + a1_deg) / 2.0)
    return ("arc", mid, g.arc_point(center, radius, a1_deg))


def _cavity_volume(inner: List, z: float) -> float:
    """Volume (mm3) of the cavity under the inner surface up to height ``z``:
    ``inner`` runs from the axis on the floor up to the brim."""
    pts = g.densify(
        list(inner)
        + [
            (
                0.0,
                inner[-1][1] if not isinstance(inner[-1][0], str) else inner[-1][2][1],
            )
        ]
    )
    return g.revolved_polygon_volume(g.clip_below(pts, z))


class _Vessel(LabPart):
    def _spout(
        self,
        r_in: float,
        r_out: float,
        z_top: float,
        notch: float,
        width: float,
        reach: float,
        t: float,
        lip_r=None,
    ) -> float:
        """Pouring spout at +X: a notch through the brim (wall radii
        ``r_in`` / ``r_out`` at mid-notch) and a lip of thickness ``t`` under
        it reaching ``reach`` past ``r_out`` (``lip_r``: wall radii at the
        lip height, default the same). Returns the volume change."""
        w2 = width / 2.0
        li, lo = lip_r or (r_in, r_out)
        g.extrude(
            self,
            g.rect(
                r_out - r_in + 2.0 + reach,
                width,
                (r_in - 1.0 + r_out + 1.0 + reach) / 2.0,
                0.0,
            ),
            z_top - notch,
            z_top + 0.5,
            cut=True,
        )
        removed = (
            block_cylinder_overlap(r_out, r_in - 1.0, w2)
            - block_cylinder_overlap(r_in, r_in - 1.0, w2)
        ) * notch
        x0 = (li + lo) / 2.0
        tip = r_out + reach
        x1 = tip - min(w2, 0.6 * (tip - x0))
        lip = [(x0, -w2), (x1, -w2), ("arc", (tip, 0.0), (x1, w2)), (x0, w2)]
        # 0.1 mm under the notch floor: coplanar faces break the kernel's union
        g.extrude(self, lip, z_top - notch - t - 0.1, z_top - notch - 0.1)
        added = (g.loop_area(lip) - block_cylinder_overlap(lo, x0, w2)) * t
        return added - removed

    def _base(self, width: float) -> None:
        self._anchor("base", (0, 0, 0), (0, 0, -1), (1, 0, 0))
        self.add_interface(BenchFoot(width=width, depth=width), "base")

    def volume_to(self, z: float) -> float:
        """Liquid volume (mL) when filled to height ``z`` above the bench."""
        return _cavity_volume(self.inner_profile, z) / 1000.0


# --------------------------------------------------------------------------- #
# beakers
# --------------------------------------------------------------------------- #


@part(
    category="Labware/Glassware",
    name="Beaker (ISO 3819)",
    standard="ISO 3819:1985 Laboratory glassware -- Beakers",
    configurations={
        **{f"Low form {v} mL": {"form": "low", "capacity": v} for v in BEAKERS["low"]},
        **{
            f"Tall form {v} mL": {"form": "tall", "capacity": v}
            for v in BEAKERS["tall"]
        },
    },
)
class Beaker(_Vessel):
    """Griffin (low form) or Berzelius (tall form) beaker with spout, to the
    ISO 3819 basic dimensions: external diameter, overall height and
    minimum wall thickness by capacity (50 mL low form: Ø42 x 60, 0.8 mm);
    base radius 6 % of D under 250 mL and 17.5 % from 250 mL (8.3: >= 5 %,
    15-20 %); brim flared (conically) to 8 % over the body (7.2: 5-15 %); a pouring
    spout (7.3).

    Source: ISO 3819:1985 table "Basic dimensions for beakers".

    Estimated: base thickness (1.5 x wall), flare height (8 % of H), spout size.

    Args:
        form: ``low`` (Griffin) or ``tall`` (Berzelius).
        capacity: nominal capacity (mL).
    """

    def __init__(
        self,
        form: OneOf[["low", "tall"]] = "low",
        capacity: OneOf[sorted(set(BEAKERS["low"]) | set(BEAKERS["tall"]))] = 250,
    ):
        table = lookup(BEAKERS, form, "form", "Beaker")
        D, H, t = lookup(table, int(capacity), f"{form}-form capacity", "Beaker")
        self._setup(
            standard="ISO 3819:1985",
            material="borosilicate 3.3",
            estimated=["base thickness", "flare", "spout"],
        )
        R = D / 2.0
        rb = (0.06 if capacity < 250 else 0.175) * D
        tb = 1.5 * t
        f = 0.08 * H
        Rb = R + 0.04 * D
        # brim flare: a conical flare from the wall at H - f out to the brim
        # (a straight flare: the kernel unions the spout robustly with a cone,
        # not with a torus); inner surface offset to keep the normal wall t
        dR = Rb - R
        k = dR / f
        ti = t * math.sqrt(1.0 + k * k)  # horizontal offset for a normal wall t
        z_join = H - f + (ti - t) / k

        def r_out(z: float) -> float:
            return R + max(z - (H - f), 0.0) * k

        def r_in(z: float) -> float:
            return max(r_out(z) - ti, R - t)

        rbi = max(rb - t, 0.3)
        cb = (R - rb, rb)
        cbi = (R - t - rbi, tb + rbi)
        outer = [
            (0.0, 0.0),
            (R - rb, 0.0),
            _arc_quarter(cb, rb, -90.0, 0.0),
            (R, H - f),
            (Rb, H),
        ]
        inner = [
            (0.0, tb),
            (R - t - rbi, tb),
            _arc_quarter(cbi, rbi, -90.0, 0.0),
            (R - t, z_join),
            (Rb - ti, H),
        ]
        prof = outer + _reverse(inner)
        g.revolve(self, prof)
        vol = g.profile_volume(prof)
        n = 1.5 * t + 0.02 * D
        zm, zl = H - n / 2.0, H - n - 0.1 - t / 2.0
        vol += self._spout(
            r_in(zm),
            r_out(zm),
            H,
            n,
            0.2 * D,
            (Rb - r_out(zm)) + 0.05 * D,
            t,
            (r_in(zl), r_out(zl)),
        )
        self.solid_volume = vol
        self.form, self.capacity, self.diameter, self.height, self.wall = (
            form,
            int(capacity),
            D,
            H,
            t,
        )
        self.inner_profile = inner
        self.brim_diameter = 2 * Rb
        self._base(D)
        self._anchor("brim", (0, 0, H), (0, 0, 1), (1, 0, 0))
        self.paint(COLORS["glass"])

    def describe(self) -> str:
        return f"{self.capacity} mL {self.form}-form beaker, Ø{self.diameter:g} x {self.height:g} mm"


def _reverse(loop: List) -> List:
    """Reverse a vertex list with 3-point arcs (so an inner surface can be
    walked back down in a closed wall profile)."""
    seq = [(loop[0], None)]  # (point, arc mid leading to it)
    for v in loop[1:]:
        if isinstance(v[0], str):
            seq.append((v[2], v[1]))
        else:
            seq.append((v, None))
    out = [seq[-1][0]]
    for i in range(len(seq) - 1, 0, -1):
        p_prev, mid = seq[i - 1][0], seq[i][1]
        out.append(("arc", mid, p_prev) if mid is not None else p_prev)
    return out


# --------------------------------------------------------------------------- #
# conical flasks
# --------------------------------------------------------------------------- #


def _tangent_from(point, center, radius, upper=True):
    """Tangent point on a circle seen from an outside ``point`` (the one on
    the far / upper side)."""
    px, py = point[0] - center[0], point[1] - center[1]
    d = math.hypot(px, py)
    a = math.atan2(py, px)
    b = math.acos(radius / d)
    ang = a - b if upper else a + b
    return (
        center[0] + radius * math.cos(ang),
        center[1] + radius * math.sin(ang),
    ), math.degrees(ang)


@part(
    category="Labware/Glassware",
    name="Conical flask (Erlenmeyer, ISO 1773)",
    standard="ISO 1773:1997 Laboratory glassware -- Narrow-necked boiling flasks (conical)",
    configurations={f"{v} mL": {"capacity": v} for v in FLASKS},
)
class ErlenmeyerFlask(_Vessel):
    """Narrow-necked conical flask to ISO 1773 Table 1: body Ø at its
    widest, neck Ø, overall height and minimum wall by capacity (250 mL:
    Ø85 / neck 34 / 145 mm, 0.9 mm); neck length 1.1 x neck Ø (3.5.2:
    1-1.25), base radius 17.5 % of D (3.5.3: 15-20 %), a rounded shoulder
    and a reinforced (beaded) rim (3.4.2).

    Source: ISO 1773:1997, Table 1 and 3.5.

    Estimated: shoulder radius (0.6 x neck Ø), rim bead (1 mm x 3 mm), floor = wall.

    Args:
        capacity: nominal capacity (mL).
    """

    def __init__(self, capacity: OneOf[sorted(FLASKS)] = 250):
        D, dn, H, t = lookup(FLASKS, int(capacity), "capacity", "ErlenmeyerFlask")
        self._setup(
            standard="ISO 1773:1997",
            material="borosilicate 3.3",
            estimated=["shoulder radius", "rim bead"],
        )
        R, rn = D / 2.0, dn / 2.0
        Ln = 1.1 * dn
        rb = 0.175 * D
        rs = 0.6 * dn
        zn = H - Ln
        C = (R - rb, rb)
        # outer: base fillet, cone tangent to it towards the neck corner, shoulder fillet
        T, aT = _tangent_from((rn, zn), C, rb)
        sh = g.fillet_corner(T, (rn, zn), (rn, H), rs)
        bead = 1.0
        outer = (
            [(0.0, 0.0), (R - rb, 0.0), _arc_quarter(C, rb, -90.0, aT)]
            + sh
            + [
                (rn, H - 3.0),
                ("arc", (rn + bead, H - 1.5), (rn, H)),
            ]
        )
        # inner: same centres, radii offset by the wall
        Ti, aTi = (
            C[0] + (rb - t) * math.cos(math.radians(aT)),
            C[1] + (rb - t) * math.sin(math.radians(aT)),
        ), aT
        # corner of the inner cone line with the inner neck line
        dx, dy = (rn - T[0]), (zn - T[1])
        k = (rn - t - Ti[0]) / dx
        corner_i = (rn - t, Ti[1] + k * dy)
        sh_i = g.fillet_corner(Ti, corner_i, (rn - t, H), rs + t)
        inner = (
            [(0.0, t), (R - rb, t), _arc_quarter(C, rb - t, -90.0, aTi)]
            + sh_i
            + [(rn - t, H)]
        )
        prof = outer + _reverse(inner)
        g.revolve(self, prof)
        self.solid_volume = g.profile_volume(prof)
        self.capacity, self.diameter, self.neck, self.height, self.wall = (
            int(capacity),
            D,
            dn,
            H,
            t,
        )
        self.neck_base_z = zn
        self.inner_profile = inner
        self._base(D)
        self._anchor("mouth", (0, 0, H), (0, 0, 1), (1, 0, 0))
        self.paint(COLORS["glass"])

    def volume_to_neck(self) -> float:
        """Volume (mL) to the base of the neck: ISO 1773 3.2 makes the
        nominal capacity the series value nearest to but not above it."""
        return self.volume_to(self.neck_base_z)

    def describe(self) -> str:
        return (
            f"{self.capacity} mL conical flask, Ø{self.diameter:g} x {self.height:g} mm"
        )


# --------------------------------------------------------------------------- #
# graduated cylinders
# --------------------------------------------------------------------------- #


def _cylinder_wall(v: int) -> float:
    return 1.0 if v <= 25 else 1.2 if v <= 100 else 1.5 if v <= 500 else 2.0


@part(
    category="Labware/Glassware",
    name="Graduated cylinder (ISO 4788)",
    standard="ISO 4788:2005 Graduated measuring cylinders, Type 1a (tall form, spouted)",
    configurations={
        f"{v} mL class {k}": {"capacity": v, "accuracy": k}
        for v in CYLINDERS
        for k in ("A", "B")
    },
)
class GraduatedCylinder(_Vessel):
    """Tall-form spouted measuring cylinder (ISO 4788 Type 1a) on an
    integral hexagonal glass base: overall height h1 and the internal height
    to the highest graduation h2 from Table 1 (100 mL: 260 / 145 mm); the
    bore follows from capacity / h2 (100 mL: Ø29.6 mm); the top of the scale
    sits at least the Table 1 distance below the rim; graduation heights per
    subdivision are in ``graduations`` (Class A / B error in ``max_error``).

    Source: ISO 4788:2005 Table 1, 9.2-9.6.

    Estimated: wall, hex base size (across flats 1.6 x OD, min 30 mm) and
    thickness, spout size. Graduation lines are not engraved in the solid.

    Args:
        capacity: nominal capacity (mL).
        accuracy: class ``A`` or ``B``.
    """

    def __init__(
        self,
        capacity: OneOf[sorted(CYLINDERS)] = 100,
        accuracy: OneOf[["A", "B"]] = "B",
    ):
        h1, top_min, h2, sub, err_a, err_b = lookup(
            CYLINDERS, int(capacity), "capacity", "GraduatedCylinder"
        )
        lookup({"A": 1, "B": 1}, accuracy, "accuracy class", "GraduatedCylinder")
        self._setup(
            standard="ISO 4788:2005 Type 1a",
            material="borosilicate 3.3",
            estimated=["wall", "hex base", "spout"],
        )
        t = _cylinder_wall(int(capacity))
        ri = math.sqrt(capacity * 1000.0 / (math.pi * h2))
        ro = ri + t
        af = max(30.0, 3.2 * ro)
        tb = 6.0 if capacity <= 100 else 8.0 if capacity <= 500 else 10.0
        z_floor = tb
        z_scale = z_floor + h2
        if h1 - z_scale < top_min:
            raise ValueError(
                f"GraduatedCylinder: no room for the {top_min} mm above the scale"
            )  # pragma: no cover
        hexagon = [
            (
                af / math.sqrt(3.0) * math.cos(math.radians(30 + 60 * k)),
                af / math.sqrt(3.0) * math.sin(math.radians(30 + 60 * k)),
            )
            for k in range(6)
        ]
        g.extrude(self, hexagon, 0.0, tb)
        vol = g.polygon_area(hexagon) * tb
        wall = [(ri, z_floor), (ro, z_floor), (ro, h1), (ri, h1)]
        g.revolve(self, wall)
        vol += g.profile_volume(wall)
        n = 1.5 * t + 1.0
        vol += self._spout(ri, ro, h1, n, max(6.0, 0.5 * ri), max(2.5, 0.25 * ri), t)
        self.solid_volume = vol
        self.capacity, self.accuracy, self.height, self.bore, self.wall = (
            int(capacity),
            accuracy,
            h1,
            2 * ri,
            t,
        )
        self.max_error_ml = err_a if accuracy == "A" else err_b
        self.subdivision_ml = sub
        self.scale_top_z = z_scale
        self.inner_profile = [(0.0, z_floor), (ri, z_floor), (ri, h1)]
        self.graduations: List[Tuple[float, float]] = []
        steps = int(round(capacity / sub))
        for k in range(1, steps + 1):
            ml = k * sub
            self.graduations.append(
                (round(ml, 4), z_floor + ml * 1000.0 / (math.pi * ri * ri))
            )
        self._base(af)
        self._anchor("mouth", (0, 0, h1), (0, 0, 1), (1, 0, 0))
        self.paint(COLORS["glass"])

    def graduation_z(self, ml: float) -> float:
        """Height above the bench of the ``ml`` graduation line."""
        if not (0 < ml <= self.capacity):
            raise ValueError(
                f"GraduatedCylinder: {ml} mL is off the {self.capacity} mL scale"
            )
        return self.inner_profile[0][1] + ml * 1000.0 / (
            math.pi * (self.bore / 2.0) ** 2
        )

    def describe(self) -> str:
        return f"{self.capacity} mL graduated cylinder, class {self.accuracy}"


# --------------------------------------------------------------------------- #
# Petri dishes
# --------------------------------------------------------------------------- #

PETRI = {
    "90 mm": dict(
        base_od=88.0,
        base_h=14.2,
        lid_od=91.6,
        lid_h=8.6,
        wall=0.8,
        floor=1.0,
        top=1.0,
        rib=0.6,
    )
}


@part(
    category="Labware/Petri dishes",
    name="Petri dish base",
    standard="90 mm Petri dish class (single-use polystyrene, ISO 24998 product class)",
    configurations={"90 mm base": {"size": "90 mm"}},
)
class PetriDishBase(LabPart):
    """Bottom of a 90 mm Petri dish: hollow polystyrene dish, 0.8 mm wall
    with a 1 degree draft, 1 mm floor.

    Estimated: all dimensions (typical 90 x 15 mm dishes).

    Args:
        size: dish size.
    """

    def __init__(self, size: OneOf[PETRI] = "90 mm"):
        d = lookup(PETRI, size, "size", "PetriDishBase")
        self._setup(
            standard="90 mm Petri dish class",
            material="polystyrene",
            estimated=["all dimensions"],
        )
        R, h, w, fl = d["base_od"] / 2.0, d["base_h"], d["wall"], d["floor"]
        dr = h * math.tan(math.radians(1.0))
        prof = [
            (0.0, 0.0),
            (R - dr, 0.0),
            (R, h),
            (R - w, h),
            (R - w - dr + (fl / h) * dr, fl),
            (0.0, fl),
        ]
        g.revolve(self, prof)
        self.solid_volume = g.profile_volume(prof)
        self.size, self.height, self.diameter = size, h, 2 * R
        self._anchor("base", (0, 0, 0), (0, 0, -1), (1, 0, 0))
        self.add_interface(BenchFoot(width=2 * R, depth=2 * R), "base")
        self._anchor("rim", (0, 0, h), (0, 0, 1), (1, 0, 0))
        self.add_interface(PlateTop(length=2 * R, width=2 * R), "rim")
        self.paint(COLORS["polystyrene"])


@part(
    category="Labware/Petri dishes",
    name="Petri dish lid",
    standard="90 mm Petri dish class",
    configurations={"90 mm lid": {"size": "90 mm"}},
)
class PetriDishLid(LabPart):
    """Lid of a 90 mm Petri dish: a 1 mm top, 0.8 mm skirt and three vent
    ribs under the top that hold it 0.6 mm off the base rim.

    Estimated: all dimensions.

    Args:
        size: dish size.
    """

    def __init__(self, size: OneOf[PETRI] = "90 mm"):
        d = lookup(PETRI, size, "size", "PetriDishLid")
        self._setup(
            standard="90 mm Petri dish class",
            material="polystyrene",
            estimated=["all dimensions"],
        )
        R, h, w, tp, rib = d["lid_od"] / 2.0, d["lid_h"], d["wall"], d["top"], d["rib"]
        prof = [
            (0.0, h - tp),
            (R - w, h - tp),
            (R - w, 0.0),
            (R, 0.0),
            (R, h),
            (0.0, h),
        ]
        g.revolve(self, prof)
        vol = g.profile_volume(prof)
        rb = d["base_od"] / 2.0
        for k in range(3):  # vent ribs over the base rim, radial
            a = math.radians(90 + 120 * k)
            cx, cy = (rb - 0.4) * math.cos(a), (rb - 0.4) * math.sin(a)
            u = (math.cos(a), math.sin(a), 0.0)
            v = (-math.sin(a), math.cos(a), 0.0)
            g.extrude(
                self,
                g.rect(4.0, 1.2),
                0.0,
                rib,
                origin=(cx, cy, h - tp - rib),
                u=u,
                v=v,
            )
            vol += 4.0 * 1.2 * rib
        self.solid_volume = vol
        self.size, self.height, self.rib = size, h, rib
        self._anchor("inside", (0, 0, h - tp - rib), (0, 0, -1), (1, 0, 0))
        self.add_interface(
            PlateLidSkirt(length=2 * (R - w), width=2 * (R - w)), "inside"
        )
        self.paint(COLORS["polystyrene"])


@assembly(
    category="Labware/Petri dishes",
    name="Petri dish",
    standard="90 mm Petri dish class",
    configurations={"90 mm dish": {"size": "90 mm"}},
)
class PetriDish(Assembly):
    """A 90 mm Petri dish: base with the lid on its vent ribs (``connect``).

    Exposed: ``base``.

    Args:
        size: dish size.
    """

    def __init__(self, size: OneOf[PETRI] = "90 mm"):
        self.base = PetriDishBase(size)
        self.lid = PetriDishLid(size)
        self.ground(self.base)
        self.connect(self.lid.interface("inside"), self.base.interface("rim"))
        self.expose(self.base.interface("base"), "base")
