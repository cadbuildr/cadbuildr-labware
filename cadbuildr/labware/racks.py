"""Tube racks: moulded SBS-footprint racks, custom-grid racks, a
3D-printable rack generator, and loaded racks.

Rack frame: origin at the footprint centre on the bench, +Y towards row A,
+Z up. Every bore binds ``TubeBore`` (origin on the floor where the tube's
bottom rests), so tubes go in with ``connect``.
"""

from __future__ import annotations

import math
from typing import Dict, List, Tuple

from cadbuildr.foundation import Assembly
from cadbuildr.foundation.checks import issue
from cadbuildr.foundation.library import Num, OneOf, assembly, part

from . import _geom as g
from ._base import COLORS, LabPart
from .errors import FitError, OutOfRange, check_range, lookup
from .interfaces import BenchFoot, SBSFootprint, TubeBore
from .plates import row_name, well_name
from .tables import (
    CONICAL_TUBES,
    MICRO_TUBES,
    SBS_TUBE_RACKS,
    SLAS,
    TUBE_KINDS,
    tube_length,
    tube_od,
)
from .tubes import tube_for

__all__ = [
    "GridTubeRack",
    "LoadedTubeRack",
    "PrintableRack50mL",
    "PrintableTubeRack",
    "TubeRack",
    "bore_fit_issues",
]

FLOOR = 2.0
WALL = 1.5
DECK = 2.0
MIN_WEB = 1.0
TIGHT = 0.2  # diametral clearance under which a moulded / printed bore binds
LOOSE = 1.5  # diametral clearance over which a tube tilts

PRINTERS = {"FDM": "fdm", "SLA": "sla", "SLS": "sls"}
FITS = ["press", "snug", "sliding", "loose"]
BEDS = {
    "250 x 210 (Prusa MK4 class)": (250.0, 210.0),
    "220 x 220": (220.0, 220.0),
    "256 x 256 (Bambu X1 class)": (256.0, 256.0),
    "180 x 180": (180.0, 180.0),
}


def bore_fit_issues(tube: str, bore: float, owner: str = "") -> List[Dict]:
    """Tube-to-rack fit: an error when the tube cannot enter the bore, a
    warning when it binds (< 0.2 mm diametral) or tilts (> 1.5 mm)."""
    d = tube_od(tube)
    c = float(bore) - d
    delta = {"tube_od": d, "bore": round(float(bore), 3), "clearance": round(c, 3)}
    if c < 0:
        return [
            issue(
                "error",
                "labware.tube_fit",
                f"{tube} (Ø{d:g} mm) does not enter the Ø{bore:.2f} mm bore{owner}",
                delta=delta,
                fix="increase the clearance",
            )
        ]
    if c < TIGHT:
        return [
            issue(
                "warning",
                "labware.tube_tight",
                f"{tube}: {c:.2f} mm diametral clearance binds (< {TIGHT} mm){owner}",
                delta=delta,
                fix="use >= 0.2 mm clearance",
            )
        ]
    if c > LOOSE:
        return [
            issue(
                "warning",
                "labware.tube_loose",
                f"{tube}: {c:.2f} mm diametral clearance lets the tube tilt (> {LOOSE} mm){owner}",
                delta=delta,
                fix="use the rack made for this tube",
            )
        ]
    return []


def _deck_height(tube: str) -> float:
    return min(max(0.55 * tube_length(tube), 25.0), 90.0)


