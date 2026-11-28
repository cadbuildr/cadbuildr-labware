"""Bench hardware: retort stand (cast base, Ø12.7 mm support rod, boss head
with thumbscrews) and lab-jack envelopes.

Frame: origin on the bench, +Z up.
"""

from __future__ import annotations

import math

from cadbuildr.foundation import Assembly
from cadbuildr.foundation.interfaces import ScrewHead, ScrewHole
from cadbuildr.foundation.library import Num, OneOf, assembly, part

from . import _geom as g
from ._base import COLORS, Envelope, LabPart
from .errors import OutOfRange, check_range, lookup
from .interfaces import BenchFoot, BenchTop, RodBoss, RodFoot, RodSocket, StandRod
from .tables import LAB_JACKS, RETORT_STANDS

__all__ = [
    "BossHead",
    "LabJackEnvelope",
    "RetortStand",
    "RetortStandBase",
    "ROD_D",
    "SupportRod",
    "ThumbScrew",
    "tap_into_bore_volume",
]

ROD_D = 12.7  # 1/2" support rod
ROD_THREAD = "M10"
BOSS_BORE = 13.5


def _thread(name: str):
    from cadbuildr.stdlib.standards import thread

    return thread(name)


def tap_into_bore_volume(
    r_tap: float, r_bore: float, length: float, n: int = 400
) -> float:
    """Material a drill of radius ``r_tap`` removes going ``length`` from a
    face to the axis of a perpendicular bore of radius ``r_bore``
    (``r_tap < r_bore``): pi r^2 L minus what lies inside the bore."""
    n += n % 2
    h = 2 * r_tap / n

    def f(v: float) -> float:
        return (
            2.0
            * math.sqrt(max(r_tap * r_tap - v * v, 0.0))
            * math.sqrt(max(r_bore * r_bore - v * v, 0.0))
        )

    inside = (
        (
            f(-r_tap)
            + f(r_tap)
            + sum((4 if i % 2 else 2) * f(-r_tap + i * h) for i in range(1, n))
        )
        * h
        / 3.0
    )
    return math.pi * r_tap * r_tap * length - inside


@part(
    category="Labware/Hardware",
    name="Retort stand base",
    standard="Cast-iron retort stand base, M10 rod socket (Estimated sizes)",
    configurations={f"{k} base": {"size": k} for k in RETORT_STANDS},
)
class RetortStandBase(LabPart):
    """Cast-iron base plate of a retort stand: rounded rectangle with a
    raised boss near one end tapped M10 for the support rod (tap drill from
    stdlib ISO 2306 data; thread cosmetic).

    Estimated: plate sizes, boss Ø30 x 15 mm, corner radius 10 mm.

    Args:
        size: ``small``, ``standard`` or ``large``.
    """

    def __init__(self, size: OneOf[RETORT_STANDS] = "standard"):
        s = lookup(RETORT_STANDS, size, "size", "RetortStandBase")
        self._setup(
            standard="retort stand base (Estimated)",
            material="cast iron",
            estimated=["plate size", "boss"],
        )
        w, d, t = s["w"], s["d"], s["t"]
        outline = g.rounded_rect(w, d, 10.0)
        g.extrude(self, outline, 0.0, t)
        vol = g.loop_area(outline) * t
        bx = -w / 2.0 + 30.0
        hb = 15.0
        boss = [
            (0.0, t),
            (15.0, t),
            (15.0, t + hb - 1.0),
            (14.0, t + hb),
            (0.0, t + hb),
        ]
        g.revolve(self, boss, base=(bx, 0, 0))
        vol += g.profile_volume(boss)
        th = _thread(ROD_THREAD)
        r = th.tap_drill / 2.0
        depth = hb + t - 3.0
        tip = r / math.tan(math.radians(59.0))
        z_top = t + hb
        hole = [
            (0.0, z_top + 0.5),
            (r + 0.5, z_top + 0.5),
            (r + 0.5, z_top),
            (r, z_top - 0.5),
            (r, z_top - depth),
            (0.0, z_top - depth - tip),
        ]
        g.revolve(self, hole, base=(bx, 0, 0), cut=True)
        vol -= (
            g.frustum(r + 0.5, r, 0.5)
            + g.cyl(r, depth - 0.5)
            + math.pi * r * r * tip / 3.0
        )
        self.solid_volume = vol
        self.size, self.socket_xy = size, (bx, 0.0)
        self.thread = {
            "designation": ROD_THREAD,
            "major": th.major,
            "tap_drill": th.tap_drill,
            "cosmetic": True,
            "depth": depth,
        }
        self._anchor("base", (0, 0, 0), (0, 0, -1), (1, 0, 0))
        self.add_interface(BenchFoot(width=w, depth=d), "base")
        self._anchor("socket", (bx, 0, z_top), (0, 0, 1), (1, 0, 0))
        self.add_interface(RodSocket(d=ROD_D, thread=ROD_THREAD), "socket")
        self.paint(COLORS["cast iron"])


