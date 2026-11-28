"""Tubes, tube racks (moulded / custom / printable), pipette tips and racks."""

import math

import pytest

from cadbuildr.foundation import Assembly
from cadbuildr.foundation.interfaces import IncompatibleInterfaces

from cadbuildr.labware import (
    ConicalTube,
    Cryovial,
    FitError,
    GridTubeRack,
    LoadedTipRack,
    LoadedTubeRack,
    MicroTube,
    MicroTubeCapEnvelope,
    OutOfRange,
    PipetteTip,
    PrintableRack50mL,
    PrintableTubeRack,
    TestTube,
    TipRack,
    TubeRack,
    UnknownSize,
    bore_fit_issues,
    tube_for,
)


def pos(part, name):
    return tuple(part.anchor(name).frame.position)


# volumes measured on the kernel mesh (0.01 mm chord) during development
@pytest.mark.parametrize(
    "make,kernel",
    [
        (lambda: MicroTube("1.5 mL"), 792.7),
        (lambda: MicroTube("2.0 mL"), 907.5),
        (lambda: ConicalTube("15 mL"), 7052.3),
        (lambda: ConicalTube("50 mL self-standing"), 15362.0),
        (lambda: Cryovial("2.0 mL"), 2172.4),
        (lambda: TestTube("16 x 100"), 4688.7),
        (lambda: PipetteTip("10 uL"), 130.3),
        (lambda: PipetteTip("200 uL"), 272.9),
        (lambda: PipetteTip("1000 uL"), 544.1),
        (lambda: TubeRack("1.5 mL micro"), 51863.8),
        (lambda: TubeRack("50 mL conical"), 71824.1),
        (lambda: GridTubeRack(pitch=18.0), 101408.5),
        (lambda: PrintableTubeRack(), 756189.2),
        (lambda: PrintableTubeRack("1.5 mL micro", 4, 6), 119121.9),
    ],
)
def test_volume_matches_kernel(make, kernel):
    assert make().volume_mm3() == pytest.approx(kernel, rel=5e-4)


def test_microtube_datasheet_dimensions():
    t = MicroTube("1.5 mL")
    assert pos(t, "top")[2] == pytest.approx(38.9)  # closed height (Eppendorf)
    assert pos(t, "rim")[2] == pytest.approx(37.8)  # tube length
    assert t.od == 10.8 and t.cap_open == {"height": 59.0, "reach": 41.0}
    assert 1.5 < t.inner_volume_ml() < 1.9  # holds its nominal volume below the rim
    assert 2.0 < MicroTube("2.0 mL").inner_volume_ml() < 2.6
    env = MicroTubeCapEnvelope("1.5 mL")
    assert env.volume_mm3() == pytest.approx(41.0 * 11.8 * (59.0 - 37.8))
    assert env.__bom__()["envelope"] is True


def test_conical_and_test_tubes():
    t = ConicalTube("50 mL")
    assert (t.od, t.length) == (30.0, 115.0)  # Falcon 30 x 115
    assert pos(t, "top")[2] == 115.0
    assert (ConicalTube("15 mL").od, ConicalTube("15 mL").length) == (17.0, 120.0)
    tt = TestTube("18 x 150")
    assert (tt.od, tt.length) == (18.0, 150.0)
    assert tube_for("2.0 mL cryovial").length == 48.0
    with pytest.raises(UnknownSize):
        MicroTube("5 mL")


def test_sbs_rack_layout():
    rack = TubeRack("1.5 mL micro")
    x, y, z = pos(rack, "pos_A1")
    assert (x + 127.76 / 2, 85.48 / 2 - y) == pytest.approx(
        (18.21, 10.07)
    )  # Opentrons 24-tube rack
    x2, y2, _ = pos(rack, "pos_D6")
    assert (x2 - x, y - y2) == pytest.approx((5 * 19.89, 3 * 19.28))
    assert rack.bore == pytest.approx(10.8 + 0.6) and z == 2.0
    assert len(rack.positions) == 24
    assert len(TubeRack("15 mL conical").positions) == 15
    assert len(TubeRack("50 mL conical").positions) == 6


