"""Microplates against ANSI SLAS 1/2/3/4-2004."""

import math

import pytest

from cadbuildr.foundation import Assembly
from cadbuildr.foundation.dag_utils import show_dag

from cadbuildr.labware import (
    FitError,
    Microplate,
    OutOfRange,
    PlateLid,
    PlateWithLid,
    UnknownSize,
    UnsupportedWellShape,
    well_center,
    well_positions,
    well_volume_ul,
)
from cadbuildr.labware.plates import _preset


def pos(part, name):
    return tuple(part.anchor(name).frame.position)


# --------------------------------------------------------------------------- #
# SLAS 4 well positions
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "fmt,well,expected",
    [
        (96, "A1", (14.38, 11.24)),  # SLAS 4 4.1.2.1 / 4.1.3.1
        (96, "A12", (14.38 + 11 * 9.0, 11.24)),
        (96, "H1", (14.38, 11.24 + 7 * 9.0)),
        (96, "H12", (113.38, 74.24)),
        (384, "A1", (12.13, 8.99)),  # SLAS 4 4.2
        (384, "P24", (12.13 + 23 * 4.5, 8.99 + 15 * 4.5)),
        (1536, "A1", (11.005, 7.865)),  # SLAS 4 4.3
        (1536, "AF48", (11.005 + 47 * 2.25, 7.865 + 31 * 2.25)),
        (24, "D6", (17.48 + 5 * 19.3, 13.80 + 3 * 19.3)),
    ],
)
def test_well_centres_follow_slas_4(fmt, well, expected):
    assert well_center(fmt, well, "slas") == pytest.approx(expected, abs=1e-9)


def test_plate_frame_and_anchors():
    plate = Microplate()
    x, y = well_center(96, "A1")
    assert (x, y) == pytest.approx((14.38 - 127.76 / 2, 85.48 / 2 - 11.24))
    for name in ("A1", "A12", "H1", "H12"):
        px, py, pz = pos(plate, f"well_{name}")
        assert (px, py) == pytest.approx(well_center(96, name))
        assert pz == pytest.approx(14.35 - 10.67)  # SLAS 6 well-bottom elevation
    assert len(well_positions(384)) == 384 and len(well_positions(1536)) == 1536
    # the grid is centred on the footprint within the SLAS 4 positional tolerance
    for fmt in (96, 384, 1536):
        names = list(well_positions(fmt, "plate"))
        xs = [well_center(fmt, n)[0] for n in names]
        ys = [well_center(fmt, n)[1] for n in names]
        assert abs(min(xs) + max(xs)) / 2 < 0.35 and abs(min(ys) + max(ys)) / 2 < 0.35
    assert plate.position_tolerance == 0.70


def test_bad_well_names():
    with pytest.raises(OutOfRange):
        well_center(96, "I1")
    with pytest.raises(OutOfRange):
        well_center(96, "A13")
    with pytest.raises(UnknownSize, match="known: 6, 12"):
        well_center(100, "A1")


# --------------------------------------------------------------------------- #
# footprint, height, flange
# --------------------------------------------------------------------------- #


def test_footprint_height_flange():
    plate = Microplate(flange="medium")
    foot = plate.interface("bottom")
    assert plate.height == 14.35  # SLAS 2
    assert plate.flange_height == 6.10  # SLAS 3 4.2
    assert plate.body_length == pytest.approx(
        127.76 - 2 * 1.5
    )  # flange width 1.5 >= 1.27 (SLAS 3)
    assert foot is not None
    assert Microplate(flange="tall").flange_height == 7.62
    with pytest.raises(UnknownSize):
        Microplate(flange="huge")


# --------------------------------------------------------------------------- #
# volumes: closed form vs the kernel mesh (measured on the replicad kernel at
# 0.01 mm chord tolerance during development)
# --------------------------------------------------------------------------- #

