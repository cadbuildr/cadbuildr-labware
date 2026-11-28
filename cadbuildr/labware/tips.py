"""Pipette tips (10 / 200 / 1000 µL) and 96-format SBS tip racks.

Tip frame: origin at the tip end on the axis, +Z up to the collar.
Rack frame: SBS footprint centre on datum A, +Y towards row A.
"""

from __future__ import annotations

from typing import List

from cadbuildr.foundation import Assembly
from cadbuildr.foundation.library import Num, OneOf, assembly, part

from . import _geom as g
from ._base import COLORS, LabPart
from .errors import check_range, lookup
from .interfaces import SBSFootprint, TipHole, TipShoulder
from .plates import well_center, well_name
from .tables import FORMATS, SLAS, TIPS

__all__ = ["LoadedTipRack", "PipetteTip", "TipRack", "tip_profile"]

RACK_WALL = 1.5
RACK_DECK = 1.5
TIP_CLEARANCE_BELOW = 4.0  # tip end above the bench when racked


def tip_profile(volume: str) -> List:
    """(r, z) section of a tip wall: tapered hollow body from the end
    orifice to the collar, the collar step (where it hangs in a rack) and
    the mounting bore."""
    t = lookup(TIPS, volume, "tip volume", "tip_profile")
    L, c = t["length"], t["collar"]
    zc = L - c
    return [
        (t["end_id"] / 2.0, 0.0),
        (t["end_od"] / 2.0, 0.0),
        (t["body_od"] / 2.0, zc),
        (t["collar_od"] / 2.0, zc),
        (t["collar_od"] / 2.0, L),
        (t["top_id"] / 2.0, L),
        (t["top_id"] / 2.0, zc),
        (t["body_od"] / 2.0 - t["wall"], zc - 1.0),
    ]


@part(
    category="Labware/Pipette tips",
    name="Pipette tip",
    standard="Universal-fit pipette tip (10 / 200 / 1000 uL class)",
    configurations={f"{k} tip": {"volume": k} for k in TIPS},
)
class PipetteTip(LabPart):
    """Disposable pipette tip as a real tapered hollow solid: an orifice at
    the end, a conical body, the collar step it hangs on in a rack and the
    mounting bore for the pipette cone.

    Source: tip lengths of the 96-tip racks in the Opentrons labware
    definitions (10 / 1000 uL) and the common 51 mm universal 200 uL tip.

    Estimated: all diameters, wall, collar length (vendor-specific).

    Args:
        volume: ``10 uL``, ``200 uL`` or ``1000 uL``.
    """

    def __init__(self, volume: OneOf[TIPS] = "200 uL"):
        t = lookup(TIPS, volume, "tip volume", "PipetteTip")
        self._setup(
            standard="Universal-fit tip class",
            material="polypropylene",
            estimated=["diameters", "wall", "collar"],
        )
        prof = tip_profile(volume)
        g.revolve(self, prof)
        self.solid_volume = g.profile_volume(prof)
        self.volume_ul, self.length = t["ul"], t["length"]
        self.collar_od, self.body_od = t["collar_od"], t["body_od"]
        zc = t["length"] - t["collar"]
        self.shoulder_z = zc
        self._anchor("end", (0, 0, 0), (0, 0, -1), (1, 0, 0))
        self._anchor("shoulder", (0, 0, zc), (0, 0, -1), (1, 0, 0))
        self.add_interface(
            TipShoulder(volume=volume, collar_od=t["collar_od"], body_od=t["body_od"]),
            "shoulder",
        )
        self._anchor("mount", (0, 0, t["length"]), (0, 0, 1), (1, 0, 0))
        self.paint(COLORS["tip"])

    def describe(self) -> str:
        return f"{self.volume_ul} uL pipette tip, {self.length:g} mm"


def rack_hole(volume: str) -> float:
    """Tip-rack hole: between the body under the collar and the collar."""
    t = TIPS[volume]
    return round((t["body_od"] + t["collar_od"]) / 2.0, 3)


