"""Tubes: microcentrifuge (1.5 / 2.0 mL), conical centrifuge (15 / 50 mL),
cryovials, test tubes, and the open-cap envelope of a microtube.

Tube frame: origin at the bottom tip on the axis, +Z up the tube. Every
tube is a real hollow solid revolved from its wall section; caps are
modelled closed (screw caps fused to the neck, the thread is cosmetic).
"""

from __future__ import annotations

import math
from typing import Dict

from cadbuildr.foundation.library import OneOf, part

from . import _geom as g
from ._base import COLORS, Envelope, LabPart
from .errors import lookup
from .interfaces import TubeBase
from .tables import CONICAL_TUBES, CRYOVIALS, MICRO_TUBES, TEST_TUBES

__all__ = [
    "ConicalTube",
    "Cryovial",
    "MicroTube",
    "MicroTubeCapEnvelope",
    "TestTube",
    "block_cylinder_overlap",
]

C45 = math.sqrt(0.5)


def block_cylinder_overlap(r: float, x_in: float, half_w: float, n: int = 400) -> float:
    """Area shared by a disc of radius ``r`` and the strip ``x >= x_in``,
    ``|y| <= half_w`` (Simpson's rule): what a block butted into a cylinder
    from the side overlaps, per unit height."""
    if x_in >= r:
        return 0.0
    a = min(half_w, math.sqrt(r * r - x_in * x_in))
    if a <= 0:
        return 0.0
    n += n % 2
    h = 2 * a / n

    def f(y: float) -> float:
        return max(0.0, math.sqrt(max(r * r - y * y, 0.0)) - x_in)

    s = f(-a) + f(a) + sum((4 if i % 2 else 2) * f(-a + i * h) for i in range(1, n))
    return s * h / 3.0


class _Tube(LabPart):
    def _finish(
        self, kind: str, d: float, length: float, rim_z: float, ml: float
    ) -> None:
        self.kind, self.od, self.length, self.rim_z, self.nominal_ml = (
            kind,
            d,
            length,
            rim_z,
            ml,
        )
        self._anchor("base", (0, 0, 0), (0, 0, -1), (1, 0, 0))
        self.add_interface(TubeBase(kind=kind, d=d, length=length), "base")
        self._anchor("rim", (0, 0, rim_z), (0, 0, 1), (1, 0, 0))
        self._anchor("top", (0, 0, length), (0, 0, 1), (1, 0, 0))

    def describe(self) -> str:
        return f"{self.kind} tube, Ø{self.od:g} x {self.length:g} mm"


