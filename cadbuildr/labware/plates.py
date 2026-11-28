"""ANSI/SLAS microplates (6 to 1536 wells, flat / U / V, round / square,
deep-well) and plate lids.

Plate frame: origin at the footprint centre on datum A (the resting plane),
+X along the columns (1 at -X), +Y towards row A (the SLAS "top" edge), +Z up.
"""

from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple

from cadbuildr.foundation import Assembly
from cadbuildr.foundation.checks import issue
from cadbuildr.foundation.library import Num, OneOf, assembly, part

from . import _geom as g
from ._base import COLORS, LabPart
from .errors import FitError, OutOfRange, UnsupportedWellShape, check_range, lookup
from .interfaces import PlateLidSkirt, PlateTop, SBSFootprint
from .tables import FLANGES, FORMATS, PLATES, SLAS, WELL_POSITION_TOL

__all__ = [
    "FLANGE_WIDTH",
    "Microplate",
    "PlateLid",
    "PlateWithLid",
    "row_name",
    "well_center",
    "well_name",
    "well_positions",
    "well_volume_ul",
]

FORMAT_KEYS = [6, 12, 24, 48, 96, 384, 1536]
SECTIONS = ["round", "square"]
BOTTOMS = ["flat", "U", "V"]

#: Flange width at its top (SLAS 3: >= 1.27 mm) and the plate's skirt wall.
FLANGE_WIDTH = 1.5
SKIRT_WALL = 1.2
DECK = 1.0  # top deck thickness
WELL_WALL = 0.8  # wall of a free-standing round well
MIN_WEB = 0.3  # thinnest web between two wells
V_ANGLE = 90.0  # included angle of a V (conical / pyramidal) well bottom
NOTCH = 4.0  # A1 corner-notch leg (SLAS 3: optional, never on the flange)


# --------------------------------------------------------------------------- #
# well positions (ANSI SLAS 4-2004)
# --------------------------------------------------------------------------- #


def row_name(r: int) -> str:
    """0 -> A, 25 -> Z, 26 -> AA ... (1536-well plates run to AF)."""
    return chr(65 + r) if r < 26 else "A" + chr(65 + r - 26)


def well_name(r: int, c: int) -> str:
    return f"{row_name(r)}{c + 1}"


def _parse(name: str) -> Tuple[int, int]:
    letters = "".join(ch for ch in name if ch.isalpha()).upper()
    digits = "".join(ch for ch in name if ch.isdigit())
    if not letters or not digits:
        raise OutOfRange(f"well name {name!r} is not like 'A1' / 'AF48'")
    r = ord(letters[-1]) - 65 + (26 if len(letters) == 2 else 0)
    return r, int(digits) - 1


def well_center(fmt: int, name: str, frame: str = "plate") -> Tuple[float, float]:
    """Centre of well ``name`` of a ``fmt``-well plate.

    ``frame="slas"``: (distance from the left outside edge, distance from
    the top outside edge), as ANSI SLAS 4-2004 states them;
    ``frame="plate"``: (x, y) in the plate frame (origin at the footprint
    centre, row A towards +Y)."""
    f = lookup(FORMATS, int(fmt), "well format", "well_center")
    r, c = _parse(name)
    if not (0 <= r < f["rows"] and 0 <= c < f["cols"]):
        raise OutOfRange(
            f"well {name} is not on a {fmt}-well plate ({f['rows']} x {f['cols']})"
        )
    sx = f["x0"] + c * f["pitch"]
    sy = f["y0"] + r * f["pitch"]
    if frame == "slas":
        return (sx, sy)
    return (sx - SLAS["length"] / 2.0, SLAS["width"] / 2.0 - sy)


def well_positions(fmt: int, frame: str = "slas") -> Dict[str, Tuple[float, float]]:
    """Every well centre of a ``fmt``-well plate by name (see :func:`well_center`)."""
    f = lookup(FORMATS, int(fmt), "well format", "well_positions")
    return {
        well_name(r, c): well_center(fmt, well_name(r, c), frame)
        for r in range(int(f["rows"]))
        for c in range(int(f["cols"]))
    }