class _Rack(LabPart):
    """Shared moulded-rack builder: floor, walls, top deck with bores."""

    def _grid(
        self, tube, rows, cols, px, py, x_a1, y_a1, outline, wall_inset_loop, bore, ztop
    ):
        n = rows * cols
        r = bore / 2.0
        if bore > min(px if cols > 1 else 1e9, py if rows > 1 else 1e9) - MIN_WEB:
            raise FitError(
                f"{type(self).__name__}: Ø{bore:.2f} mm bores do not fit a {px:g} x {py:g} mm pitch"
            )
        g.ring(self, outline, wall_inset_loop, FLOOR, ztop - DECK)
        g.extrude(
            self, outline, 0.0, FLOOR
        )  # after the ring: refills its cut overshoot
        g.extrude(self, outline, ztop - DECK, ztop)
        seed = g.revolve(
            self,
            [
                (0, ztop - DECK - 0.01),
                (r, ztop - DECK - 0.01),
                (r, ztop + 0.01),
                (0, ztop + 0.01),
            ],
            base=(x_a1, y_a1, 0),
            cut=True,
            add=False,
        )
        if cols > 1 or rows > 1:
            from cadbuildr.foundation import LinearPattern, Point3D

            dirs = [
                d
                for d in (((1.0, 0.0, 0.0), cols, px), ((0.0, -1.0, 0.0), rows, py))
                if d[1] > 1
            ]
            kw = {}
            if len(dirs) == 2:
                kw = {
                    "direction2": Point3D(*dirs[1][0]),
                    "count2": dirs[1][1],
                    "spacing2": float(dirs[1][2]),
                }
            self.add_operation(
                LinearPattern(
                    seed, Point3D(*dirs[0][0]), dirs[0][1], float(dirs[0][2]), **kw
                )
            )
        else:
            self.add_operation(seed)
        A = g.loop_area(outline)
        self.solid_volume = (
            A * FLOOR
            + (A - g.loop_area(wall_inset_loop)) * (ztop - DECK - FLOOR)
            + (A - n * math.pi * r * r) * DECK
        )
        self.tube, self.bore, self.deck_z, self.rows, self.cols = (
            tube,
            bore,
            ztop,
            rows,
            cols,
        )
        self.positions: Dict[str, Tuple[float, float]] = {}
        for i in range(rows):
            for j in range(cols):
                name = well_name(i, j)
                x, y = x_a1 + j * px, y_a1 - i * py
                self.positions[name] = (x, y)
                self._anchor(f"pos_{name}", (x, y, FLOOR), (0, 0, 1), (1, 0, 0))
                self.add_interface(
                    TubeBore(d=bore, depth=ztop - FLOOR, kinds=[tube]),
                    f"pos_{name}",
                    group="positions",
                )

    def __checks__(self):
        return bore_fit_issues(self.tube, self.bore, f" ({type(self).__name__})")

    def describe(self) -> str:
        return f"{self.rows * self.cols}-position rack for {self.tube}"


@part(
    category="Labware/Tube racks",
    name="Tube rack (SBS footprint)",
    standard="ANSI SLAS 1-2004 footprint; layouts per tube (Opentrons tube racks where public)",
    configurations={f"{k} rack": {"tube": k} for k in SBS_TUBE_RACKS},
)
class TubeRack(_Rack):
    """Moulded tube rack on the 127.76 x 85.48 mm SLAS footprint (3.18 mm
    corners): floor, 1.5 mm walls, a 2 mm top deck at ~0.55 x tube height
    with one bore per position (tube OD + ``clearance``), positions on the
    tube's standard grid (24 x 1.5 / 2.0 mL at 19.89 x 19.28 mm, 15 x 15 mL
    at 25 mm, 6 x 50 mL at 35 mm, ...).

    Source: layouts of the Opentrons 24 / 15 / 6 tube racks; other grids Estimated.

    Estimated: wall / deck / floor thickness, deck height, other grids.

    Args:
        tube: tube kind the rack holds.
        clearance: diametral bore clearance over the tube OD (mm).
    """

    def __init__(
        self,
        tube: OneOf[SBS_TUBE_RACKS] = "1.5 mL micro",
        clearance: Num(min=-1.0, max=4.0, step=0.05) = 0.6,
    ):
        lay = lookup(SBS_TUBE_RACKS, tube, "tube", "TubeRack")
        c = check_range(clearance, -1.0, 4.0, "clearance", "TubeRack")
        self._setup(
            standard="ANSI SLAS 1-2004 footprint",
            material="polypropylene",
            estimated=["walls", "deck height", "grid"],
        )
        L, W, R = SLAS["length"], SLAS["width"], SLAS["corner_radius"]
        outline = g.rounded_rect(L, W, R)
        inner = g.rounded_rect(L - 2 * WALL, W - 2 * WALL, R - WALL)
        bore = tube_od(tube) + c
        xa, ya = lay["x0"] - L / 2.0, W / 2.0 - lay["y0"]
        lx = (lay["cols"] - 1) * lay["px"]
        ly = (lay["rows"] - 1) * lay["py"]
        if (
            xa - bore / 2 < -L / 2 + WALL
            or xa + lx + bore / 2 > L / 2 - WALL
            or ya + bore / 2 > W / 2 - WALL
            or ya - ly - bore / 2 < -W / 2 + WALL
        ):
            raise FitError(f"TubeRack: Ø{bore:.2f} mm bores run into the walls")
        self._grid(
            tube,
            int(lay["rows"]),
            int(lay["cols"]),
            lay["px"],
            lay["py"],
            xa,
            ya,
            outline,
            inner,
            bore,
            _deck_height(tube),
        )
        self.clearance = c
        self._anchor("bottom", (0, 0, 0), (0, 0, -1), (1, 0, 0))
        self.add_interface(SBSFootprint(length=L, width=W, flange="none"), "bottom")
        self.paint(COLORS["polypropylene"])


