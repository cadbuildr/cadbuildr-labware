"""Labware interfaces and mate rules.

Every anchor's +Z is the outward normal of the face it sits on.

* ``SBSFootprint(length, width, flange)``: the bottom (datum A) of anything
  with an ANSI/SLAS footprint -- plates, tube racks, tip racks, nests --
  origin at the footprint centre, +Z down. It sits in an
  ``SBSSeat(kind, length, width)`` (a nest pocket floor, a deck position, a
  hotel shelf, a nest's top), +Z up: **rigid**; the rule rejects a pocket
  smaller than the SLAS 1 maximum plate (127.76 / 85.48 + 0.5 mm) and warns
  when it is so loose that the SLAS 4 well positions are lost.
* ``PlateTop(length, width)`` (top-stacking surface of a plate, +Z up) under
  ``PlateLidSkirt(length, width)`` (the lid's inside top face, +Z down):
  rigid, the lid's skirt must clear the plate body.
* ``TubeBase(kind, d, length)`` (a tube's bottom tip, +Z down) in
  ``TubeBore(d, depth, kinds)`` (a rack bore floor, +Z up): rigid; the tube
  must fit the bore (``FitError`` text) and a bore more than 1.5 mm larger
  than the tube is reported as loose.
* ``TipShoulder(volume, collar_od, body_od)`` (the collar step of a pipette
  tip, +Z down along the tip) on ``TipHole(d, volume)`` (a tip-rack hole on
  the top deck, +Z up): rigid; the tip hangs only when
  ``body_od < d < collar_od``.
* ``StandRod(d, length)`` (a rod axis from its bottom end, +Z up) in
  ``RodBoss(d)`` (a boss-head bore, +Z along the bore): a **slider** along
  the rod limited to its length; ``RodFoot(d, thread)`` (rod bottom, +Z
  down) in ``RodSocket(d, thread)`` (the base's tapped boss, +Z up): rigid.
* ``BenchFoot(width, depth)`` (the underside of anything standing on a
  bench / jack / work surface, +Z down) on ``BenchTop(width, depth)`` (+Z up):
  a **planar** joint (dx, dy, angle), so glassware goes anywhere.
"""

from __future__ import annotations


from cadbuildr.foundation.interfaces import Interface, Mate, mate_rule

from .tables import SLAS

__all__ = [
    "BenchFoot",
    "BenchTop",
    "PlateLidSkirt",
    "PlateTop",
    "RodBoss",
    "RodFoot",
    "RodSocket",
    "SBSFootprint",
    "SBSSeat",
    "StandRod",
    "TipHole",
    "TipShoulder",
    "TubeBase",
    "TubeBore",
]

#: A bore this much larger than its tube (diametral, mm) lets the tube tilt.
LOOSE_TUBE = 1.5
#: A seat this much larger than the SLAS plate (per axis, mm) loses the
#: SLAS 4 well positional tolerance (0.70 mm diameter).
LOOSE_SEAT = 1.5


class SBSFootprint(Interface):
    """Underside of an SLAS-footprint item, origin at the footprint centre, +Z down."""

    PARAMS = ("length", "width", "flange")
    ROLE = "male"


class SBSSeat(Interface):
    """Where an SLAS-footprint item sits (nest pocket, deck position, hotel
    shelf), origin at the pocket centre on the floor, +Z up; ``length`` /
    ``width``: the pocket's inside size."""

    PARAMS = ("kind", "length", "width")
    ROLE = "female"


class PlateTop(Interface):
    """Top-stacking surface of a plate (SLAS 2), origin at the plate centre, +Z up."""

    PARAMS = ("length", "width")
    ROLE = "female"


class PlateLidSkirt(Interface):
    """Inside top face of a plate lid, origin at its centre, +Z down; the
    skirt's inside ``length`` x ``width``."""

    PARAMS = ("length", "width")
    ROLE = "male"


class TubeBase(Interface):
    """Bottom tip of a tube on its axis, +Z down."""

    PARAMS = ("kind", "d", "length")
    ROLE = "male"
    AXISYMMETRIC = True


class TubeBore(Interface):
    """A rack bore: origin where the tube's bottom rests, on the axis, +Z up."""

    PARAMS = ("d", "depth", "kinds")
    ROLE = "female"
    AXISYMMETRIC = True


class TipShoulder(Interface):
    """Collar step of a pipette tip (it hangs on it), on the axis, +Z down the tip."""

    PARAMS = ("volume", "collar_od", "body_od")
    ROLE = "male"
    AXISYMMETRIC = True


class TipHole(Interface):
    """A tip-rack hole on the top deck, +Z up."""

    PARAMS = ("d", "volume")
    ROLE = "female"
    AXISYMMETRIC = True


class StandRod(Interface):
    """A support rod axis from its bottom end, +Z up the rod."""

    PARAMS = ("d", "length")
    ROLE = "male"
    AXISYMMETRIC = True


class RodBoss(Interface):
    """A boss-head bore for a support rod: origin at the bore entry on the
    axis, +Z through the bore; ``height`` of the boss along the rod."""

    PARAMS = ("d", "height")
    ROLE = "female"
    AXISYMMETRIC = True