def well_volume_ul(
    section: str, bottom: str, size: float, depth: float, angle: float = V_ANGLE
) -> float:
    """Geometric well volume (µL = mm3) to the well top: round (``size`` =
    diameter) or square (``size`` = side), flat / U (hemispherical) / V
    (cone or pyramid of ``angle`` included)."""
    s, h = float(size), float(depth)
    half = math.tan(math.radians(angle) / 2.0)
    if section == "round":
        r = s / 2.0
        if bottom == "flat":
            return g.cyl(r, h)
        if bottom == "U":
            return g.cyl(r, h - r) + 2.0 / 3.0 * math.pi * r**3
        hp = r / half
        return g.cyl(r, h - hp) + math.pi * r * r * hp / 3.0
    if bottom == "flat":
        return s * s * h
    if bottom == "V":
        hp = (s / 2.0) / half
        return s * s * (h - hp) + s * s * hp / 3.0
    raise UnsupportedWellShape(
        "square wells take a flat or V (pyramidal) bottom; U is round only"
    )


def _bottom_depth(
    section: str, bottom: str, size: float, angle: float = V_ANGLE
) -> float:
    """Height of the curved / pointed bottom (0 for flat)."""
    half = math.tan(math.radians(angle) / 2.0)
    if bottom == "flat":
        return 0.0
    if bottom == "U":
        return size / 2.0
    return (size / 2.0) / half


# --------------------------------------------------------------------------- #
# outlines
# --------------------------------------------------------------------------- #


def notched_rect(w: float, h: float, r: float, notch: float = 0.0) -> List:
    """Rounded rectangle centred on the origin with the top-left (A1) corner
    cut by a 45 degree chamfer of leg ``notch`` instead of the radius."""
    loop = g.rounded_rect(w, h, r)
    if notch <= 0:
        return loop
    x0, y1 = -w / 2.0, h / 2.0
    # replace the top-left arc (between (x0+r, y1) and (x0, y1-r))
    out = []
    i = 0
    while i < len(loop):
        v = loop[i]
        if (
            not isinstance(v[0], str)
            and abs(v[0] - (x0 + r)) < 1e-9
            and abs(v[1] - y1) < 1e-9
            and r > 0
        ):
            out.append((x0 + notch, y1))
            out.append((x0, y1 - notch))
            i += 2  # skip the arc that follows
            continue
        out.append(v)
        i += 1
    return out


# --------------------------------------------------------------------------- #
# microplate
# --------------------------------------------------------------------------- #


def _preset(name: str) -> Dict:
    p = PLATES[name]
    return {
        "format": p["format"],
        "section": p["section"],
        "bottom": p["bottom"],
        "well": p["well"],
        "depth": p["depth"],
        "height": p["height"],
    }