@part(
    category="Labware/Pipette tips",
    name="Tip rack (96, SBS)",
    standard="ANSI SLAS 1-2004 footprint, SLAS 4-2004 96-position grid",
    configurations={f"{k} rack": {"volume": k} for k in TIPS},
)
class TipRack(LabPart):
    """96-position tip rack on the ANSI/SLAS footprint: hollow moulded box
    (1.5 mm walls, 3.18 mm corner radii) tall enough that the hanging tips
    clear the bench by 4 mm, and a top deck with 96 holes on the SLAS 4
    grid (9 mm, A1 at 14.38 / 11.24 mm) that the tip collars hang on.

    Estimated: wall / deck thickness, hole size (between the tip body and collar).

    Args:
        volume: tip size the rack holds.
    """

    def __init__(self, volume: OneOf[TIPS] = "200 uL"):
        t = lookup(TIPS, volume, "tip volume", "TipRack")
        self._setup(
            standard="ANSI SLAS 1-2004 / 4-2004",
            material="polypropylene",
            estimated=["walls", "hole size"],
        )
        L, W, R = SLAS["length"], SLAS["width"], SLAS["corner_radius"]
        H = t["length"] - t["collar"] + TIP_CLEARANCE_BELOW
        outer = g.rounded_rect(L, W, R)
        inner = g.rounded_rect(L - 2 * RACK_WALL, W - 2 * RACK_WALL, R - RACK_WALL)
        g.ring(self, outer, inner, 0.0, H - RACK_DECK)
        g.extrude(self, outer, H - RACK_DECK, H)
        d = rack_hole(volume)
        xa, ya = well_center(96, "A1")
        seed = g.revolve(
            self,
            [
                (0, H - RACK_DECK - 0.01),
                (d / 2, H - RACK_DECK - 0.01),
                (d / 2, H + 0.01),
                (0, H + 0.01),
            ],
            base=(xa, ya, 0),
            cut=True,
            add=False,
        )
        g.grid(self, seed, 12, 8, 9.0, 9.0)
        self.solid_volume = (g.loop_area(outer) - g.loop_area(inner)) * (
            H - RACK_DECK
        ) + (g.loop_area(outer) - 96 * 3.141592653589793 * d * d / 4) * RACK_DECK
        self.volume_key, self.height, self.hole_d = volume, H, d
        self._anchor("bottom", (0, 0, 0), (0, 0, -1), (1, 0, 0))
        self.add_interface(SBSFootprint(length=L, width=W, flange="none"), "bottom")
        f = FORMATS[96]
        for r in range(int(f["rows"])):
            for c in range(int(f["cols"])):
                name = well_name(r, c)
                x, y = well_center(96, name)
                self._anchor(f"tip_{name}", (x, y, H), (0, 0, 1), (1, 0, 0))
                self.add_interface(
                    TipHole(d=d, volume=volume), f"tip_{name}", group="tips"
                )
        self.paint(
            COLORS["cap blue"] if volume == "1000 uL" else COLORS["polypropylene"]
        )

    def describe(self) -> str:
        return f"96 x {self.volume_key} tip rack"


@assembly(
    category="Labware/Pipette tips",
    name="Loaded tip rack",
    standard="ANSI SLAS 1-2004 footprint + tips",
    configurations={f"{k} rack, full": {"volume": k, "count": 96} for k in TIPS},
)
class LoadedTipRack(Assembly):
    """A :class:`TipRack` with ``count`` tips hung in it (A1, B1 ... H1, A2
    ...), each placed by ``connect`` (tip shoulder on a rack hole).

    Exposed: ``bottom`` (the SBS footprint).

    Args:
        volume: tip size.
        count: tips loaded (0-96), filled column by column.
    """

    def __init__(
        self,
        volume: OneOf[TIPS] = "200 uL",
        count: Num(min=0, max=96, step=1, unit=None, integer=True) = 96,
    ):
        n = int(check_range(count, 0, 96, "count", "LoadedTipRack"))
        self.rack = TipRack(volume)
        self.ground(self.rack)
        self.tips = []
        f = FORMATS[96]
        for i in range(n):
            c, r = divmod(i, int(f["rows"]))
            tip = PipetteTip(volume)
            self.connect(
                tip.interface("shoulder"), self.rack.interface(f"tip_{well_name(r, c)}")
            )
            self.tips.append(tip)
        self.expose(self.rack.interface("bottom"), "bottom")