@part(
    category="Labware/Hardware",
    name="Support rod",
    standard='Ø12.7 mm (1/2") stainless support rod with M10 stud',
    configurations={f"{int(L)} mm rod": {"length": L} for L in (500.0, 750.0, 1000.0)},
)
class SupportRod(LabPart):
    """Retort-stand support rod: Ø12.7 mm stainless, 1 mm end chamfer, M10
    stud (drawn at the 10 mm major diameter, thread cosmetic) screwed into
    the base. Origin at the shoulder; the stud runs down from it.

    Estimated: stud length 12 mm.

    Args:
        length: rod length above the shoulder (mm).
    """

    def __init__(self, length: Num(min=200, max=1500, step=10) = 750.0):
        L = check_range(length, 200, 1500, "length", "SupportRod")
        self._setup(
            standard="Ø12.7 mm support rod",
            material="stainless 304",
            estimated=["stud length"],
        )
        r, c, stud = ROD_D / 2.0, 1.0, 12.0
        rs = _thread(ROD_THREAD).major / 2.0
        prof = [
            (0.0, -stud),
            (rs - 0.5, -stud),
            (rs, -stud + 0.5),
            (rs, 0.0),
            (r - c * 0.5, 0.0),
            (r, 0.5 * c),
            (r, L - c),
            (r - c, L),
            (0.0, L),
        ]
        g.revolve(self, prof)
        self.solid_volume = g.profile_volume(prof)
        self.length, self.d = L, ROD_D
        self._anchor("foot", (0, 0, 0), (0, 0, -1), (1, 0, 0))
        self.add_interface(RodFoot(d=ROD_D, thread=ROD_THREAD), "foot")
        self._anchor("axis", (0, 0, 0), (0, 0, 1), (1, 0, 0))
        self.add_interface(StandRod(d=ROD_D, length=L), "axis")
        self.paint(COLORS["steel"])


@part(
    category="Labware/Hardware",
    name="Thumbscrew",
    standard="Knurled-head thumbscrew (ISO 261 thread, cosmetic)",
    configurations={
        "M8 x 16": {"size": "M8", "length": 16.0},
        "M6 x 12": {"size": "M6", "length": 12.0},
    },
)
class ThumbScrew(LabPart):
    """Thumbscrew for a boss head: a Ø2.0d x 0.9d head with chamfered edges
    and a shank at the thread major diameter (thread cosmetic, stdlib
    ISO 261 data).

    Estimated: head size.

    Args:
        size: metric thread.
        length: shank length (mm).
    """

    def __init__(
        self,
        size: OneOf[["M5", "M6", "M8", "M10"]] = "M8",
        length: Num(min=6, max=60, step=1) = 16.0,
    ):
        th = _thread(
            lookup(
                {k: k for k in ("M5", "M6", "M8", "M10")}, size, "size", "ThumbScrew"
            )
        )
        L = check_range(length, 6, 60, "length", "ThumbScrew")
        self._setup(
            standard="thumbscrew, ISO 261 thread", material="steel", estimated=["head"]
        )
        d = th.major
        R, hh, c = d, 0.9 * d, 0.8
        prof = [
            (0.0, 0.0),
            (d / 2.0 - 0.4, 0.0),
            (d / 2.0, 0.4),
            (d / 2.0, L),
            (R - c, L),
            (R, L + c),
            (R, L + hh - c),
            (R - c, L + hh),
            (0.0, L + hh),
        ]
        g.revolve(self, prof)
        self.solid_volume = g.profile_volume(prof)
        self.size, self.length = size, L
        self._anchor("head_seat", (0, 0, L), (0, 0, -1), (1, 0, 0))
        self.add_interface(ScrewHead(size=size, length=L), "head_seat")
        self.paint(COLORS["steel"])