@part(
    category="Labware/Microplates",
    name="Microplate (ANSI/SLAS)",
    standard="ANSI SLAS 1-2004 / 2-2004 / 3-2004 / 4-2004",
    configurations={k: _preset(k) for k in PLATES},
)
class Microplate(LabPart):
    """ANSI/SLAS microplate: the 127.76 x 85.48 mm footprint with 3.18 mm
    corner radii (SLAS 1), a bottom outside flange of the SLAS 3 height,
    the well grid at the SLAS 4 pitch and A1 offsets (96: 9 mm, A1 14.38 /
    11.24 mm; 384: 4.5 mm, 12.13 / 8.99; 1536: 2.25 mm, 11.005 / 7.865),
    an A1 corner notch on the body (never on the flange) and real hollow
    wells (flat, U or V bottom; round or square).

    Built as a moulded plate: a hollow skirt (flange) and body, a top deck,
    free-standing round well tubes (6 - 96 round) or a solid well block
    (square or tightly packed wells), wells cut to the requested depth.

    Sources: ANSI SLAS 1/2/3/4-2004 (R2012) (slas.org); 6 / 12 / 24 / 48
    well layouts and the named well sizes: Corning Costar / NEST datasheet
    values as published in the Opentrons labware definitions.

    Estimated: skirt wall 1.2 mm, flange width 1.5 mm (SLAS: >= 1.27), top
    deck 1.0 mm, well wall 0.8 mm, well-bottom thickness, V-bottom 90 deg
    included angle, 1536-well and round deep-well sizes, A1 notch 4 mm.

    Args:
        format: number of wells (6, 12, 24, 48, 96, 384, 1536).
        section: ``round`` or ``square`` wells.
        bottom: ``flat``, ``U`` (round only) or ``V``.
        well: well diameter (round) or side (square), mm.
        depth: well depth from the plate top, mm.
        height: plate height (datum A to the top-stacking surface), mm.
        flange: SLAS 3 bottom flange: ``short`` 2.41, ``medium`` 6.10, ``tall`` 7.62 mm.
        working_volume: volume you plan to fill each well with (µL); 0 = not checked.
    """

    def __init__(
        self,
        format: OneOf[FORMAT_KEYS] = 96,
        section: OneOf[SECTIONS] = "round",
        bottom: OneOf[BOTTOMS] = "flat",
        well: Num(min=1.0, max=40.0, step=0.01) = 6.86,
        depth: Num(min=2.0, max=45.0, step=0.01) = 10.67,
        height: Num(min=8.0, max=50.0, step=0.01) = 14.35,
        flange: OneOf[FLANGES] = "short",
        working_volume: Num(min=0, max=20000, step=1, unit="uL") = 0,
    ):
        fmt = int(format)
        f = lookup(FORMATS, fmt, "format", "Microplate")
        lookup({k: k for k in SECTIONS}, section, "well section", "Microplate")
        lookup({k: k for k in BOTTOMS}, bottom, "well bottom", "Microplate")
        hf = lookup(FLANGES, flange, "flange", "Microplate")
        size = check_range(well, 1.0, 40.0, "well", "Microplate")
        depth = check_range(depth, 2.0, 45.0, "depth", "Microplate")
        H = check_range(height, 8.0, 50.0, "height", "Microplate")
        self.working_volume = check_range(
            working_volume, 0, 20000, "working_volume", "Microplate"
        )
        if section == "square" and bottom == "U":
            raise UnsupportedWellShape(
                "Microplate: square wells take a flat or V bottom; U is round only"
            )
        p = float(f["pitch"])
        if size > p - MIN_WEB:
            raise FitError(
                f"Microplate: a {size:g} mm well does not fit the {p:g} mm pitch of a {fmt}-well plate "
                f"(max {p - MIN_WEB:.2f} mm)"
            )
        if hf > H - 3.0:
            raise OutOfRange(
                f"Microplate: a {flange} flange ({hf} mm) needs a plate taller than {hf + 3:g} mm"
            )
        floor = 1.0  # well-bottom thickness
        zb = H - depth
        hb = _bottom_depth(section, bottom, size)
        if bottom != "flat" and depth < hb + 0.5:
            raise OutOfRange(
                f"Microplate: a {depth:g} mm deep {bottom} well of {size:g} mm needs depth > {hb + 0.5:.2f} mm"
            )
        low = zb - floor * (math.sqrt(2.0) if bottom == "V" else 1.0)
        if low < 0.5:
            raise OutOfRange(
                f"Microplate: {depth:g} mm deep wells leave {low:.2f} mm under the well bottom of a "
                f"{H:g} mm plate; use a taller plate or shallower wells"
            )
        self._setup(
            standard="ANSI SLAS 1-2004 / 2-2004 / 3-2004 / 4-2004",
            material="polystyrene" if depth < 20 else "polypropylene",
            estimated=[
                "skirt wall",
                "deck",
                "well wall",
                "well floor",
                "V angle",
                "A1 notch",
            ],
        )
        self.format, self.rows, self.cols, self.pitch = (
            fmt,
            int(f["rows"]),
            int(f["cols"]),
            p,
        )
        self.section, self.bottom, self.well, self.depth, self.height = (
            section,
            bottom,
            size,
            depth,
            H,
        )
        self.flange, self.flange_height = flange, hf
        self.well_bottom_elevation = zb  # SLAS 6: datum A to the inside bottom
        L, W, R = SLAS["length"], SLAS["width"], SLAS["corner_radius"]
        fw, t = FLANGE_WIDTH, SKIRT_WALL
        inset = fw + t
        foot = g.rounded_rect(L, W, R)
        flange_in = g.rounded_rect(L - 2 * inset, W - 2 * inset, max(R - inset, 0.5))
        body_out = notched_rect(L - 2 * fw, W - 2 * fw, R - fw, NOTCH)
        ni = NOTCH - t * (2.0 - math.sqrt(2.0))
        body_in = notched_rect(L - 2 * inset, W - 2 * inset, max(R - inset, 0.5), ni)
        self.body_length, self.body_width = L - 2 * fw, W - 2 * fw

        # skirt + flange, body walls, top deck
        g.ring(self, foot, flange_in, 0.0, hf)
        g.ring(self, body_out, body_in, hf, H)
        zt = H - DECK
        vol = (g.loop_area(foot) - g.loop_area(flange_in)) * hf
        vol += (g.loop_area(body_out) - g.loop_area(body_in)) * (H - hf)

        n = self.rows * self.cols
        xa, ya = well_center(fmt, "A1")
        r = size / 2.0
        self.well_volume = well_volume_ul(section, bottom, size, depth)
        if section == "square":
            self.construction = "lattice"
            vol += self._square_field(body_in, bottom, size, zb, zt, H, xa, ya, floor)
            margin = p / 2.0 + (p - size) / 2.0
        elif size + 2 * WELL_WALL <= p - MIN_WEB:
            self.construction = "tubes"
            g.extrude(self, body_in, zt, H)
            vol += g.loop_area(body_in) * DECK
            ro = r + WELL_WALL
            prof = self._tube_profile(bottom, r, ro, zb, zt, floor)
            seed = g.revolve(self, prof, base=(xa, ya, 0.0), add=False)
            g.grid(self, seed, self.cols, self.rows, p, p)
            vol += n * g.profile_volume(prof)
            hole = g.revolve(
                self,
                [(0, zt - 0.01), (r, zt - 0.01), (r, H + 0.01), (0, H + 0.01)],
                base=(xa, ya, 0.0),
                cut=True,
                add=False,
            )
            g.grid(self, hole, self.cols, self.rows, p, p)
            vol -= n * g.cyl(r, DECK)
            margin = ro
        else:
            self.construction = "block"
            g.extrude(self, body_in, zt, H)
            vol += g.loop_area(body_in) * DECK
            bw = self.cols * p - MIN_WEB
            bh = self.rows * p - MIN_WEB
            cx = xa + (self.cols - 1) * p / 2.0
            cy = ya - (self.rows - 1) * p / 2.0
            zlow = zb - floor
            g.extrude(self, g.rect(bw, bh, cx, cy), zlow, zt)
            vol += bw * bh * (zt - zlow)
            self._cut_round_wells(bottom, size, zb, H, xa, ya)
            vol -= n * self.well_volume
            margin = p / 2.0
        sx, sy = well_center(fmt, "A1", "slas")
        if sx - margin < inset + 0.2 or sy - margin < inset + 0.2:
            raise FitError(
                f"Microplate: {size:g} mm wells of a {fmt}-well plate run into the skirt"
            )
        self.solid_volume = vol

        # anchors and interfaces
        self._anchor("bottom", (0, 0, 0), (0, 0, -1), (1, 0, 0))
        self.add_interface(SBSFootprint(length=L, width=W, flange=flange), "bottom")
        self._anchor("top", (0, 0, H), (0, 0, 1), (1, 0, 0))
        self.add_interface(
            PlateTop(length=self.body_length, width=self.body_width), "top"
        )
        last = well_name(self.rows - 1, self.cols - 1)
        for name in ("A1", f"A{self.cols}", f"{row_name(self.rows - 1)}1", last):
            x, y = well_center(fmt, name)
            self._anchor(f"well_{name}", (x, y, zb), (0, 0, 1), (1, 0, 0))
        self.paint(COLORS["polystyrene"])

    # -- construction ----------------------------------------------------- #
    @staticmethod
    def _tube_profile(
        bottom: str, r: float, ro: float, zb: float, zt: float, floor: float
    ):
        """(r, z) section of one free-standing well wall (outside + inside)."""
        c45 = math.sqrt(0.5)
        if bottom == "flat":
            return [
                (0.0, zb - floor),
                (ro, zb - floor),
                (ro, zt),
                (r, zt),
                (r, zb),
                (0.0, zb),
            ]
        if bottom == "U":
            zc = zb + r
            return [
                (0.0, zc - ro),
                ("arc", (ro * c45, zc - ro * c45), (ro, zc)),
                (ro, zt),
                (r, zt),
                (r, zc),
                ("arc", (r * c45, zc - r * c45), (0.0, zb)),
            ]
        # V: 90 deg cone, wall offset normal to the cone
        hp = r / math.tan(math.radians(V_ANGLE) / 2.0)
        apex_o = zb - floor * math.sqrt(2.0)
        zo = apex_o + ro / math.tan(math.radians(V_ANGLE) / 2.0)
        return [(0.0, apex_o), (ro, zo), (ro, zt), (r, zt), (r, zb + hp), (0.0, zb)]

    def _cut_round_wells(
        self, bottom: str, s: float, zb: float, H: float, xa: float, ya: float
    ) -> None:
        """Round wells cut into a solid block (wells too close for free-standing walls)."""
        p, top, r = self.pitch, H + 0.01, s / 2.0
        hp = _bottom_depth("round", bottom, s)
        c45 = math.sqrt(0.5)
        loop = {
            "flat": [(0.0, zb), (r, zb), (r, top), (0.0, top)],
            "U": [
                (0.0, zb),
                ("arc", (r * c45, zb + r - r * c45), (r, zb + r)),
                (r, top),
                (0.0, top),
            ],
            "V": [(0.0, zb), (r, zb + hp), (r, top), (0.0, top)],
        }[bottom]
        seed = g.revolve(self, loop, base=(xa, ya, 0.0), cut=True, add=False)
        g.grid(self, seed, self.cols, self.rows, p, p)

    def _square_field(
        self,
        body_in,
        bottom: str,
        s: float,
        zb: float,
        zt: float,
        H: float,
        xa: float,
        ya: float,
        floor: float,
    ) -> float:
        """Square wells as a lattice (no per-well booleans): a deck ring
        around the well field, a floor (flat) or two crossed saw-tooth prisms
        whose union leaves pyramidal (V) pockets, and the rows / columns of
        walls up to the plate top. Returns the volume added."""
        from cadbuildr.foundation import LinearPattern, Point3D

        p, nx, ny = self.pitch, self.cols, self.rows
        web = p - s
        wf, hf_ = nx * p + web, ny * p + web
        cx = xa + (nx - 1) * p / 2.0
        cy = ya - (ny - 1) * p / 2.0
        field = g.rect(wf, hf_, cx, cy)
        vol = 0.0
        # deck ring around the field
        g.ring(self, body_in, field, zt, H)
        vol += (g.loop_area(body_in) - wf * hf_) * DECK
        hp = _bottom_depth("square", bottom, s)
        zlow = zb - floor
        zw = zb + hp  # where the straight well walls start
        if bottom == "flat":
            g.extrude(self, field, zlow, zb)
            vol += wf * hf_ * (zb - zlow)
        else:

            def saw(c0: float, count: int, span: float):
                lo, hi = c0 - span / 2.0, c0 + span / 2.0
                first = c0 - (count - 1) * p / 2.0
                pts = [(lo, zlow), (hi, zlow), (hi, zw)]
                for i in range(count - 1, -1, -1):
                    c = first + i * p
                    pts += [(c + s / 2.0, zw), (c, zb), (c - s / 2.0, zw)]
                pts.append((lo, zw))
                return pts

            # grooves across X (extruded along -Y) and across Y (along +X)
            g.extrude(
                self,
                saw(cx, nx, wf),
                0.0,
                hf_,
                origin=(0.0, cy + hf_ / 2.0, 0.0),
                u=(1, 0, 0),
                v=(0, 0, 1),
            )
            g.extrude(
                self,
                saw(cy, ny, hf_),
                0.0,
                wf,
                origin=(cx - wf / 2.0, 0.0, 0.0),
                u=(0, 1, 0),
                v=(0, 0, 1),
            )
            vol += wf * hf_ * (zw - zlow) - nx * ny * s * s * hp / 3.0
        # walls: ny + 1 along X, nx + 1 along Y
        h = H - zw
        y0 = cy - hf_ / 2.0 + web / 2.0
        x0 = cx - wf / 2.0 + web / 2.0
        seed = g.extrude(self, g.rect(wf, web, cx, y0), zw, H, add=False)
        self.add_operation(LinearPattern(seed, Point3D(0.0, 1.0, 0.0), ny + 1, p))
        seed = g.extrude(self, g.rect(web, hf_, x0, cy), zw, H, add=False)
        self.add_operation(LinearPattern(seed, Point3D(1.0, 0.0, 0.0), nx + 1, p))
        vol += (
            (ny + 1) * wf * web + (nx + 1) * hf_ * web - (nx + 1) * (ny + 1) * web * web
        ) * h
        return vol

    # -- queries ---------------------------------------------------------- #
    def well_center(self, name: str, frame: str = "plate") -> Tuple[float, float]:
        """Centre of well ``name`` (see :func:`well_center`)."""
        return well_center(self.format, name, frame)

    @property
    def well_volume_ul(self) -> float:
        """Geometric volume of one well to the plate top (µL)."""
        return self.well_volume

    @property
    def position_tolerance(self) -> Optional[float]:
        """SLAS 4 positional tolerance (diameter, mm) of each well centre."""
        return WELL_POSITION_TOL.get(self.format)

    def describe(self) -> str:
        return f"{self.format}-well {self.section} {self.bottom}-bottom plate, {self.well_volume:.0f} uL wells"

    def __checks__(self):
        """Working volume against the well's geometric volume."""
        v = float(self.working_volume)
        if v <= 0:
            return []
        cap = self.well_volume
        if v > cap:
            return [
                issue(
                    "error",
                    "labware.well_volume",
                    f"{v:g} uL does not fit a {cap:.0f} uL well ({self.format}-well, {self.depth:g} mm deep)",
                    delta={"working_volume_ul": v, "well_volume_ul": round(cap, 1)},
                    fix="use a deeper / larger well format or fill less",
                )
            ]
        if v > 0.9 * cap:
            return [
                issue(
                    "warning",
                    "labware.well_fill",
                    f"{v:g} uL fills {100 * v / cap:.0f} % of a {cap:.0f} uL well: it spills when moved",
                    delta={"working_volume_ul": v, "well_volume_ul": round(cap, 1)},
                    fix="keep the working volume under 90 % of the well volume",
                )
            ]
        return []