@part(
    category="Labware/Tubes",
    name="Microcentrifuge tube",
    standard="Eppendorf Safe-Lock 1.5 / 2.0 mL class (technical data sheet 0012 595 671-00)",
    configurations={f"{k} Safe-Lock class": {"size": k} for k in MICRO_TUBES},
)
class MicroTube(_Tube):
    """Snap-cap microcentrifuge tube: Ø10.4 mm body, Ø10.8 mm rim collar,
    1.5 mL with a 20 mm conical bottom (37.8 mm long, 38.9 closed), 2.0 mL
    round bottom (39.1 / 40.0 mm); the closed cap (disc, plug, hinge strap
    and lid tab) on top. :class:`MicroTubeCapEnvelope` is the open cap's
    sweep (59 x 41 mm per the data sheet).

    Source: Eppendorf Tubes Snap Cap technical data sheet (dimension drawings).

    Estimated: wall 0.6 mm, tip flat Ø2.4, cap plug depth 3 mm, hinge strap
    and lid tab sizes; the Safe-Lock latch is not modelled.

    Args:
        size: ``1.5 mL`` (conical) or ``2.0 mL`` (round bottom).
    """

    def __init__(self, size: OneOf[MICRO_TUBES] = "1.5 mL"):
        t = lookup(MICRO_TUBES, size, "size", "MicroTube")
        self._setup(
            standard="Eppendorf Safe-Lock class",
            material="polypropylene",
            estimated=["wall", "cap details"],
        )
        wall = 0.6
        ro, rr, L, hr = t["od"] / 2.0, t["rim"] / 2.0, t["length"], t["rim_h"]
        ri = ro - wall
        if t["bottom"] == "conical":
            cone = t["cone"]
            prof = [
                (0.0, 0.0), (1.2, 0.0), (ro, cone), (ro, L - hr), (rr, L - hr), (rr, L),
                (ri, L), (ri, cone + 0.25), (0.6, 0.9), (0.0, 0.9),
            ]  # fmt: skip
        else:
            prof = [
                (0.0, 0.0), ("arc", (ro * C45, ro - ro * C45), (ro, ro)), (ro, L - hr), (rr, L - hr), (rr, L),
                (ri, L), (ri, ro), ("arc", (ri * C45, ro - ri * C45), (0.0, ro - ri)),
            ]  # fmt: skip
        g.revolve(self, prof)
        vol = g.profile_volume(prof)
        # closed cap: disc on the rim, hollow plug into the bore, hinge strap, lid tab
        ct = t["closed"] - L
        g.revolve(self, [(0.0, L), (rr + 0.3, L), (rr + 0.3, L + ct), (0.0, L + ct)])
        vol += g.cyl(rr + 0.3, ct)
        plug = [(ri - 0.6, L - 3.0), (ri, L - 3.0), (ri, L), (ri - 0.6, L)]
        g.revolve(self, plug)
        vol += g.profile_volume(plug)
        x_in = -(rr + 0.3) - 1.4
        g.extrude(self, g.rect(1.8, 3.0, x_in + 0.9 - 0.2, 0.0), L - 4.0, L + ct)
        overlap_r = [(L - 4.0, L - hr, ro), (L - hr, L, rr), (L, L + ct, rr + 0.3)]
        strap = 1.8 * 3.0 * (4.0 + ct)
        for (
            z0,
            z1,
            rad,
        ) in overlap_r:  # the strap's inner face sinks 0.2 mm into the tube
            strap -= block_cylinder_overlap(rad, -(x_in + 1.6), 1.5) * (z1 - z0)
        vol += strap
        g.extrude(
            self, g.rect(3.5, 4.0, rr + 0.3 + 1.75 - 0.2, 0.0), L + ct - 0.8, L + ct
        )
        vol += 3.5 * 4.0 * 0.8 - block_cylinder_overlap(rr + 0.3, rr + 0.1, 2.0) * 0.8
        self.solid_volume = vol
        self.size, self.bottom = size, t["bottom"]
        self.cap_open = {"height": t["open_h"], "reach": t["open_w"]}
        self._finish(f"{size} micro", t["rim"], t["closed"], L, t["ml"])
        self.paint(COLORS["polypropylene"])

    def inner_volume_ml(self) -> float:
        """Inside volume to the rim (mL)."""
        t = MICRO_TUBES[self.size]
        ri = t["od"] / 2.0 - 0.6
        L = t["length"]
        if t["bottom"] == "conical":
            return (
                g.frustum(0.6, ri, t["cone"] + 0.25 - 0.9)
                + g.cyl(ri, L - t["cone"] - 0.25)
            ) / 1000.0
        ro = t["od"] / 2.0
        return (2.0 / 3.0 * math.pi * ri**3 + g.cyl(ri, L - ro)) / 1000.0


@part(
    category="Labware/Tubes",
    name="Microtube open-cap envelope",
    standard="Eppendorf Safe-Lock class open-cap dimensions (data sheet)",
    configurations={f"{k} open cap": {"size": k} for k in MICRO_TUBES},
)
class MicroTubeCapEnvelope(Envelope):
    """Keep-out of a microtube with its cap open (the hinge sweep): from the
    rim up to the open height (59 / 60 mm above the tube bottom) and out to
    the reach (41 / 42 mm, hinge side = -X). An envelope, not a part.

    Source: Eppendorf data sheet ("approx." open-cap dimensions).

    Args:
        size: ``1.5 mL`` or ``2.0 mL``.
    """

    def __init__(self, size: OneOf[MICRO_TUBES] = "1.5 mL"):
        t = lookup(MICRO_TUBES, size, "size", "MicroTubeCapEnvelope")
        self._setup(
            standard="Eppendorf open-cap envelope",
            material="envelope",
            estimated=["cap width"],
        )
        rr = t["rim"] / 2.0
        w, h, z0 = t["open_w"], t["open_h"], t["length"]
        g.extrude(self, g.rect(w, 2 * rr + 1.0, rr - w / 2.0, 0.0), z0, h)
        self.solid_volume = w * (2 * rr + 1.0) * (h - z0)
        self._anchor("base", (0, 0, 0), (0, 0, -1), (1, 0, 0))
        self.add_interface(TubeBase(kind=f"{size} micro", d=t["rim"], length=h), "base")
        self.paint(COLORS["envelope"])