@part(
    category="Labware/Hardware",
    name="Boss head (double clamp)",
    standard="Retort-stand boss head for Ø12.7 mm rods, M8 thumbscrews (Estimated)",
    configurations={"Boss head 13.5 mm": {}},
)
class BossHead(LabPart):
    """Boss head (double clamp holder): a block with two crossed,
    non-intersecting Ø13.5 mm bores -- vertical for the stand rod, horizontal
    for a clamp shank -- each locked by an M8 thumbscrew tapped in from the
    side (tap drill from stdlib).

    Estimated: block 40 x 34 x 46 mm, bore positions.
    """

    def __init__(self):
        self._setup(
            standard="boss head (Estimated)",
            material="aluminium 6061",
            estimated=["block", "bore positions"],
        )
        bx, by, bz = 40.0, 34.0, 46.0
        g.extrude(self, g.rounded_rect(bx, by, 3.0), 0.0, bz)
        vol = g.rounded_rect_area(bx, by, 3.0) * bz
        rb = BOSS_BORE / 2.0
        ya, yb = -7.5, 7.5  # bores 15 mm apart: they clear each other (13.5 mm)
        zb = bz - 12.0
        g.revolve(
            self,
            [(0.0, -0.5), (rb, -0.5), (rb, bz + 0.5), (0.0, bz + 0.5)],
            base=(0.0, ya, 0.0),
            cut=True,
        )
        vol -= g.cyl(rb, bz)
        g.revolve(
            self,
            [
                (0.0, -bx / 2 - 0.5),
                (rb, -bx / 2 - 0.5),
                (rb, bx / 2 + 0.5),
                (0.0, bx / 2 + 0.5),
            ],
            base=(0.0, yb, zb),
            axis=(1, 0, 0),
            cut=True,
        )
        vol -= g.cyl(rb, bx)
        th = _thread("M8")
        rt = th.tap_drill / 2.0
        # thumbscrew A: from the -Y face into the vertical bore at z = 12
        la = by / 2.0 + ya
        g.revolve(
            self,
            [(0.0, 0.0), (rt, 0.0), (rt, la + 0.01), (0.0, la + 0.01)],
            base=(0.0, -by / 2.0, 12.0),
            axis=(0, 1, 0),
            cut=True,
        )
        vol -= tap_into_bore_volume(rt, rb, la)
        # thumbscrew B: from the +Y face into the horizontal bore
        lb = by / 2.0 - yb
        g.revolve(
            self,
            [(0.0, 0.0), (rt, 0.0), (rt, lb + 0.01), (0.0, lb + 0.01)],
            base=(0.0, by / 2.0, zb),
            axis=(0, -1, 0),
            cut=True,
        )
        vol -= tap_into_bore_volume(rt, rb, lb)
        self.solid_volume = vol
        self.height = bz
        self._anchor("rod_bore", (0.0, ya, 0.0), (0, 0, 1), (1, 0, 0))
        self.add_interface(RodBoss(d=BOSS_BORE, height=bz), "rod_bore")
        self._anchor("clamp_bore", (-bx / 2.0, yb, zb), (1, 0, 0), (0, 1, 0))
        self.add_interface(RodBoss(d=BOSS_BORE, height=bx), "clamp_bore")
        self._anchor("screw_a", (0.0, -by / 2.0, 12.0), (0, -1, 0), (1, 0, 0))
        self.add_interface(ScrewHole(size="M8", depth=la + rb, thread=True), "screw_a")
        self._anchor("screw_b", (0.0, by / 2.0, zb), (0, 1, 0), (1, 0, 0))
        self.add_interface(ScrewHole(size="M8", depth=lb + rb, thread=True), "screw_b")
        self.paint(COLORS["aluminium"])