# --------------------------------------------------------------------------- #
# lid
# --------------------------------------------------------------------------- #


@part(
    category="Labware/Microplates",
    name="Microplate lid",
    standard="Fits ANSI SLAS 1-2004 plates (lid not standardised)",
    configurations={"Standard lid": {"skirt": 6.0}, "Low-profile lid": {"skirt": 4.0}},
)
class PlateLid(LabPart):
    """Universal microplate lid: a 1.2 mm top over a 1.0 mm skirt that
    drops over the plate body (0.4 mm clearance) and stops short of the
    flange; corner radii follow the plate.

    Estimated: every dimension (lids are not covered by the SLAS standards).

    Args:
        skirt: skirt height under the top (mm).
    """

    def __init__(self, skirt: Num(min=2.0, max=12.0, step=0.1) = 6.0):
        skirt = check_range(skirt, 2.0, 12.0, "skirt", "PlateLid")
        self._setup(
            standard="SLAS-footprint lid",
            material="polystyrene",
            estimated=["all dimensions"],
        )
        top_t, wall, clear = 1.2, 1.0, 0.4
        bl, bw = SLAS["length"] - 2 * FLANGE_WIDTH, SLAS["width"] - 2 * FLANGE_WIDTH
        il, iw = bl + 2 * clear, bw + 2 * clear
        ol, ow = il + 2 * wall, iw + 2 * wall
        r_o = SLAS["corner_radius"]
        outer = g.rounded_rect(ol, ow, r_o)
        inner = g.rounded_rect(il, iw, max(r_o - wall, 0.5))
        g.ring(self, outer, inner, 0.0, skirt)
        g.extrude(self, outer, skirt, skirt + top_t)
        self.solid_volume = (
            g.loop_area(outer) - g.loop_area(inner)
        ) * skirt + g.loop_area(outer) * top_t
        self.skirt, self.height = skirt, skirt + top_t
        self.inner_length, self.inner_width = il, iw
        self._anchor("inside", (0, 0, skirt), (0, 0, -1), (1, 0, 0))
        self.add_interface(PlateLidSkirt(length=il, width=iw), "inside")
        self._anchor("top", (0, 0, skirt + top_t), (0, 0, 1), (1, 0, 0))
        self.paint(COLORS["polystyrene"])