class RodFoot(Interface):
    """Threaded bottom end of a support rod (the shoulder), +Z down."""

    PARAMS = ("d", "thread")
    ROLE = "male"
    AXISYMMETRIC = True


class RodSocket(Interface):
    """Tapped socket for a support rod in a stand base, +Z up out of it."""

    PARAMS = ("d", "thread")
    ROLE = "female"
    AXISYMMETRIC = True


class BenchFoot(Interface):
    """Underside of anything standing on a surface, +Z down."""

    PARAMS = ("width", "depth")
    ROLE = "male"


class BenchTop(Interface):
    """A horizontal work surface (bench, lab jack top, cabinet work surface), +Z up."""

    PARAMS = ("width", "depth")
    ROLE = "female"


# --------------------------------------------------------------------------- #
# rules
# --------------------------------------------------------------------------- #


@mate_rule(SBSFootprint, SBSSeat)
def footprint_in_seat(foot, seat, ctx):
    """An SLAS-footprint item in a nest / deck position / hotel shelf."""
    L = float(foot.length or SLAS["length"])
    W = float(foot.width or SLAS["width"])
    if seat.length is None or seat.width is None:
        return None
    sl, sw = float(seat.length), float(seat.width)
    tol = SLAS["tol_side"]
    ctx.require(
        sl >= L + tol - 1e-6 and sw >= W + tol - 1e-6,
        f"{seat.kind or 'SBS'} seat {sl:.2f} x {sw:.2f} mm is smaller than the largest SLAS 1 "
        f"plate ({L + tol:.2f} x {W + tol:.2f} mm)",
    )
    if sl - L > LOOSE_SEAT or sw - W > LOOSE_SEAT:
        ctx.warn(
            "seat_loose",
            f"{seat.kind or 'SBS'} seat {sl:.2f} x {sw:.2f} mm leaves more than {LOOSE_SEAT} mm play: "
            "the SLAS 4 well positions (0.70 mm) are not held",
            fix="use a nest pocket of 128.76 x 86.48 mm (SLAS max + 0.5 mm)",
        )
    return None


@mate_rule(PlateLidSkirt, PlateTop)
def lid_on_plate(skirt, top, ctx):
    """A plate lid resting on the plate's top-stacking surface."""
    if None not in (skirt.length, skirt.width, top.length, top.width):
        ctx.require(
            float(skirt.length) > float(top.length)
            and float(skirt.width) > float(top.width),
            f"lid skirt {float(skirt.length):.2f} x {float(skirt.width):.2f} mm does not clear a "
            f"{float(top.length):.2f} x {float(top.width):.2f} mm plate body",
        )
    return None


@mate_rule(TubeBase, TubeBore)
def tube_in_bore(tube, bore, ctx):
    """A tube standing in a rack bore."""
    d, D = float(tube.d), float(bore.d)
    ctx.require(
        d <= D,
        f"{tube.kind or 'tube'} Ø{d:.2f} mm does not fit a Ø{D:.2f} mm rack bore",
    )
    kinds = bore.kinds or []
    if kinds and tube.kind and tube.kind not in kinds:
        ctx.warn(
            "tube_kind", f"rack bore is made for {', '.join(kinds)}, not {tube.kind}"
        )
    if D - d > LOOSE_TUBE:
        ctx.warn(
            "tube_loose",
            f"Ø{D:.2f} mm bore is {D - d:.2f} mm larger than the Ø{d:.2f} mm tube: it tilts",
            fix="use the rack made for this tube",
        )
    return None


@mate_rule(TipShoulder, TipHole)
def tip_in_hole(tip, hole, ctx):
    """A pipette tip hanging by its collar in a tip-rack hole."""
    d = float(hole.d)
    ctx.require(
        float(tip.body_od) < d < float(tip.collar_od),
        f"{tip.volume} tip (body Ø{float(tip.body_od):.2f}, collar Ø{float(tip.collar_od):.2f}) "
        f"does not hang in a Ø{d:.2f} mm hole",
    )
    return None


@mate_rule(StandRod, RodBoss, joint="slider", flip=False)
def rod_in_boss(rod, boss, ctx):
    """A boss head on a support rod: slides along it (offset = boss entry
    above the rod's bottom end), limited to the rod length."""
    ctx.require(
        float(rod.d) <= float(boss.d),
        f"Ø{float(rod.d):.1f} mm rod does not pass a Ø{float(boss.d):.1f} mm boss bore",
    )
    if rod.length is None:
        return None
    hi = float(rod.length) - float(boss.height or 0.0)
    return Mate(limits=(0.0, hi))


@mate_rule(RodFoot, RodSocket)
def rod_in_socket(foot, socket, ctx):
    """A support rod screwed into its base."""
    ctx.require(
        str(foot.thread) == str(socket.thread),
        f"{foot.thread} rod thread does not fit a {socket.thread} socket",
    )
    return None


@mate_rule(BenchFoot, BenchTop, joint="planar")
def on_bench(foot, top, ctx):
    """Anything standing on a work surface (dx, dy, angle)."""
    return None
