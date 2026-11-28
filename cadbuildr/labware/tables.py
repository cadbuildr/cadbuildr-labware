"""Cited dimension tables (mm, mL, µL). Every table names its source; rows
or columns that are not from a standard or a public datasheet are listed
under ``Estimated`` in the docstring of the part that uses them.

Sources
-------
* ANSI SLAS 1-2004 (R2012) Footprint Dimensions for Microplates,
  https://www.slas.org/SLAS/assets/File/public/standards/ANSI_SLAS_1-2004_FootprintDimensions.pdf
* ANSI SLAS 2-2004 (R2012) Height Dimensions,
  https://www.slas.org/SLAS/assets/File/public/standards/ANSI_SLAS_2-2004_HeightDimensions.pdf
* ANSI SLAS 3-2004 (R2012) Bottom Outside Flange Dimensions,
  https://www.slas.org/SLAS/assets/File/public/standards/ANSI_SLAS_3-2004_BottomOutsideFlangeDimensions.pdf
* ANSI SLAS 4-2004 (R2012) Well Positions,
  https://www.slas.org/SLAS/assets/File/public/standards/ANSI_SLAS_4-2004_WellPositions.pdf
* ISO 3819:1985 Laboratory glassware -- Beakers (table "Basic dimensions",
  clauses 7.2, 8.3).
* ISO 1773:1997 Laboratory glassware -- Narrow-necked boiling flasks
  (Table 1, clauses 3.5.2, 3.5.3).
* ISO 4788:2005 Laboratory glassware -- Graduated measuring cylinders
  (Table 1, Type 1a).
* Opentrons shared-data labware definitions (Apache-2.0, public datasheet
  values: well positions / diameters / depths of 6-48 well plates, tube and
  tip rack layouts), https://github.com/Opentrons/opentrons/tree/edge/shared-data/labware
* Eppendorf Tubes Snap Cap technical data sheet 0012 595 671-00 (Safe-Lock
  1.5 / 2.0 mL dimensions),
  https://www.eppendorf.com/product-media/doc/en/17238493/Consumables_Technical-data_Eppendorf-Tubes-snap-caps.pdf
"""

from __future__ import annotations

from typing import Dict

# --------------------------------------------------------------------------- #
# ANSI/SLAS microplate standards
# --------------------------------------------------------------------------- #

#: ANSI SLAS 1-2004 / 2-2004 / 3-2004 values.
SLAS = {
    "length": 127.76,  # SLAS 1 4.1.1.1, +-0.25 within 12.7 mm of the corners
    "width": 85.48,
    "tol_corner": 0.25,
    "tol_side": 0.5,  # SLAS 1 4.1.1.2, anywhere along the side
    "corner_zone": 12.7,
    "corner_radius": 3.18,  # SLAS 1 4.1.2.1, +-1.6 (bottom flange corners)
    "corner_radius_tol": 1.6,
    "height": 14.35,  # SLAS 2 4.1.1, +-0.25 perimeter wells, +-0.76 overall
    "height_tol": 0.76,
    "max_projection": 0.76,  # SLAS 2 4.1.2.1 above the top-stacking surface
    "flange_width_min": 1.27,  # SLAS 3 4.x.2.1
    "flange_tol": 0.38,
}

#: ANSI SLAS 3-2004 bottom outside flange heights (datum A to flange top).
FLANGES: Dict[str, float] = {"short": 2.41, "medium": 6.10, "tall": 7.62}

#: Positional tolerance of each well centre (diameter, SLAS 4 4.x.4).
WELL_POSITION_TOL: Dict[int, float] = {96: 0.70, 384: 0.70, 1536: 0.50}

