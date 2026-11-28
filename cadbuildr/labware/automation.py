"""Automation fixtures for SBS labware: plate nests / risers, a generic
liquid-handler deck plate and plate hotels (stackers), sized from the ANSI
SLAS 1-2004 footprint and its +-0.5 mm tolerance.

Frame: origin at the footprint centre on the bench / deck, +Y towards the
plate's row A, +Z up.
"""

from __future__ import annotations

import math
from typing import List

from cadbuildr.foundation import Loft, LinearPattern, Point3D, Sketch
from cadbuildr.foundation.checks import issue
from cadbuildr.foundation.library import Num, OneOf, part

from . import _geom as g
from ._base import COLORS, LabPart
from .errors import OutOfRange, check_range, lookup
from .interfaces import SBSFootprint, SBSSeat
from .plates import PlateLid
from .tables import PLATES, SLAS

__all__ = ["DeckPlate", "PlateHotel", "PlateNest", "pocket_size", "stack_height"]

#: Diametral play a nest adds on top of the largest SLAS plate.
NEST_PLAY = 0.5
LEAD_IN = 1.5


def pocket_size(play: float = NEST_PLAY):
    """Inside size of a nest pocket: SLAS 1 nominal + the +-0.5 mm side
    tolerance on both sides + ``play`` (127.76 + 1.0 + 0.5 = 129.26 mm)."""
    t = SLAS["tol_side"]
    return SLAS["length"] + 2 * t + play, SLAS["width"] + 2 * t + play


def stack_height(plate: str, lid: bool = False) -> float:
    """Height of a named plate (+ its standard lid on top), mm."""
    h = float(lookup(PLATES, plate, "plate", "stack_height")["height"])
    if lid:
        h += PlateLid().height - PlateLid().skirt
    return h


def _pocket(
    part,
    cx: float,
    cy: float,
    top: float,
    depth: float,
    length: float,
    width: float,
    r: float,
) -> float:
    """Cut a rounded pocket with a 45 deg lead-in of LEAD_IN and corner
    relief holes; returns the volume removed (inside the material)."""
    loop = g.rounded_rect(length, width, r, cx, cy)
    g.extrude(part, loop, top - depth, top + 0.01, cut=True)
    s_top = Sketch(g.plane(part, (0, 0, top + 0.01), (1, 0, 0), (0, 1, 0)))
    s_bot = Sketch(g.plane(part, (0, 0, top - LEAD_IN), (1, 0, 0), (0, 1, 0)))
    big = g.rect(length + 2 * LEAD_IN, width + 2 * LEAD_IN, cx, cy)
    small = g.rect(length, width, cx, cy)
    part.add_operation(
        Loft(
            [g.closed_shape(s_top, big), g.closed_shape(s_bot, small)],
            ruled=True,
            cut=True,
        )
    )
    a1, a2 = (length + 2 * LEAD_IN) * (width + 2 * LEAD_IN), length * width
    # top LEAD_IN: the lead-in frustum contains the pocket; below it, the pocket
    vol = LEAD_IN / 3.0 * (a1 + a2 + (a1 * a2) ** 0.5) + g.loop_area(loop) * (
        depth - LEAD_IN
    )
    # corner reliefs: Ø4 mm, 0.5 mm deeper than the pocket, centred on the corners
    rr = 2.0
    corners = [
        (cx + sx * (length / 2 - 0.6), cy + sy * (width / 2 - 0.6))
        for sx in (-1, 1)
        for sy in (-1, 1)
    ]
    g.circles(part, corners, rr, top - depth - 0.5, top - depth + 0.01, cut=True)
    vol += 4 * 3.141592653589793 * rr * rr * 0.5
    return vol