KERNEL = {
    "6 well flat (16.8 mL)": 30687.5,
    "24 well flat (3.4 mL)": 39085.6,
    "48 well flat (1.6 mL)": 75347.7,
    "96 well flat (360 uL)": 38014.7,
    "96 well V (300 uL)": 33145.4,
    "384 well flat (112 uL)": 51140.2,
    "96 deep well (2 mL, V)": 104622.6,
    "96 deep well (1.2 mL, U)": 156617.8,
}


@pytest.mark.parametrize("preset,kernel", sorted(KERNEL.items()))
def test_solid_volume_matches_kernel(preset, kernel):
    assert Microplate(**_preset(preset)).volume_mm3() == pytest.approx(kernel, rel=5e-4)


def test_lid_volume_matches_kernel():
    assert PlateLid().volume_mm3() == pytest.approx(15546.0, rel=5e-4)


def test_well_volume_by_hand():
    r = 6.86 / 2
    assert well_volume_ul("round", "flat", 6.86, 10.67) == pytest.approx(
        math.pi * r * r * 10.67
    )  # 394.4 uL
    assert well_volume_ul("round", "U", 6.86, 10.67) == pytest.approx(
        math.pi * r * r * (10.67 - r) + 2 / 3 * math.pi * r**3
    )
    assert well_volume_ul("round", "V", 6.86, 10.67) == pytest.approx(
        math.pi * r * r * (10.67 - r) + math.pi * r * r * r / 3
    )
    assert well_volume_ul("square", "flat", 3.63, 11.43) == pytest.approx(
        3.63**2 * 11.43
    )  # 150.6 uL
    assert well_volume_ul("square", "V", 8.2, 38.0) == pytest.approx(
        8.2**2 * (38 - 4.1) + 8.2**2 * 4.1 / 3
    )
    deep = Microplate(**_preset("96 deep well (2 mL, V)"))
    assert deep.well_volume_ul > 2000.0  # a "2 mL" deep well holds 2 mL
    assert Microplate().construction == "tubes"
    assert Microplate(**_preset("384 well flat (112 uL)")).construction == "lattice"
    assert Microplate(**_preset("48 well flat (1.6 mL)")).construction == "block"


# --------------------------------------------------------------------------- #
# errors
# --------------------------------------------------------------------------- #


def test_named_errors():
    with pytest.raises(UnsupportedWellShape):
        Microplate(format=384, section="square", bottom="U", well=3.6, depth=11)
    with pytest.raises(FitError, match="pitch"):
        Microplate(format=96, well=8.9)
    with pytest.raises(OutOfRange, match="taller plate"):
        Microplate(depth=14.0)
    with pytest.raises(OutOfRange):
        Microplate(height=60)
    with pytest.raises(UnknownSize):
        Microplate(format=100)
    with pytest.raises(FitError, match="flange"):
        PlateWithLid(skirt=12.0)


# --------------------------------------------------------------------------- #
# checks: well volume vs working volume
# --------------------------------------------------------------------------- #


def test_working_volume_check():
    assert Microplate(working_volume=200).check() == []
    warn = Microplate(working_volume=380).check()
    assert [i["code"] for i in warn] == ["labware.well_fill"] and warn[0][
        "severity"
    ] == "warning"
    err = Microplate(working_volume=500).check()
    assert err[0]["severity"] == "error" and err[0]["code"] == "labware.well_volume"
    assert err[0]["delta"]["well_volume_ul"] == pytest.approx(394.4, abs=0.1)
    # the hook reaches the viewer's check panel and an assembly's check()
    assert (
        show_dag(Microplate(working_volume=500))["checks"][0]["code"]
        == "labware.well_volume"
    )

    class Stack(Assembly):
        def __init__(self):
            self.p = Microplate(working_volume=500)
            self.ground(self.p)

    assert [i["code"] for i in Stack().check()] == ["labware.well_volume"]


def test_lid_on_plate():
    a = PlateWithLid()
    assert a.check() == []
    assert a.lid.inner_length > a.plate.body_length