#: Well layouts: rows, columns, pitch, A1 centre from the left / top outside
#: edges. 96 / 384 / 1536: ANSI SLAS 4-2004 sections 4.1-4.3. 6 / 12 / 24 /
#: 48: not covered by SLAS 4; the common (Corning Costar) layout from the
#: Opentrons corning_<n>_wellplate definitions, measured from the SLAS
#: footprint edges.
FORMATS: Dict[int, Dict[str, float]] = {
    6: {
        "rows": 2,
        "cols": 3,
        "pitch": 39.12,
        "x0": 24.76,
        "y0": 23.19,
        "source": "Corning 3516 layout (Opentrons)",
    },
    12: {
        "rows": 3,
        "cols": 4,
        "pitch": 26.01,
        "x0": 24.94,
        "y0": 16.79,
        "source": "Corning 3513 layout (Opentrons)",
    },
    24: {
        "rows": 4,
        "cols": 6,
        "pitch": 19.30,
        "x0": 17.48,
        "y0": 13.80,
        "source": "Corning 3524 layout (Opentrons)",
    },
    48: {
        "rows": 6,
        "cols": 8,
        "pitch": 13.08,
        "x0": 18.16,
        "y0": 10.12,
        "source": "Corning 3548 layout (Opentrons)",
    },
    96: {
        "rows": 8,
        "cols": 12,
        "pitch": 9.00,
        "x0": 14.38,
        "y0": 11.24,
        "source": "ANSI SLAS 4-2004 4.1",
    },
    384: {
        "rows": 16,
        "cols": 24,
        "pitch": 4.50,
        "x0": 12.13,
        "y0": 8.99,
        "source": "ANSI SLAS 4-2004 4.2",
    },
    1536: {
        "rows": 32,
        "cols": 48,
        "pitch": 2.25,
        "x0": 11.005,
        "y0": 7.865,
        "source": "ANSI SLAS 4-2004 4.3",
    },
}

#: Named plate configurations (well section, bottom, size, depth, plate height).
#: Well sizes / depths / volumes: Opentrons definitions of the named
#: products; 1536 and the round deep-well plate are Estimated.
PLATES: Dict[str, Dict] = {
    "6 well flat (16.8 mL)": dict(
        format=6, section="round", bottom="flat", well=35.43, depth=17.40, height=20.27
    ),
    "12 well flat (6.9 mL)": dict(
        format=12, section="round", bottom="flat", well=22.73, depth=17.53, height=20.02
    ),
    "24 well flat (3.4 mL)": dict(
        format=24, section="round", bottom="flat", well=16.26, depth=17.40, height=20.27
    ),
    "48 well flat (1.6 mL)": dict(
        format=48, section="round", bottom="flat", well=11.56, depth=17.40, height=20.02
    ),
    "96 well flat (360 uL)": dict(
        format=96, section="round", bottom="flat", well=6.86, depth=10.67, height=14.35
    ),
    "96 well U (300 uL)": dict(
        format=96, section="round", bottom="U", well=6.86, depth=10.67, height=14.35
    ),
    "96 well V (300 uL)": dict(
        format=96, section="round", bottom="V", well=6.86, depth=10.67, height=14.35
    ),
    "384 well flat (112 uL)": dict(
        format=384,
        section="square",
        bottom="flat",
        well=3.63,
        depth=11.43,
        height=14.35,
    ),
    "1536 well flat (12 uL)": dict(
        format=1536,
        section="square",
        bottom="flat",
        well=1.70,
        depth=5.00,
        height=10.40,
    ),
    "96 deep well (2 mL, V)": dict(
        format=96, section="square", bottom="V", well=8.20, depth=38.00, height=41.00
    ),
    "96 deep well (1.2 mL, U)": dict(
        format=96, section="round", bottom="U", well=7.40, depth=34.00, height=37.00
    ),
    "384 deep well (240 uL)": dict(
        format=384, section="square", bottom="V", well=3.80, depth=19.50, height=22.00
    ),
}

# --------------------------------------------------------------------------- #
# tubes
# --------------------------------------------------------------------------- #

#: Microcentrifuge tubes (Eppendorf Safe-Lock class): body OD, rim (collar)
#: OD / height, tube length (bottom to rim top), closed height, cone length,
#: bottom form, nominal capacity, open-cap envelope (height x reach from the
#: tube axis). Eppendorf technical data sheet 0012 595 671-00.
MICRO_TUBES: Dict[str, Dict] = {
    "1.5 mL": dict(
        od=10.4,
        rim=10.8,
        rim_h=2.0,
        length=37.8,
        closed=38.9,
        cone=20.0,
        bottom="conical",
        ml=1.5,
        open_h=59.0,
        open_w=41.0,
    ),
    "2.0 mL": dict(
        od=10.4,
        rim=10.8,
        rim_h=2.0,
        length=39.1,
        closed=40.0,
        cone=0.0,
        bottom="round",
        ml=2.0,
        open_h=60.0,
        open_w=42.0,
    ),
}