@part(
    category="Labware/Automation",
    name="Plate nest / riser",
    standard="Fits ANSI SLAS 1-2004 plates (+-0.5 mm), SLAS footprint spigot",
    configurations={
        "Nest 12 mm": {"height": 12.0},
        "Riser 40 mm": {"height": 40.0},
        "Riser 80 mm": {"height": 80.0},
    },
)
class PlateNest(LabPart):
    """Aluminium plate nest for a liquid-handler deck: an SLAS-footprint
    spigot underneath (it drops into any deck position), a body 140 x 98 mm,
    and a pocket on top sized for the largest SLAS 1 plate plus 0.5 mm
    (129.26 x 86.98 mm), 4 mm deep (deeper than the 2.41 mm short flange),
    with a 1.5 mm x 45 deg lead-in and corner reliefs. Taller nests are
    deck risers / adapters.

    Source: ANSI SLAS 1-2004 (footprint tolerance), SLAS 3-2004 (flange heights).

    Estimated: body size, spigot height 3 mm, pocket depth, relief size.

    Args:
        height: overall height (mm).
    """

    def __init__(self, height: Num(min=8, max=150, step=0.5) = 12.0):
        h = check_range(height, 8, 150, "height", "PlateNest")
        self._setup(
            standard="SLAS-footprint nest",
            material="aluminium 6061",
            estimated=["body", "spigot", "pocket depth"],
        )
        L, W, R = SLAS["length"], SLAS["width"], SLAS["corner_radius"]
        spigot = 3.0
        foot = g.rounded_rect(L, W, R)
        g.extrude(self, foot, 0.0, spigot)
        vol = g.loop_area(foot) * spigot
        body = g.rounded_rect(140.0, 98.0, 5.0)
        g.extrude(self, body, spigot, h)
        vol += g.loop_area(body) * (h - spigot)
        pl, pw = pocket_size()
        depth = 4.0
        if h - spigot < depth + 2.0:
            raise OutOfRange(
                f"PlateNest: a {h:g} mm nest is too low for the {depth:g} mm pocket"
            )
        vol -= _pocket(self, 0.0, 0.0, h, depth, pl, pw, R + 0.5)
        self.solid_volume = vol
        self.height, self.pocket = h, (pl, pw)
        self._anchor("bottom", (0, 0, 0), (0, 0, -1), (1, 0, 0))
        self.add_interface(SBSFootprint(length=L, width=W, flange="spigot"), "bottom")
        self._anchor("seat", (0, 0, h - depth), (0, 0, 1), (1, 0, 0))
        self.add_interface(SBSSeat(kind="nest", length=pl, width=pw), "seat")
        self.paint(COLORS["anodized"])


@part(
    category="Labware/Automation",
    name="Liquid-handler deck plate",
    standard="Generic SBS-position deck (pockets per ANSI SLAS 1-2004 +-0.5 mm)",
    configurations={
        "2 x 3 deck": {"rows": 2, "cols": 3},
        "3 x 4 deck": {"rows": 3, "cols": 4},
    },
)
class DeckPlate(LabPart):
    """Generic liquid-handler deck: a 10 mm aluminium plate with ``rows`` x
    ``cols`` SBS positions on a 146 x 104 mm grid, each a 2 mm locating
    pocket (SLAS max plate + 0.5 mm, lead-in, corner reliefs) binding
    ``SBSSeat("deck")`` named ``pos_<row><col>`` (A1 at the back-left).

    Estimated: grid pitch, plate thickness, margins (not a vendor deck).

    Args:
        rows: positions front to back.
        cols: positions left to right.
    """

    def __init__(
        self,
        rows: Num(min=1, max=4, step=1, unit=None, integer=True) = 2,
        cols: Num(min=1, max=6, step=1, unit=None, integer=True) = 3,
    ):
        rows = int(check_range(rows, 1, 4, "rows", "DeckPlate"))
        cols = int(check_range(cols, 1, 6, "cols", "DeckPlate"))
        self._setup(
            standard="generic SBS deck (Estimated)",
            material="aluminium 6061",
            estimated=["pitch", "thickness"],
        )
        px, py, t, m = 146.0, 104.0, 10.0, 10.0
        Lx, Ly = cols * px + 2 * m, rows * py + 2 * m
        outline = g.rounded_rect(Lx, Ly, 8.0)
        g.extrude(self, outline, 0.0, t)
        vol = g.loop_area(outline) * t
        pl, pw = pocket_size()
        self.positions: List[str] = []
        for i in range(rows):
            for j in range(cols):
                x = -Lx / 2 + m + px / 2 + j * px
                y = Ly / 2 - m - py / 2 - i * py
                vol -= _pocket(self, x, y, t, 2.0, pl, pw, SLAS["corner_radius"] + 0.5)
                name = f"pos_{chr(65 + i)}{j + 1}"
                self._anchor(name, (x, y, t - 2.0), (0, 0, 1), (1, 0, 0))
                self.add_interface(
                    SBSSeat(kind="deck", length=pl, width=pw), name, group="positions"
                )
                self.positions.append(name)
        self.solid_volume = vol
        self.size = (Lx, Ly)
        self.paint(COLORS["aluminium"])