@part(
    category="Labware/Tubes",
    name="Conical centrifuge tube",
    standard="15 mL (17 x 120 mm) / 50 mL (30 x 115 mm) conical tube class (Corning Falcon catalogue)",
    configurations={f"{k} conical": {"size": k} for k in CONICAL_TUBES},
)
class ConicalTube(_Tube):
    """Screw-cap conical centrifuge tube: OD x length with the cap (15 mL
    Ø17 x 120, 50 mL Ø30 x 115 mm), a hollow conical tip, and the cap
    screwed on (thread cosmetic). The self-standing 50 mL adds the skirt.

    Source: Corning Falcon conical tube catalogue (OD x length).

    Estimated: cone length, tip flat, wall, cap Ø / height, skirt size.

    Args:
        size: ``15 mL``, ``50 mL`` or ``50 mL self-standing``.
    """

    def __init__(self, size: OneOf[CONICAL_TUBES] = "15 mL"):
        t = lookup(CONICAL_TUBES, size, "size", "ConicalTube")
        self._setup(
            standard="Conical tube class (Falcon-type)",
            material="polypropylene",
            estimated=["cone", "wall", "cap", "skirt"],
        )
        ro, w, cone, rt = t["od"] / 2.0, t["wall"], t["cone"], t["tip"] / 2.0
        ri = ro - w
        top_t = 2.0
        rim = t["length"] - top_t
        prof = [
            (0.0, 0.0),
            (rt, 0.0),
            (ro, cone),
            (ro, rim),
            (ri, rim),
            (ri, cone + 0.5 * w),
            (max(rt - w, 0.3), w),
            (0.0, w),
        ]
        g.revolve(self, prof)
        vol = g.profile_volume(prof)
        rc, hc = t["cap_d"] / 2.0, t["cap_h"]
        cap = [
            (ro, t["length"] - hc),
            (rc, t["length"] - hc),
            (rc, t["length"]),
            (0.0, t["length"]),
            (0.0, rim),
            (ro, rim),
        ]
        g.revolve(self, cap)
        vol += g.profile_volume(cap)
        if t["skirt"]:
            so, si = ro - 3.0, ro - 4.0
            zs = (
                (so - rt) / (ro - rt) * cone
            )  # where the cone reaches the skirt's outside
            zi = (si - rt) / (ro - rt) * cone
            g.revolve(self, [(si, 0.0), (so, 0.0), (so, zs), (si, zs)])
            vol += (g.cyl(so, zs) - g.cyl(si, zs)) - (
                g.frustum(si, so, zs - zi) - g.cyl(si, zs - zi)
            )
        self.solid_volume = vol
        self.size = size
        self.thread = {"cosmetic": True, "length": hc - top_t}
        self._finish(f"{size} conical", t["od"], t["length"], rim, t["ml"])
        self.paint(COLORS["polypropylene"])