#: Conical centrifuge tubes (Falcon / Corning class, ISO-agnostic): body OD x
#: length with cap; cone length; cap OD / height. OD x length from the
#: Corning Falcon catalogue (17 x 120, 30 x 115); the rest Estimated.
CONICAL_TUBES: Dict[str, Dict] = {
    "15 mL": dict(
        od=17.0,
        length=120.0,
        cone=22.0,
        tip=3.0,
        cap_d=21.0,
        cap_h=13.0,
        wall=0.9,
        ml=15.0,
        skirt=False,
    ),
    "50 mL": dict(
        od=30.0,
        length=115.0,
        cone=21.0,
        tip=5.0,
        cap_d=34.5,
        cap_h=13.0,
        wall=1.0,
        ml=50.0,
        skirt=False,
    ),
    "50 mL self-standing": dict(
        od=30.0,
        length=115.0,
        cone=21.0,
        tip=5.0,
        cap_d=34.5,
        cap_h=13.0,
        wall=1.0,
        ml=50.0,
        skirt=True,
    ),
}

#: External-thread cryovials (self-standing): OD x length with cap; Estimated
#: from common 2 mL / 5 mL cryovial catalogue sizes (Corning 430659 class).
CRYOVIALS: Dict[str, Dict] = {
    "1.2 mL": dict(od=12.5, length=40.0, cap_d=14.0, cap_h=11.0, wall=0.9, ml=1.2),
    "2.0 mL": dict(od=12.5, length=48.0, cap_d=14.0, cap_h=11.0, wall=0.9, ml=2.0),
    "5.0 mL": dict(od=12.5, length=90.0, cap_d=14.0, cap_h=11.0, wall=0.9, ml=5.0),
}

#: Test tubes / culture tubes (ISO 4142 OD x length series, rimless,
#: round bottom, borosilicate 3.3); wall Estimated (ISO 4142 medium wall).
TEST_TUBES: Dict[str, Dict] = {
    "12 x 75": dict(od=12.0, length=75.0, wall=0.8),
    "13 x 100": dict(od=13.0, length=100.0, wall=0.8),
    "16 x 100": dict(od=16.0, length=100.0, wall=1.0),
    "16 x 150": dict(od=16.0, length=150.0, wall=1.0),
    "18 x 150": dict(od=18.0, length=150.0, wall=1.0),
    "25 x 150": dict(od=25.0, length=150.0, wall=1.2),
}

#: Every tube by one name ("1.5 mL micro", "15 mL conical", "2.0 mL cryovial",
#: "16 x 100 test tube"): (family, table key).
TUBE_KINDS: Dict[str, tuple] = {
    **{f"{k} micro": ("micro", k) for k in MICRO_TUBES},
    **{f"{k} conical": ("conical", k) for k in CONICAL_TUBES},
    **{f"{k} cryovial": ("cryovial", k) for k in CRYOVIALS},
    **{f"{k} test tube": ("test", k) for k in TEST_TUBES},
}


def tube_od(kind: str) -> float:
    """Largest diameter that goes into a rack bore (rim / body)."""
    fam, key = TUBE_KINDS[kind]
    row = {
        "micro": MICRO_TUBES,
        "conical": CONICAL_TUBES,
        "cryovial": CRYOVIALS,
        "test": TEST_TUBES,
    }[fam][key]
    return float(row.get("rim", row["od"]))


def tube_length(kind: str) -> float:
    fam, key = TUBE_KINDS[kind]
    row = {
        "micro": MICRO_TUBES,
        "conical": CONICAL_TUBES,
        "cryovial": CRYOVIALS,
        "test": TEST_TUBES,
    }[fam][key]
    return float(row.get("closed", row["length"]))