@part(
    category="Labware/Tube racks",
    name="Tube rack (custom grid)",
    standard="Custom grid; tube sizes per tube tables",
    configurations={
        "5 x 10 for 13 x 100 tubes": {
            "tube": "13 x 100 test tube",
            "rows": 5,
            "cols": 10,
            "pitch": 18.0,
        },
        "4 x 8 for 15 mL conicals": {
            "tube": "15 mL conical",
            "rows": 4,
            "cols": 8,
            "pitch": 22.0,
        },
        "8 x 10 for 1.5 mL tubes": {
            "tube": "1.5 mL micro",
            "rows": 8,
            "cols": 10,
            "pitch": 14.0,
        },
    },
)
class GridTubeRack(_Rack):
    """Moulded tube rack on a custom grid: ``rows`` x ``cols`` bores at
    ``pitch``, the footprint the grid needs plus a ``margin`` (corner
    radius 4 mm), same floor / wall / deck construction as :class:`TubeRack`.

    Estimated: wall / deck / floor thickness, deck height.

    Args:
        tube: tube kind.
        rows: rows of positions.
        cols: columns of positions.
        pitch: centre distance (mm); 0 = automatic (bore + 4 mm).
        clearance: diametral bore clearance (mm).
        margin: border around the outer bores (mm).
    """

    def __init__(
        self,
        tube: OneOf[TUBE_KINDS] = "13 x 100 test tube",
        rows: Num(min=1, max=20, step=1, unit=None, integer=True) = 5,
        cols: Num(min=1, max=20, step=1, unit=None, integer=True) = 10,
        pitch: Num(min=0, max=60, step=0.5) = 0.0,
        clearance: Num(min=-1.0, max=4.0, step=0.05) = 0.6,
        margin: Num(min=3, max=30, step=0.5) = 6.0,
    ):
        lookup(TUBE_KINDS, tube, "tube", "GridTubeRack")
        rows = int(check_range(rows, 1, 20, "rows", "GridTubeRack"))
        cols = int(check_range(cols, 1, 20, "cols", "GridTubeRack"))
        c = check_range(clearance, -1.0, 4.0, "clearance", "GridTubeRack")
        p = check_range(pitch, 0, 60, "pitch", "GridTubeRack")
        p = p or round(tube_od(tube) + c + 4.0, 1)
        m = check_range(margin, 3, 30, "margin", "GridTubeRack")
        self._setup(
            standard="custom grid rack",
            material="polypropylene",
            estimated=["walls", "deck height"],
        )
        bore = tube_od(tube) + c
        Lx = (cols - 1) * p + bore + 2 * m
        Ly = (rows - 1) * p + bore + 2 * m
        outline = g.rounded_rect(Lx, Ly, 4.0)
        inner = g.rounded_rect(Lx - 2 * WALL, Ly - 2 * WALL, 4.0 - WALL)
        xa, ya = -(cols - 1) * p / 2.0, (rows - 1) * p / 2.0
        self._grid(
            tube, rows, cols, p, p, xa, ya, outline, inner, bore, _deck_height(tube)
        )
        self.clearance, self.size = c, (Lx, Ly)
        self._anchor("bottom", (0, 0, 0), (0, 0, -1), (1, 0, 0))
        self.add_interface(BenchFoot(width=Lx, depth=Ly), "bottom")
        self.paint(COLORS["polypropylene"])