@part(
    category="Labware/Tubes",
    name="Cryovial",
    standard="External-thread self-standing cryovial class (Ø12.5 mm)",
    configurations={f"{k} cryovial": {"size": k} for k in CRYOVIALS},
)
class Cryovial(_Tube):
    """External-thread, self-standing cryogenic vial: Ø12.5 mm body with a
    skirt foot under a round inside bottom, the screw cap fused on (thread
    cosmetic).

    Estimated: all dimensions (common 1.2 / 2 / 5 mL cryovial catalogue sizes).

    Args:
        size: ``1.2 mL``, ``2.0 mL`` or ``5.0 mL``.
    """

    def __init__(self, size: OneOf[CRYOVIALS] = "2.0 mL"):
        t = lookup(CRYOVIALS, size, "size", "Cryovial")
        self._setup(
            standard="Cryovial class",
            material="polypropylene",
            estimated=["all dimensions"],
        )
        ro, w = t["od"] / 2.0, t["wall"]
        ri = ro - w
        top_t = 1.5
        rim = t["length"] - top_t
        foot = 3.0
        zc = foot + ri + w
        rb = ri + w  # outer radius of the dome
        z_meet = zc - math.sqrt(rb * rb - ri * ri)
        a_o = math.atan2(z_meet - zc, ri)
        mid_o = g.arc_point((0.0, zc), rb, math.degrees((a_o + (-math.pi / 2)) / 2.0))
        prof = [
            (ri, 0.0), (ro, 0.0), (ro, rim), (ri, rim), (ri, zc),
            ("arc", (ri * C45, zc - ri * C45), (0.0, zc - ri)),
            (0.0, zc - rb), ("arc", (abs(mid_o[0]), mid_o[1]), (ri, z_meet)),
        ]  # fmt: skip
        g.revolve(self, prof)
        vol = g.profile_volume(prof)
        rc, hc = t["cap_d"] / 2.0, t["cap_h"]
        cap = [
            (ro, t["length"] - hc),
            (rc, t["length"] - hc),
            (rc, t["length"]),
            (0.0, t["length"]),
            (0.0, rim),
            (ro, rim),
        ]
        g.revolve(self, cap)
        vol += g.profile_volume(cap)
        self.solid_volume = vol
        self.size = size
        self._finish(f"{size} cryovial", t["od"], t["length"], rim, t["ml"])
        self.paint(COLORS["cap orange"])


@part(
    category="Labware/Tubes",
    name="Test tube",
    standard="ISO 4142 test / culture tube series (OD x length), borosilicate 3.3",
    configurations={f"{k} mm": {"size": k} for k in TEST_TUBES},
)
class TestTube(_Tube):
    """Rimless round-bottom test tube (ISO 4142 OD x length series),
    borosilicate glass, hollow with a hemispherical bottom.

    Estimated: wall thickness (medium wall).

    Args:
        size: ``12 x 75`` ... ``25 x 150`` (OD x length, mm).
    """

    __test__ = False  # not a pytest class

    def __init__(self, size: OneOf[TEST_TUBES] = "16 x 100"):
        t = lookup(TEST_TUBES, size, "size", "TestTube")
        self._setup(
            standard="ISO 4142 (OD x length)",
            material="borosilicate 3.3",
            estimated=["wall"],
        )
        ro, w, L = t["od"] / 2.0, t["wall"], t["length"]
        ri = ro - w
        prof = [
            (0.0, 0.0), ("arc", (ro * C45, ro - ro * C45), (ro, ro)), (ro, L), (ri, L), (ri, ro),
            ("arc", (ri * C45, ro - ri * C45), (0.0, ro - ri)),
        ]  # fmt: skip
        g.revolve(self, prof)
        self.solid_volume = g.profile_volume(prof)
        self.size = size
        self._finish(
            f"{size} test tube",
            t["od"],
            L,
            L,
            (2.0 / 3.0 * math.pi * ri**3 + g.cyl(ri, L - ro)) / 1000.0,
        )
        self.paint(COLORS["glass"])


def tube_for(kind: str) -> LabPart:
    """The tube part for a tube kind name (``"1.5 mL micro"``, ``"50 mL conical"`` ...)."""
    from .tables import TUBE_KINDS

    fam, key = lookup(TUBE_KINDS, kind, "tube", "tube_for")
    return {
        "micro": MicroTube,
        "conical": ConicalTube,
        "cryovial": Cryovial,
        "test": TestTube,
    }[fam](key)


TUBE_CLASSES: Dict[str, type] = {
    "micro": MicroTube,
    "conical": ConicalTube,
    "cryovial": Cryovial,
    "test": TestTube,
}