#: SBS tube-rack layouts: tube kind -> rows, cols, pitch x / y, A1 offsets.
#: 1.5 mL, 15 mL and 50 mL: Opentrons 24 / 15 / 6 tube racks; the rest
#: Estimated (same grid families, centred on the footprint).
SBS_TUBE_RACKS: Dict[str, Dict] = {
    "1.5 mL micro": dict(rows=4, cols=6, px=19.89, py=19.28, x0=18.21, y0=10.07),
    "2.0 mL micro": dict(rows=4, cols=6, px=19.89, py=19.28, x0=18.21, y0=10.07),
    "15 mL conical": dict(rows=3, cols=5, px=25.0, py=25.0, x0=13.88, y0=17.74),
    "50 mL conical": dict(rows=2, cols=3, px=35.0, py=35.0, x0=35.5, y0=25.24),
    "50 mL self-standing conical": dict(
        rows=2, cols=3, px=35.0, py=35.0, x0=35.5, y0=25.24
    ),
    "2.0 mL cryovial": dict(rows=4, cols=6, px=19.89, py=19.28, x0=18.21, y0=10.07),
    "1.2 mL cryovial": dict(rows=4, cols=6, px=19.89, py=19.28, x0=18.21, y0=10.07),
    "5.0 mL cryovial": dict(rows=4, cols=6, px=19.89, py=19.28, x0=18.21, y0=10.07),
    "12 x 75 test tube": dict(rows=5, cols=8, px=15.0, py=15.0, x0=11.38, y0=12.74),
    "13 x 100 test tube": dict(rows=5, cols=8, px=15.0, py=15.0, x0=11.38, y0=12.74),
    "16 x 100 test tube": dict(rows=4, cols=6, px=19.89, py=19.28, x0=18.21, y0=10.07),
    "16 x 150 test tube": dict(rows=4, cols=6, px=19.89, py=19.28, x0=18.21, y0=10.07),
    "18 x 150 test tube": dict(rows=3, cols=5, px=25.0, py=25.0, x0=13.88, y0=17.74),
    "25 x 150 test tube": dict(rows=2, cols=4, px=29.0, py=35.0, x0=20.38, y0=25.24),
}

# --------------------------------------------------------------------------- #
# pipette tips (Estimated, universal-fit tips; lengths from the Opentrons
# tiprack definitions where they exist)
# --------------------------------------------------------------------------- #

#: length, collar (top) OD / length, body OD under the collar, tip-end OD /
#: ID, wall under the collar, rack body height.
TIPS: Dict[str, Dict] = {
    "10 uL": dict(
        ul=10,
        length=34.0,
        collar_od=5.6,
        collar=7.0,
        body_od=4.6,
        end_od=0.8,
        end_id=0.35,
        wall=0.45,
        top_id=4.4,
    ),
    "200 uL": dict(
        ul=200,
        length=51.0,
        collar_od=7.4,
        collar=8.0,
        body_od=6.0,
        end_od=1.0,
        end_id=0.5,
        wall=0.5,
        top_id=6.0,
    ),
    "1000 uL": dict(
        ul=1000,
        length=76.0,
        collar_od=8.6,
        collar=10.0,
        body_od=7.6,
        end_od=1.4,
        end_id=0.9,
        wall=0.6,
        top_id=7.2,
    ),
}

# --------------------------------------------------------------------------- #
# glassware
# --------------------------------------------------------------------------- #

#: ISO 3819:1985 basic dimensions for beakers: (external diameter, overall
#: height, minimum wall thickness). Tolerances +-5 % (8.2).
BEAKERS: Dict[str, Dict[int, tuple]] = {
    "low": {
        5: (22, 30, 0.7), 10: (26, 35, 0.7), 25: (34, 50, 0.7), 50: (42, 60, 0.8),
        100: (50, 70, 0.9), 150: (60, 80, 1.0), 250: (70, 95, 1.1), 400: (80, 110, 1.2),
        600: (90, 125, 1.3), 800: (100, 135, 1.3), 1000: (105, 145, 1.3),
        2000: (130, 185, 1.4), 3000: (150, 210, 1.7), 5000: (170, 270, 2.0),
    },
    "tall": {
        50: (38, 70, 0.8), 100: (48, 80, 0.9), 150: (54, 95, 1.0), 250: (60, 120, 1.1),
        400: (70, 130, 1.2), 600: (80, 150, 1.3), 800: (90, 175, 1.3), 1000: (95, 180, 1.3),
        2000: (120, 240, 1.4), 3000: (135, 280, 1.7),
    },
}  # fmt: skip