@part(
    category="Labware/Automation",
    name="Plate hotel (stacker)",
    standard="SBS plate hotel; shelf pitch checked against the plate stack height (Estimated frame)",
    configurations={
        "10 x 96-well plates": {
            "levels": 10,
            "pitch": 20.0,
            "plate": "96 well flat (360 uL)",
            "lid": False,
        },
        "10 x lidded 96-well": {
            "levels": 10,
            "pitch": 25.0,
            "plate": "96 well flat (360 uL)",
            "lid": True,
        },
        "6 x deep-well": {
            "levels": 6,
            "pitch": 48.0,
            "plate": "96 deep well (2 mL, V)",
            "lid": False,
        },
    },
)
class PlateHotel(LabPart):
    """Plate hotel: two 3 mm aluminium side walls with a 6 x 2 mm shelf
    ledge per level at ``pitch``, a back stop, base and roof. Each level is
    an ``SBSSeat("hotel")`` (``level_1`` at the bottom) sized for the SLAS
    plate + 1.2 mm.

    Check: a ``plate`` (+ ``lid``) with the gripper ``clearance`` must fit
    under the next shelf.

    Estimated: frame sizes, ledge size, default gripper clearance.

    Args:
        levels: number of shelves.
        pitch: shelf pitch (mm); 0 = the smallest pitch the plate stack fits.
        plate: plate configuration stored in the hotel (for the check).
        lid: plates carry lids.
        clearance: free height a plate gripper needs above the stack (mm).
    """

    def __init__(
        self,
        levels: Num(min=1, max=40, step=1, unit=None, integer=True) = 10,
        pitch: Num(min=0, max=80, step=0.5) = 0.0,
        plate: OneOf[PLATES] = "96 well flat (360 uL)",
        lid: bool = False,
        clearance: Num(min=0, max=20, step=0.5) = 3.0,
    ):
        n = int(check_range(levels, 1, 40, "levels", "PlateHotel"))
        lookup(PLATES, plate, "plate", "PlateHotel")
        self.clearance = check_range(clearance, 0, 20, "clearance", "PlateHotel")
        p = check_range(pitch, 0, 80, "pitch", "PlateHotel")
        if p == 0:  # automatic: the stack + gripper clearance + ledge, to 0.5 mm
            p = (
                math.ceil((stack_height(plate, bool(lid)) + self.clearance + 2.0) * 2.0)
                / 2.0
            )
        elif p < 10:
            raise OutOfRange(f"PlateHotel: pitch {p:g} mm is under 10 mm")
        self._setup(
            standard="plate hotel (Estimated)",
            material="aluminium 6061",
            estimated=["frame", "ledges"],
        )
        wall, ledge_w, ledge_t, base_t = 3.0, 6.0, 2.0, 6.0
        inner_l = SLAS["length"] + 1.2
        depth = SLAS["width"] + 10.0
        H = base_t + n * p + 6.0
        x_in = inner_l / 2.0
        vol = 0.0
        for sx in (-1, 1):  # side walls
            g.extrude(
                self,
                g.rect(wall, depth, sx * (x_in + wall / 2.0), 0.0),
                base_t,
                H - 6.0,
            )
            vol += wall * depth * (H - 12.0)
        g.extrude(self, g.rect(inner_l + 2 * wall, depth), 0.0, base_t)  # base
        g.extrude(self, g.rect(inner_l + 2 * wall, depth), H - 6.0, H)  # roof
        vol += 2 * (inner_l + 2 * wall) * depth * 6.0
        g.extrude(
            self, g.rect(inner_l, wall, 0.0, depth / 2.0 - wall / 2.0), base_t, H - 6.0
        )  # back stop
        vol += inner_l * wall * (H - 12.0)
        for sx in (-1, 1):  # ledges, one per level (level 1 on the base)
            seed = g.extrude(
                self,
                g.rect(ledge_w, depth - wall, sx * (x_in - ledge_w / 2.0), -wall / 2.0),
                base_t,
                base_t + ledge_t,
                add=False,
            )
            if n > 1:
                self.add_operation(LinearPattern(seed, Point3D(0.0, 0.0, 1.0), n, p))
            else:
                self.add_operation(seed)
            vol += n * ledge_w * (depth - wall) * ledge_t
        self.solid_volume = vol
        self.levels, self.pitch, self.plate, self.lid, self.height = (
            n,
            p,
            plate,
            bool(lid),
            H,
        )
        self.ledge_t, self.base_t = ledge_t, base_t
        for k in range(n):
            z = base_t + ledge_t + k * p
            name = f"level_{k + 1}"
            self._anchor(name, (0.0, -wall / 2.0, z), (0, 0, 1), (1, 0, 0))
            self.add_interface(
                SBSSeat(kind="hotel", length=inner_l, width=depth - wall),
                name,
                group="levels",
            )
        self.paint(COLORS["aluminium"])

    def free_height(self) -> float:
        """Height between a shelf top and the next shelf's underside (mm)."""
        return self.pitch - self.ledge_t

    def __checks__(self):
        need = stack_height(self.plate, self.lid) + self.clearance
        free = self.free_height()
        what = f"{self.plate}{' + lid' if self.lid else ''}"
        delta = {
            "stack_height": round(need - self.clearance, 2),
            "clearance": self.clearance,
            "free_height": round(free, 2),
        }
        if need - self.clearance > free:
            return [
                issue(
                    "error",
                    "labware.hotel_pitch",
                    f"{what} ({need - self.clearance:.2f} mm) does not fit {free:.2f} mm between shelves",
                    delta=delta,
                    fix=f"use a pitch >= {need + self.ledge_t:.1f} mm",
                )
            ]
        if need > free:
            return [
                issue(
                    "warning",
                    "labware.hotel_gripper",
                    f"{what} leaves {free - (need - self.clearance):.2f} mm above it; the gripper needs {self.clearance:g} mm",
                    delta=delta,
                    fix=f"use a pitch >= {need + self.ledge_t:.1f} mm",
                )
            ]
        return []