@assembly(
    category="Labware/Microplates",
    name="Microplate with lid",
    standard="ANSI SLAS 1-4-2004 plate + lid",
    configurations={k: {"plate": k} for k in PLATES if "deep" not in k},
)
class PlateWithLid(Assembly):
    """A microplate with its lid on (``connect`` lid skirt to plate top).

    Exposed: ``bottom`` (the plate's SBS footprint).

    Args:
        plate: a named plate configuration.
        skirt: lid skirt height (mm).
    """

    def __init__(
        self,
        plate: OneOf[PLATES] = "96 well flat (360 uL)",
        skirt: Num(min=2.0, max=12.0, step=0.1) = 6.0,
    ):
        cfg = _preset(lookup(PLATES, plate, "plate", "PlateWithLid") and plate)
        self.plate = Microplate(**cfg)
        self.lid = PlateLid(skirt)
        if self.plate.height - skirt <= self.plate.flange_height:
            raise FitError(
                f"PlateWithLid: a {skirt:g} mm lid skirt reaches the {self.plate.flange_height} mm flange "
                f"of a {self.plate.height:g} mm plate"
            )
        self.ground(self.plate)
        self.connect(self.lid.interface("inside"), self.plate.interface("top"))
        self.expose(self.plate.interface("bottom"), "bottom")