#: ISO 1773:1997 Table 1, conical (Erlenmeyer) flasks: (body OD at the
#: widest point, neck OD, overall height, minimum wall).
FLASKS: Dict[int, tuple] = {
    25: (42, 22, 75, 0.8), 50: (51, 22, 90, 0.8), 100: (64, 22, 105, 0.8),
    250: (85, 34, 145, 0.9), 500: (105, 34, 180, 0.9), 1000: (131, 42, 220, 1.3),
    2000: (166, 50, 280, 1.5), 3000: (187, 50, 310, 1.8), 5000: (220, 50, 365, 1.8),
}  # fmt: skip

#: ISO 4788:2005 Table 1, Type 1 tall-form cylinders: (overall height h1
#: max, top of scale to top min, internal height to the highest graduation
#: h2 min, subdivision mL, class A error +-mL, class B error +-mL).
CYLINDERS: Dict[int, tuple] = {
    5: (115, 20, 55, 0.1, 0.05, 0.1), 10: (140, 20, 65, 0.2, 0.1, 0.2),
    25: (170, 25, 85, 0.5, 0.25, 0.5), 50: (200, 30, 110, 1, 0.5, 1),
    100: (260, 35, 145, 1, 0.5, 1), 250: (335, 40, 200, 2, 1, 2),
    500: (390, 45, 250, 5, 2.5, 5), 1000: (470, 50, 310, 10, 5, 10),
    2000: (570, 50, 380, 20, 10, 20),
}  # fmt: skip

# --------------------------------------------------------------------------- #
# hardware and enclosures (Estimated envelopes)
# --------------------------------------------------------------------------- #

#: Scissor lab jacks: plate size, min / max height (Estimated, common
#: catalogue sizes).
LAB_JACKS: Dict[str, Dict] = {
    "100 x 100": dict(w=100.0, d=100.0, lo=40.0, hi=155.0),
    "150 x 150": dict(w=150.0, d=150.0, lo=60.0, hi=255.0),
    "200 x 200": dict(w=200.0, d=200.0, lo=75.0, hi=290.0),
    "300 x 300": dict(w=300.0, d=300.0, lo=95.0, hi=380.0),
}

#: Retort stand bases (cast iron): base plate size, rod length (Estimated).
RETORT_STANDS: Dict[str, Dict] = {
    "small": dict(w=150.0, d=100.0, t=10.0, rod=500.0),
    "standard": dict(w=210.0, d=130.0, t=12.0, rod=750.0),
    "large": dict(w=300.0, d=200.0, t=14.0, rod=1000.0),
}

#: Biosafety cabinets (Class II, NSF/ANSI 49 / EN 12469 types): nominal
#: width -> external W x D x H on its stand, work surface height, work zone
#: W x D, front opening height (Estimated from typical 4/5/6 ft cabinets).
BSC: Dict[str, Dict] = {
    "4 ft": dict(
        w=1340.0,
        d=800.0,
        h=2190.0,
        surface=750.0,
        zone_w=1190.0,
        zone_d=580.0,
        opening=200.0,
        inside_h=670.0,
    ),
    "5 ft": dict(
        w=1645.0,
        d=800.0,
        h=2190.0,
        surface=750.0,
        zone_w=1495.0,
        zone_d=580.0,
        opening=200.0,
        inside_h=670.0,
    ),
    "6 ft": dict(
        w=1950.0,
        d=800.0,
        h=2190.0,
        surface=750.0,
        zone_w=1800.0,
        zone_d=580.0,
        opening=200.0,
        inside_h=670.0,
    ),
}

#: Fume cupboards (EN 14175 widths 1200 / 1500 / 1800): external W x D x H
#: with base cabinet, work surface height, sash opening (Estimated).
FUME_HOODS: Dict[str, Dict] = {
    "4 ft": dict(
        w=1200.0,
        d=900.0,
        h=2450.0,
        surface=900.0,
        zone_w=1050.0,
        zone_d=700.0,
        opening=500.0,
        inside_h=1250.0,
    ),
    "5 ft": dict(
        w=1500.0,
        d=900.0,
        h=2450.0,
        surface=900.0,
        zone_w=1350.0,
        zone_d=700.0,
        opening=500.0,
        inside_h=1250.0,
    ),
    "6 ft": dict(
        w=1800.0,
        d=900.0,
        h=2450.0,
        surface=900.0,
        zone_w=1650.0,
        zone_d=700.0,
        opening=500.0,
        inside_h=1250.0,
    ),
}