# --------------------------------------------------------------------------- #
# 3D-printable rack generator
# --------------------------------------------------------------------------- #


def _cone_of(tube: str):
    """(tip radius, cone length) of a conical tube kind, else None."""
    fam, key = TUBE_KINDS[tube]
    if fam == "conical":
        t = CONICAL_TUBES[key]
        return t["tip"] / 2.0, t["cone"]
    if fam == "micro" and MICRO_TUBES[key]["bottom"] == "conical":
        return 1.2, MICRO_TUBES[key]["cone"]
    return None


@part(
    category="Labware/Tube racks",
    name="3D-printable tube rack",
    standard="Generator; clearances from stdlib printed_clearance (FDM / SLA / SLS)",
    configurations={
        "4 x 6 for 50 mL conicals (FDM)": {
            "tube": "50 mL conical",
            "rows": 4,
            "cols": 6,
        },
        "3 x 5 for 15 mL conicals (FDM)": {
            "tube": "15 mL conical",
            "rows": 3,
            "cols": 5,
        },
        "4 x 6 for 1.5 mL tubes (FDM)": {"tube": "1.5 mL micro", "rows": 4, "cols": 6},
        "6 x 10 for 16 mm tubes (FDM)": {
            "tube": "16 x 100 test tube",
            "rows": 6,
            "cols": 10,
        },
    },
)
class PrintableTubeRack(LabPart):
    """A tube rack to 3D print: one solid block with a bore per position,
    each with a 1 mm x 45 degree lead-in and, for conical tubes, a conical
    seat that matches the tube tip, so the tube stands on its cone. Bore =
    tube OD + the stdlib printed clearance for ``fit`` and ``process``
    (FDM sliding 0.3 mm ...). ``pitch`` 0 picks OD + clearance + ``web``.

    Clearances: ``cadbuildr.stdlib.standards.printed_clearance``.

    Estimated: floor 2 mm, block height 0.4 x tube length (min 20 mm and 6 mm
    above a conical seat), corner
    radius 4 mm, bed sizes.

    Args:
        tube: tube kind.
        rows: rows of positions.
        cols: columns of positions.
        pitch: centre distance (mm); 0 = automatic.
        fit: printed fit class (``press`` / ``snug`` / ``sliding`` / ``loose``).
        process: ``FDM``, ``SLA`` or ``SLS``.
        web: wall between neighbouring bores when ``pitch`` is automatic (mm).
        height: block height (mm); 0 = automatic.
        material: ``PLA`` or ``PETG``.
        bed: printer bed checked against the footprint.
    """

    def __init__(
        self,
        tube: OneOf[TUBE_KINDS] = "50 mL conical",
        rows: Num(min=1, max=20, step=1, unit=None, integer=True) = 4,
        cols: Num(min=1, max=20, step=1, unit=None, integer=True) = 6,
        pitch: Num(min=0, max=80, step=0.5) = 0.0,
        fit: OneOf[FITS] = "sliding",
        process: OneOf[PRINTERS] = "FDM",
        web: Num(min=1.2, max=15, step=0.1) = 3.0,
        height: Num(min=0, max=150, step=0.5) = 0.0,
        material: OneOf[["PLA", "PETG"]] = "PETG",
        bed: OneOf[BEDS] = "250 x 210 (Prusa MK4 class)",
    ):
        from cadbuildr.stdlib.standards import printed_clearance

        lookup(TUBE_KINDS, tube, "tube", "PrintableTubeRack")
        lookup({k: k for k in FITS}, fit, "fit", "PrintableTubeRack")
        proc = lookup(PRINTERS, process, "process", "PrintableTubeRack")
        self.bed_size = lookup(BEDS, bed, "bed", "PrintableTubeRack")
        lookup({"PLA": 1, "PETG": 1}, material, "material", "PrintableTubeRack")
        rows = int(check_range(rows, 1, 20, "rows", "PrintableTubeRack"))
        cols = int(check_range(cols, 1, 20, "cols", "PrintableTubeRack"))
        web = check_range(web, 1.2, 15, "web", "PrintableTubeRack")
        self._setup(
            standard="printable rack generator",
            material=material,
            estimated=["floor", "block height", "corner radius"],
        )
        c = printed_clearance(fit, proc)
        od = tube_od(tube)
        bore = od + c
        p = check_range(pitch, 0, 80, "pitch", "PrintableTubeRack") or round(
            bore + web, 1
        )
        if bore > p - 1.2:
            raise FitError(
                f"PrintableTubeRack: Ø{bore:.2f} mm bores at {p:g} mm pitch leave less than a 1.2 mm wall"
            )
        cone = _cone_of(tube)
        seat = cone[1] + FLOOR if cone is not None else 0.0
        h = check_range(height, 0, 150, "height", "PrintableTubeRack") or round(
            max(20.0, 0.4 * tube_length(tube), seat + 6.0), 1
        )
        if h < FLOOR + 5.0 or h < seat + 3.0:
            raise OutOfRange(
                f"PrintableTubeRack: a {h:g} mm block is too low for the {tube} seat"
            )
        margin = max(web, 4.0)
        Lx = (cols - 1) * p + bore + 2 * margin
        Ly = (rows - 1) * p + bore + 2 * margin
        outline = g.rounded_rect(Lx, Ly, 4.0)
        g.extrude(self, outline, 0.0, h)
        R, ch = bore / 2.0, 1.0
        if cone is not None:
            rt, lc = cone
            cut = [
                (0.0, FLOOR),
                (rt + c / 2.0, FLOOR),
                (R, FLOOR + lc),
                (R, h - ch),
                (R + ch, h),
            ]
        else:
            cut = [(0.0, FLOOR), (R, FLOOR), (R, h - ch), (R + ch, h)]
        draw = cut + [(R + ch, h + 0.5), (0.0, h + 0.5)]
        xa, ya = -(cols - 1) * p / 2.0, (rows - 1) * p / 2.0
        seed = g.revolve(self, draw, base=(xa, ya, 0.0), cut=True, add=False)
        g.grid(self, seed, cols, rows, p, p)
        self.solid_volume = g.loop_area(
            outline
        ) * h - rows * cols * g.revolved_polygon_volume(cut + [(0.0, h)])
        self.tube, self.bore, self.pitch, self.height, self.clearance = (
            tube,
            bore,
            p,
            h,
            c,
        )
        self.fit, self.process, self.rows, self.cols, self.size = (
            fit,
            process,
            rows,
            cols,
            (Lx, Ly),
        )
        self.positions: Dict[str, Tuple[float, float]] = {}
        for i in range(rows):
            for j in range(cols):
                name = f"{row_name(i)}{j + 1}"
                x, y = xa + j * p, ya - i * p
                self.positions[name] = (x, y)
                self._anchor(f"pos_{name}", (x, y, FLOOR), (0, 0, 1), (1, 0, 0))
                self.add_interface(
                    TubeBore(d=bore, depth=h - FLOOR, kinds=[tube]),
                    f"pos_{name}",
                    group="positions",
                )
        self._anchor("bottom", (0, 0, 0), (0, 0, -1), (1, 0, 0))
        self.add_interface(BenchFoot(width=Lx, depth=Ly), "bottom")
        self.paint(COLORS["printed"])

    def describe(self) -> str:
        return f"printable {self.rows} x {self.cols} rack for {self.tube} ({self.fit}, {self.process})"

    def __checks__(self):
        out = bore_fit_issues(self.tube, self.bore, " (PrintableTubeRack)")
        bx, by = self.bed_size
        Lx, Ly = self.size
        if not ((Lx <= bx and Ly <= by) or (Lx <= by and Ly <= bx)):
            out.append(
                issue(
                    "warning",
                    "labware.bed_fit",
                    f"{Lx:.0f} x {Ly:.0f} mm rack does not fit the {bx:g} x {by:g} mm bed",
                    delta={"footprint": [round(Lx, 1), round(Ly, 1)], "bed": [bx, by]},
                    fix="print fewer positions per rack or use a smaller pitch",
                )
            )
        return out


