"""Glassware (ISO 3819 / 1773 / 4788), bench hardware, automation fixtures
and enclosure envelopes."""

import math

import pytest

from cadbuildr.foundation import Assembly
from cadbuildr.foundation.interfaces import IncompatibleInterfaces

from cadbuildr.labware import (
    Beaker,
    BiosafetyCabinetEnvelope,
    BossHead,
    DeckPlate,
    ErlenmeyerFlask,
    FumeHoodEnvelope,
    GraduatedCylinder,
    LabJackEnvelope,
    LiquidHandlerDeck,
    Microplate,
    OutOfRange,
    PetriDish,
    PetriDishBase,
    PetriDishLid,
    PlateHotel,
    PlateNest,
    RetortStand,
    RetortStandBase,
    SBSSeat,
    SupportRod,
    ThumbScrew,
    UnknownSize,
    pocket_size,
    stack_height,
)
from cadbuildr.labware.tables import BEAKERS, CYLINDERS, FLASKS


def pos(part, name):
    return tuple(part.anchor(name).frame.position)


# kernel-mesh volumes (0.01 mm chord) measured during development
@pytest.mark.parametrize(
    "make,kernel",
    [
        (lambda: Beaker("low", 50), 7706.4),
        (lambda: Beaker("tall", 1000), 79617.7),
        (lambda: ErlenmeyerFlask(250), 26683.6),
        (lambda: GraduatedCylinder(100), 43176.8),
        (lambda: PetriDishBase(), 8898.4),
        (lambda: PetriDishLid(), 8329.6),
        (lambda: PlateNest(), 110564.9),
        (lambda: DeckPlate(), 905729.3),
        (lambda: PlateHotel(pitch=20.0), 368779.0),
        (lambda: RetortStandBase(), 335711.7),
        (lambda: SupportRod(), 95912.6),
        (lambda: BossHead(), 49679.9),
        (lambda: ThumbScrew(), 2218.6),
    ],
)
def test_volume_matches_kernel(make, kernel):
    assert make().volume_mm3() == pytest.approx(kernel, rel=5e-4)


# --------------------------------------------------------------------------- #
# glassware
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("form,capacity", [(f, v) for f in BEAKERS for v in BEAKERS[f]])
def test_beakers_follow_iso_3819(form, capacity):
    D, H, t = BEAKERS[form][capacity]
    b = Beaker(form, capacity)
    assert (b.diameter, b.height, b.wall) == (D, H, t)
    assert b.brim_diameter == pytest.approx(1.08 * D)  # 7.2: brim 5-15 % over the body
    assert pos(b, "brim")[2] == H
    assert b.volume_to(H) > capacity  # holds the nominal capacity below the brim


def test_beaker_table_rows():
    assert BEAKERS["low"][50] == (42, 60, 0.8)  # ISO 3819 table
    assert BEAKERS["tall"][1000] == (95, 180, 1.3)
    with pytest.raises(UnknownSize):
        Beaker("low", 75)


SERIES = sorted(FLASKS)


@pytest.mark.parametrize("capacity", SERIES)
def test_flask_capacity_rule_iso_1773(capacity):
    f = ErlenmeyerFlask(capacity)
    D, dn, H, t = FLASKS[capacity]
    assert (f.diameter, f.neck, f.height) == (D, dn, H)
    assert f.height - f.neck_base_z == pytest.approx(
        1.1 * dn
    )  # 3.5.2: neck 1-1.25 x neck OD
    v = f.volume_to_neck()
    # 3.2: the nominal capacity is the series value nearest to, but not above,
    # the actual volume at the base of the neck
    assert v >= capacity
    nxt = [s for s in SERIES if s > capacity]
    assert not nxt or v < nxt[0]


@pytest.mark.parametrize("capacity", sorted(CYLINDERS))
def test_cylinders_follow_iso_4788(capacity):
    h1, top_min, h2, sub, err_a, err_b = CYLINDERS[capacity]
    c = GraduatedCylinder(capacity, "A")
    assert c.height == h1 and c.max_error_ml == err_a
    assert math.pi * (c.bore / 2) ** 2 * h2 == pytest.approx(
        capacity * 1000.0
    )  # capacity at h2
    assert c.graduation_z(capacity) == pytest.approx(c.scale_top_z)
    assert h1 - c.scale_top_z >= top_min  # Table 1: top of scale to top
    assert c.graduations[-1][0] == pytest.approx(capacity)
    assert c.volume_to(c.scale_top_z) == pytest.approx(capacity, rel=1e-6)


