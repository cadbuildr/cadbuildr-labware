"""Lab enclosure envelopes for room / bench layout: Class II biosafety
cabinets and fume cupboards in 4 / 5 / 6 ft widths. These are explicitly
envelopes (outer keep-out, work chamber and front opening, work-surface
height), not models of the equipment.

Frame: origin on the floor at the centre of the cabinet's footprint, front
towards -Y, +Z up.
"""

from __future__ import annotations

from cadbuildr.foundation.library import OneOf, part

from . import _geom as g
from ._base import COLORS, Envelope
from .errors import lookup
from .interfaces import BenchFoot, BenchTop
from .tables import BSC, FUME_HOODS

__all__ = ["BiosafetyCabinetEnvelope", "FumeHoodEnvelope"]


class _CabinetEnvelope(Envelope):
    def _build(self, s: dict, kind: str) -> None:
        w, d, h = s["w"], s["d"], s["h"]
        zs, zw, zd, oh, ih = (
            s["surface"],
            s["zone_w"],
            s["zone_d"],
            s["opening"],
            s["inside_h"],
        )
        front = 60.0  # sash / front panel
        g.extrude(self, g.rect(w, d), 0.0, h)
        y0 = -d / 2.0 + front
        chamber = g.rect(zw, zd, 0.0, y0 + zd / 2.0)
        g.extrude(self, chamber, zs, zs + ih, cut=True)
        opening = g.rect(zw, front + 0.02, 0.0, -d / 2.0 + front / 2.0 - 0.01)
        g.extrude(self, opening, zs, zs + oh, cut=True)
        self.solid_volume = w * d * h - zw * zd * ih - zw * front * oh
        self.width, self.depth, self.height, self.surface_height = w, d, h, zs
        self.opening_height, self.work_zone = oh, (zw, zd)
        self.kind = kind
        self._anchor("floor", (0, 0, 0), (0, 0, -1), (1, 0, 0))
        self.add_interface(BenchFoot(width=w, depth=d), "floor")
        self._anchor("work_surface", (0.0, y0 + zd / 2.0, zs), (0, 0, 1), (1, 0, 0))
        self.add_interface(BenchTop(width=zw, depth=zd), "work_surface")
        self.paint(COLORS["envelope"])


@part(
    category="Labware/Enclosures",
    name="Biosafety cabinet envelope",
    standard="Class II biosafety cabinet (NSF/ANSI 49 / EN 12469 type) envelope, Estimated",
    configurations={f"{k} cabinet": {"width": k} for k in BSC},
)
class BiosafetyCabinetEnvelope(_CabinetEnvelope):
    """Layout envelope of a Class II biosafety cabinet on its stand:
    external width x depth x height, the work chamber, the ~200 mm front
    opening and the work surface at 750 mm (``work_surface`` is a
    ``BenchTop``, so labware can be placed inside).

    Estimated: every dimension (typical 4 / 5 / 6 ft cabinets; check the
    vendor drawing before a room layout is final).

    Args:
        width: nominal width (``4 ft``, ``5 ft``, ``6 ft``).
    """

    def __init__(self, width: OneOf[BSC] = "4 ft"):
        s = lookup(BSC, width, "width", "BiosafetyCabinetEnvelope")
        self._setup(
            standard="Class II BSC envelope (Estimated)",
            material="envelope",
            estimated=["all dimensions"],
        )
        self._build(s, f"{width} biosafety cabinet")


@part(
    category="Labware/Enclosures",
    name="Fume cupboard envelope",
    standard="Fume cupboard (EN 14175 widths 1200 / 1500 / 1800) envelope, Estimated",
    configurations={f"{k} hood": {"width": k} for k in FUME_HOODS},
)
class FumeHoodEnvelope(_CabinetEnvelope):
    """Layout envelope of a bench-mounted fume cupboard on its base
    cabinet: external size, chamber, 500 mm sash opening and the work
    surface at 900 mm (``work_surface`` is a ``BenchTop``).

    Estimated: every dimension (EN 14175 nominal widths, typical depth / height).

    Args:
        width: nominal width (``4 ft`` = 1200, ``5 ft`` = 1500, ``6 ft`` = 1800 mm).
    """

    def __init__(self, width: OneOf[FUME_HOODS] = "5 ft"):
        s = lookup(FUME_HOODS, width, "width", "FumeHoodEnvelope")
        self._setup(
            standard="fume cupboard envelope (Estimated)",
            material="envelope",
            estimated=["all dimensions"],
        )
        self._build(s, f"{width} fume cupboard")