# --------------------------------------------------------------------------- #
# loaded racks
# --------------------------------------------------------------------------- #


@assembly(
    category="Labware/Tube racks",
    name="Loaded tube rack",
    standard="SBS tube rack + tubes",
    configurations={
        f"{k} rack, full": {"tube": k}
        for k in ("1.5 mL micro", "15 mL conical", "50 mL conical")
    },
)
class LoadedTubeRack(Assembly):
    """A :class:`TubeRack` with ``count`` tubes standing in it (row by
    row), each placed by ``connect`` (tube base in a rack bore).

    Exposed: ``bottom`` (the SBS footprint).

    Args:
        tube: tube kind.
        count: tubes loaded (0 = every position).
    """

    def __init__(
        self,
        tube: OneOf[SBS_TUBE_RACKS] = "1.5 mL micro",
        count: Num(min=0, max=48, step=1, unit=None, integer=True) = 0,
    ):
        self.rack = TubeRack(tube)
        names = list(self.rack.positions)
        n = int(check_range(count, 0, 48, "count", "LoadedTubeRack")) or len(names)
        if n > len(names):
            raise OutOfRange(
                f"LoadedTubeRack: {n} tubes do not fit {len(names)} positions"
            )
        self.ground(self.rack)
        self.tubes = []
        for name in names[:n]:
            t = tube_for(
                tube.replace(" self-standing conical", " self-standing conical")
            )
            self.connect(t.interface("base"), self.rack.interface(f"pos_{name}"))
            self.tubes.append(t)
        self.expose(self.rack.interface("bottom"), "bottom")


@assembly(
    category="Labware/Demos",
    name="Printable 4 x 6 rack with 50 mL tubes",
    standard="Printable rack generator + 50 mL conical tubes",
    configurations={"24 x 50 mL, PETG FDM": {"fit": "sliding", "count": 24}},
)
class PrintableRack50mL(Assembly):
    """Demo: the 3D-printable 4 x 6 rack for 50 mL conical tubes (FDM,
    PETG, sliding fit), loaded with ``count`` tubes standing on their cones.

    Exposed: ``bottom``.

    Args:
        fit: printed fit class.
        count: tubes loaded (0-24).
    """

    def __init__(
        self,
        fit: OneOf[FITS] = "sliding",
        count: Num(min=0, max=24, step=1, unit=None, integer=True) = 24,
    ):
        self.rack = PrintableTubeRack("50 mL conical", 4, 6, fit=fit)
        n = int(check_range(count, 0, 24, "count", "PrintableRack50mL"))
        self.ground(self.rack)
        self.tubes = []
        for name in list(self.rack.positions)[:n]:
            t = tube_for("50 mL conical")
            self.connect(t.interface("base"), self.rack.interface(f"pos_{name}"))
            self.tubes.append(t)
        self.expose(self.rack.interface("bottom"), "bottom")