def test_cylinder_bore_and_errors():
    assert GraduatedCylinder(100).bore == pytest.approx(
        2 * math.sqrt(100000 / (math.pi * 145))
    )  # 29.6 mm
    assert GraduatedCylinder(100, "B").max_error_ml == 1
    with pytest.raises(ValueError):
        GraduatedCylinder(100).graduation_z(120)
    with pytest.raises(UnknownSize):
        GraduatedCylinder(100, "C")


def test_petri_dish():
    d = PetriDish()
    assert d.check() == []
    assert d.base.diameter == 88.0 and d.lid.height == 8.6


# --------------------------------------------------------------------------- #
# hardware
# --------------------------------------------------------------------------- #


def test_retort_stand():
    s = RetortStand("standard", boss_height=300)
    assert [i for i in s.check() if i["severity"] != "info"] == []
    assert s.rod.d == 12.7 and s.rod.length == 750.0
    assert s.base.thread["designation"] == "M10"
    assert s.base.thread["tap_drill"] == pytest.approx(8.5)  # ISO 2306 via stdlib
    with pytest.raises(OutOfRange, match="above the top"):
        RetortStand("small", boss_height=480)


def test_lab_jack_envelope():
    j = LabJackEnvelope("100 x 100", 100)
    assert pos(j, "top")[2] == 100 and j.__bom__()["envelope"] is True
    with pytest.raises(OutOfRange, match="goes from"):
        LabJackEnvelope("100 x 100", 200)


# --------------------------------------------------------------------------- #
# automation
# --------------------------------------------------------------------------- #


def test_nest_pocket_uses_slas_tolerance():
    assert pocket_size() == pytest.approx((127.76 + 1.0 + 0.5, 85.48 + 1.0 + 0.5))
    n = PlateNest()
    assert pos(n, "seat")[2] == pytest.approx(12.0 - 4.0)
    assert 12.0 - 4.0 > 0 and 4.0 > 2.41  # pocket deeper than the SLAS 3 short flange

    class OnNest(Assembly):
        def __init__(self):
            self.n = PlateNest()
            self.p = Microplate()
            self.ground(self.n)
            self.connect(self.p.interface("bottom"), self.n.interface("seat"))

    assert OnNest().check() == []


def test_seat_rejects_a_pocket_too_small():
    from cadbuildr.labware import _geom as g
    from cadbuildr.labware._base import LabPart

    class TightNest(LabPart):
        def __init__(self):
            self._setup(standard="test", material="aluminium 6061")
            g.extrude(self, g.rect(140, 98), 0, 5)
            self._anchor("seat", (0, 0, 5))
            self.add_interface(SBSSeat(kind="nest", length=128.0, width=85.9), "seat")

    class Bad(Assembly):
        def __init__(self):
            n = TightNest()
            self.ground(n)
            self.connect(Microplate().interface("bottom"), n.interface("seat"))

    with pytest.raises(IncompatibleInterfaces, match="smaller than the largest SLAS 1"):
        Bad()


def test_hotel_stack_height_check():
    assert stack_height("96 well flat (360 uL)") == 14.35
    assert stack_height("96 well flat (360 uL)", lid=True) == pytest.approx(14.35 + 1.2)
    assert PlateHotel(pitch=20.0).check() == []  # 14.35 + 3 mm gripper < 18 mm free
    warn = PlateHotel(pitch=20.0, lid=True, clearance=3.0).check()
    assert [i["code"] for i in warn] == ["labware.hotel_gripper"]
    err = PlateHotel(pitch=15.0).check()
    assert err[0]["severity"] == "error" and err[0]["code"] == "labware.hotel_pitch"
    deep = PlateHotel(levels=6, pitch=48.0, plate="96 deep well (2 mL, V)")
    assert deep.check() == [] and deep.levels == 6
    h = PlateHotel(levels=4, pitch=25.0)
    assert pos(h, "level_2")[2] - pos(h, "level_1")[2] == pytest.approx(25.0)


def test_enclosure_envelopes():
    for w, width in (("4 ft", 1340.0), ("5 ft", 1645.0), ("6 ft", 1950.0)):
        b = BiosafetyCabinetEnvelope(w)
        assert b.width == width and pos(b, "work_surface")[2] == 750.0
    for w, width in (
        ("4 ft", 1200.0),
        ("5 ft", 1500.0),
        ("6 ft", 1800.0),
    ):  # EN 14175 widths
        f = FumeHoodEnvelope(w)
        assert f.width == width and pos(f, "work_surface")[2] == 900.0
    assert BiosafetyCabinetEnvelope().volume_mm3() == pytest.approx(
        1870966000.0, rel=5e-4
    )  # kernel
    with pytest.raises(UnknownSize):
        FumeHoodEnvelope("8 ft")


def test_liquid_handler_deck_demo():
    deck = LiquidHandlerDeck("none")
    assert deck.check() == []
    assert len(deck.nests) == 6