def test_tube_to_rack_fit_check():
    assert TubeRack().check() == []
    err = TubeRack(clearance=-0.3).check()
    assert err[0]["severity"] == "error" and err[0]["code"] == "labware.tube_fit"
    assert TubeRack(clearance=0.1).check()[0]["code"] == "labware.tube_tight"
    assert TubeRack(clearance=2.0).check()[0]["code"] == "labware.tube_loose"
    assert bore_fit_issues("50 mL conical", 30.5) == []


def test_tube_rack_connect():
    loaded = LoadedTubeRack("50 mL conical")
    assert len(loaded.tubes) == 6 and loaded.check() == []

    class Wrong(Assembly):
        def __init__(self):
            r = TubeRack("1.5 mL micro")
            self.ground(r)
            self.connect(ConicalTube("50 mL").interface("base"), r.interface("pos_A1"))

    with pytest.raises(IncompatibleInterfaces, match="does not fit"):
        Wrong()
    with pytest.raises(OutOfRange):
        LoadedTubeRack("50 mL conical", count=7)


def test_custom_grid_rack():
    r = GridTubeRack("15 mL conical", rows=4, cols=8, pitch=22.0)
    assert len(r.positions) == 32
    assert r.size[0] == pytest.approx(7 * 22.0 + 17.6 + 12.0)
    with pytest.raises(FitError):
        GridTubeRack("50 mL conical", rows=2, cols=2, pitch=25.0)


def test_printable_rack_generator():
    r = PrintableTubeRack()  # 4 x 6 x 50 mL, FDM sliding
    assert r.clearance == pytest.approx(
        0.3
    )  # stdlib printed_clearance("sliding", "fdm")
    assert r.bore == pytest.approx(30.3) and r.pitch == pytest.approx(33.3)
    assert r.size == pytest.approx((5 * 33.3 + 30.3 + 8.0, 3 * 33.3 + 30.3 + 8.0))
    assert r.check() == []  # fits a 250 x 210 bed, sliding fit
    big = PrintableTubeRack("50 mL conical", rows=6, cols=8)
    assert [i["code"] for i in big.check()] == ["labware.bed_fit"]
    press = PrintableTubeRack("50 mL conical", 2, 2, fit="press")
    assert [i["code"] for i in press.check()] == ["labware.tube_tight"]
    assert PrintableTubeRack(
        "50 mL conical", 2, 2, process="SLA"
    ).clearance == pytest.approx(0.2)
    with pytest.raises(FitError):
        PrintableTubeRack("50 mL conical", 2, 2, pitch=30.0)
    with pytest.raises(UnknownSize):
        PrintableTubeRack(process="FFF")
    demo = PrintableRack50mL()
    assert len(demo.tubes) == 24 and demo.check() == []


def test_tips_and_tip_racks():
    tip = PipetteTip("200 uL")
    assert tip.length == 51.0 and pos(tip, "shoulder")[2] == pytest.approx(43.0)
    rack = TipRack("200 uL")
    assert tip.body_od < rack.hole_d < tip.collar_od
    assert rack.height == pytest.approx(43.0 + 4.0)  # tips clear the bench by 4 mm
    x, y, z = pos(rack, "tip_A1")
    assert (x + 63.88, 42.74 - y, z) == pytest.approx((14.38, 11.24, 47.0))
    full = LoadedTipRack("1000 uL", 96)
    assert len(full.tips) == 96 and full.check() == []
    # tips hang inside the 9 mm pitch of a 96 rack
    assert all(PipetteTip(v).collar_od < 9.0 for v in ("10 uL", "200 uL", "1000 uL"))

    class Wrong(Assembly):
        def __init__(self):
            r = TipRack("10 uL")
            self.ground(r)
            self.connect(
                PipetteTip("1000 uL").interface("shoulder"), r.interface("tip_A1")
            )

    with pytest.raises(IncompatibleInterfaces, match="does not hang"):
        Wrong()
    assert math.isclose(LoadedTipRack("10 uL", 9).tips[8].length, 34.0)
