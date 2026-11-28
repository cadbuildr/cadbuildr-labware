---
name: cadbuildr-labware
description: Model laboratory equipment with cadbuildr.labware. Covers ANSI/SLAS microplates (6-1536 wells, flat/U/V, deep-well, lids, SLAS 4 well positions), microcentrifuge / conical / cryo / test tubes, SBS, custom and 3D-printable tube racks, pipette tips and tip racks, ISO 3819 beakers, ISO 1773 Erlenmeyer flasks, ISO 4788 graduated cylinders, Petri dishes, retort stands, lab-jack and biosafety-cabinet / fume-hood envelopes, plate nests, liquid-handler decks and plate hotels, all placed with connect(). check() covers well volume, tube fit, hotel pitch and print bed.
---

# cadbuildr-labware

Use this library whenever a design holds, racks, moves or encloses lab
consumables. Never draw a plate as a box with holes and never guess a well
position: the library has the ANSI/SLAS footprint, the flange and the SLAS 4
grid, and it binds the interfaces nests, racks and decks mate with. It needs
`cadbuildr-foundation` and `cadbuildr-stdlib`.

```python
from cadbuildr.foundation import show
from cadbuildr.labware import Microplate, LiquidHandlerDeck, well_center

plate = Microplate(format=96, bottom="U", working_volume=250)   # SLAS footprint, U wells
well_center(96, "H12", "slas")     # (113.38, 74.24): from the left / top outside edges
plate.well_center("A1")            # plate frame: origin at the footprint centre, row A at +Y
print(plate.check())               # [] or labware.well_volume / labware.well_fill
show(LiquidHandlerDeck())          # tip racks, plates, tube racks on nests on a 2 x 3 deck
```

## Microplates

`Microplate(format, section, bottom, well, depth, height, flange, working_volume)`
takes these inputs:

| Input | Values |
|---|---|
| `format` | 6, 12, 24, 48, 96, 384, 1536 |
| `section` | `round`, `square` |
| `bottom` | `flat`, `U` (round only), `V` |
| `flange` | `short` 2.41, `medium` 6.10, `tall` 7.62 mm |

Named presets are in `PLATES`. They include:

- `"96 well flat (360 uL)"` and `"384 well flat (112 uL)"`;
- `"1536 well flat (12 uL)"`;
- `"96 deep well (2 mL, V)"` and `"96 deep well (1.2 mL, U)"`.

Use a preset with `Microplate(**cadbuildr.labware.plates._preset(name))`, or
pick one in the viewer.

Interfaces:

- `bottom` is `SBSFootprint`;
- `top` is `PlateTop`, where a lid goes;
- anchors `well_A1`, `well_A12`, `well_H1` and `well_H12` sit on the well bottoms.

Other helpers:

- `PlateLid()` and `PlateWithLid(plate)`.
- `well_volume_ul(section, bottom, size, depth)` returns the geometric well volume.

## Tubes, racks, tips

Tubes are hollow, with their caps closed:

- `MicroTube("1.5 mL")`, plus `MicroTubeCapEnvelope` for the open cap;
- `ConicalTube("15 mL" | "50 mL" | "50 mL self-standing")`;
- `Cryovial`;
- `TestTube("16 x 100")`.

Each tube has `base`, a `TubeBase` interface at the bottom tip.

| Rack | Notes |
|---|---|
| `TubeRack(tube, clearance=0.6)` | SBS footprint, standard grid per tube |
| `GridTubeRack(tube, rows, cols, pitch)` | custom grid |
| `PrintableTubeRack(tube, rows, cols, fit="sliding", process="FDM")` | 3D-printable |
| `LoadedTubeRack(tube, count)` / `PrintableRack50mL()` | racks filled with tubes |

Every rack position is `pos_<A1>`, a `TubeBore` interface.

```python
from cadbuildr.foundation import Assembly
from cadbuildr.labware import TubeRack, ConicalTube

class MyRack(Assembly):
    def __init__(self):
        rack = TubeRack("50 mL conical")
        self.ground(rack)
        self.connect(ConicalTube("50 mL").interface("base"), rack.interface("pos_A1"))
```

A tube that does not fit its bore raises `IncompatibleInterfaces`. Bore
clearance problems show up in `check()`:

- `labware.tube_fit` (error);
- `labware.tube_tight` / `labware.tube_loose` (warning).

`PipetteTip("10 uL" | "200 uL" | "1000 uL")` hangs by its `shoulder` on a
`TipRack(volume)` hole `tip_<A1>`. `LoadedTipRack(volume, count)` fills a rack.

## Glassware and bench hardware

- `Beaker("low" | "tall", capacity)` follows the ISO 3819 table and has a spout.
- `ErlenmeyerFlask(capacity)` follows ISO 1773 Table 1. `volume_to_neck()` is
  at least the nominal capacity.
- `GraduatedCylinder(capacity, "A" | "B")` follows ISO 4788 Type 1a:
  - `graduation_z(ml)` gives the height of a graduation;
  - `max_error_ml` gives the class error.
- `PetriDish()` is 90 mm: a base and a lid on vent ribs.
- Every vessel stands on a `BenchTop` through its `base` interface
  (`BenchFoot`, planar joint). `vessel.volume_to(z)` gives the fill volume.
- `RetortStand(size, boss_height)` is a base, a Ø12.7 rod and a boss head. The
  boss head slides on the rod. Use `LabJackEnvelope(size, height)` for a jack.

## Automation and enclosures

| Item | What it is |
|---|---|
| `PlateNest(height)` | SBS spigot below, pocket for the largest SLAS plate + 0.5 mm above (lead-in); `seat` is `SBSSeat` |
| `DeckPlate(rows, cols)` | positions `pos_A1` ... |
| `PlateHotel(levels, pitch=0, plate, lid, clearance)` | `pitch=0` picks the smallest pitch the plate stack fits |
| `BiosafetyCabinetEnvelope("4 ft"/"5 ft"/"6 ft")` | work surface at 750 mm |
| `FumeHoodEnvelope(...)` | work surface at 900 mm |

`PlateHotel.check()` reports `labware.hotel_pitch` (error) or
`labware.hotel_gripper` (warning). The envelopes are envelopes only: no mass,
no BOM line.

## Rules

- Place labware with `connect`: a footprint on a seat, a tube in a bore, a tip
  in a hole. Do not place it with transforms.
- For an optical table, a breadboard or posts, use `cadbuildr.optics`. This
  library does not duplicate them.
- Bad inputs raise named errors: `UnknownSize`, `OutOfRange`, `FitError`,
  `UnsupportedWellShape`.