@assembly(
    category="Labware/Hardware",
    name="Retort stand",
    standard="Retort stand: base + Ø12.7 mm rod + boss head",
    configurations={f"{k} stand": {"size": k} for k in RETORT_STANDS},
)
class RetortStand(Assembly):
    """Retort stand: cast base, support rod screwed into it, and a boss
    head on the rod at ``boss_height`` (a slider limited to the rod),
    locked by its two thumbscrews.

    Exposed: ``base``, ``clamp`` (the boss head's horizontal bore).

    Args:
        size: base size (sets the rod length).
        boss_height: boss head bottom above the rod shoulder (mm).
    """

    def __init__(
        self,
        size: OneOf[RETORT_STANDS] = "standard",
        boss_height: Num(min=0, max=950, step=5) = 300.0,
    ):
        s = lookup(RETORT_STANDS, size, "size", "RetortStand")
        self.base = RetortStandBase(size)
        self.rod = SupportRod(s["rod"])
        self.boss = BossHead()
        hi = s["rod"] - self.boss.height
        h = check_range(boss_height, 0, 950, "boss_height", "RetortStand")
        if h > hi:
            raise OutOfRange(
                f"RetortStand: boss_height {h:g} mm is above the top of the {s['rod']:g} mm rod (max {hi:g})"
            )
        self.ground(self.base)
        self.connect(self.rod.interface("foot"), self.base.interface("socket"))
        self.connect(
            self.rod.interface("axis"), self.boss.interface("rod_bore"), offset=h
        )
        # M8 x 10: through the 9.5 mm wall, its tip lands on the rod / clamp shank
        self.screw_a, self.screw_b = ThumbScrew("M8", 10.0), ThumbScrew("M8", 10.0)
        self.connect(
            self.screw_a.interface("head_seat"), self.boss.interface("screw_a")
        )
        self.connect(
            self.screw_b.interface("head_seat"), self.boss.interface("screw_b")
        )
        self.expose(self.base.interface("base"), "base")
        self.expose(self.boss.interface("clamp_bore"), "clamp")


@part(
    category="Labware/Hardware",
    name="Lab jack envelope",
    standard="Scissor lab jack envelope (Estimated catalogue sizes)",
    configurations={f"{k} mm jack": {"size": k} for k in LAB_JACKS},
)
class LabJackEnvelope(Envelope):
    """Keep-out envelope of a scissor lab jack at ``height`` (plate size x
    height), with a ``BenchTop`` on its top plate so glassware stands on it.
    An envelope for layout, not a model of the mechanism.

    Estimated: sizes and height ranges (common 100 / 150 / 200 / 300 mm jacks).

    Args:
        size: top-plate size.
        height: current height (mm), within the jack's range.
    """

    def __init__(
        self,
        size: OneOf[LAB_JACKS] = "150 x 150",
        height: Num(min=30, max=400, step=1) = 120.0,
    ):
        j = lookup(LAB_JACKS, size, "size", "LabJackEnvelope")
        h = check_range(height, 30, 400, "height", "LabJackEnvelope")
        if not (j["lo"] <= h <= j["hi"]):
            raise OutOfRange(
                f"LabJackEnvelope: a {size} jack goes from {j['lo']:g} to {j['hi']:g} mm, not {h:g}"
            )
        self._setup(
            standard="lab jack envelope (Estimated)",
            material="envelope",
            estimated=["size", "range"],
        )
        g.extrude(self, g.rect(j["w"], j["d"]), 0.0, h)
        self.solid_volume = j["w"] * j["d"] * h
        self.size, self.height, self.range = size, h, (j["lo"], j["hi"])
        self._anchor("base", (0, 0, 0), (0, 0, -1), (1, 0, 0))
        self.add_interface(BenchFoot(width=j["w"], depth=j["d"]), "base")
        self._anchor("top", (0, 0, h), (0, 0, 1), (1, 0, 0))
        self.add_interface(BenchTop(width=j["w"], depth=j["d"]), "top")
        self.paint(COLORS["envelope"])
