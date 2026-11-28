# cadbuildr-labware

## Summary

Laboratory equipment and fixtures for CADbuildr: ANSI/SLAS microplates, tubes, tube and tip racks, ISO beakers / flasks / cylinders, retort stands, liquid-handler nests and hotels, lab enclosure envelopes. Real geometry, cited standards, `connect`-placed.

## Contents

`pip install cadbuildr-labware`, `import cadbuildr.labware`, library id
`labware`. Every part is real geometry: hollow wells, tubes, tips and glass,
sized from a cited standard or datasheet. Values that are not from a source
are listed under `Estimated:` in the part's docstring.

- **Microplates** (`plates.py`) follow ANSI SLAS 1/2/3/4-2004:
  - the 127.76 x 85.48 mm footprint with 3.18 mm corner radii;
  - short (2.41 mm), medium (6.10 mm) and tall (7.62 mm) bottom flanges, and an A1 corner notch;
  - 6/12/24/48/96/384/1536 wells at the SLAS 4 pitches and A1 offsets (96: 9 mm, 14.38 / 11.24 mm);
  - flat, U or V bottoms in round or square wells, deep-well presets and a lid (`PlateLid`, `PlateWithLid`).

  `well_center(96, "H12", "slas")` returns `(113.38, 74.24)`.
- **Tubes** (`tubes.py`):
  - 1.5 / 2.0 mL Safe-Lock-class microtubes (Eppendorf data sheet), plus `MicroTubeCapEnvelope` for the open-cap envelope;
  - 15 / 50 mL conical tubes, including the self-standing 50 mL;
  - cryovials;
  - ISO 4142 test tubes (12 / 13 / 16 / 18 / 25 mm).
- **Racks** (`racks.py`):
  - `TubeRack` on the SBS footprint, laid out like the Opentrons 24 / 15 / 6-tube racks;
  - `GridTubeRack` on a custom grid;
  - `PrintableTubeRack`, a generator for 3D-printable racks. Its clearances come from stdlib `printed_clearance`, with a lead-in and a conical seat;
  - `LoadedTubeRack`, a rack filled with tubes.
- **Tips** (`tips.py`): 10 / 200 / 1000 uL tips as tapered hollow solids, the 96-position `TipRack` and `LoadedTipRack`.
- **Glassware** (`glassware.py`):
  - ISO 3819 beakers, low and tall form;
  - ISO 1773 conical flasks;
  - ISO 4788 graduated cylinders, with their graduation heights;
  - 90 mm Petri dishes.
- **Hardware** (`hardware.py`):
  - a retort stand: cast base with an M10 socket, a 12.7 mm rod, and a boss head with M8 thumbscrews;
  - `LabJackEnvelope`.
- **Automation** (`automation.py`):
  - `PlateNest` and its risers: an SBS spigot plus a pocket sized to the largest SLAS plate + 0.5 mm, with lead-in;
  - a generic `DeckPlate`;
  - `PlateHotel`, with its pitch checked against the plate stack.
- **Enclosures** (`enclosures.py`): envelopes for 4 / 5 / 6 ft biosafety cabinets and fume cupboards, each with its work-surface height.
- **Checks** (`__checks__`):
  - working volume against well volume;
  - tube-to-rack bore clearance;
  - hotel pitch against the plate (+ lid) stack plus the gripper clearance;
  - the printed rack against the print bed.

  `check()` and `show_dag(...)["checks"]` collect these checks.
- **Demos**: `LiquidHandlerDeck` (tip racks, plates and tube racks on nests on a 2 x 3 deck, all placed by `connect`) and `PrintableRack50mL` (a 4 x 6 printable rack holding 24 tubes of 50 mL).

```python
from cadbuildr.foundation import show
from cadbuildr.labware import Microplate, LiquidHandlerDeck

plate = Microplate(format=384, section="square", well=3.63, depth=11.43, working_volume=100)
assert plate.check() == []
show(LiquidHandlerDeck())
```

```bash
python -m cadbuildr.foundation.library manifest cadbuildr.labware
echo '{"item": "labware:Beaker", "inputs": {"form": "tall", "capacity": 600}}' | python -m cadbuildr.foundation.library eval
```

Agent recipes: [`SKILL.md`](SKILL.md) (mirror:
`threepointo/skills/libraries/cadbuildr_labware.md`). Content plan:
`docs/specs/plan_library-content_00003/packages/labware.md`.

## Tags

cad, python, library, labware, laboratory, microplate, sbs, slas, lab-automation, glassware, 3d-printing

## Status

yellow

## Guidelines

- Numbers come from a cited standard (named in the docstring); the rest is listed as `Estimated:`.
- Every part keeps a closed-form `solid_volume`; tests compare it with kernel-mesh volumes.
- Bind an interface to everything that mates and place it with `connect`, never with transforms.
- Name a keep-out `...Envelope`; envelopes have no mass and no BOM line.
- Bad inputs raise named errors (`UnknownSize`, `OutOfRange`, `FitError`, `UnsupportedWellShape`).
- Design rules go in `__checks__`; never override `check()`.
- Stay self-contained (foundation + stdlib only) so the folder can move to its own repository.

## Dependencies

### Upstream

- py/packages/cadbuildr/foundation
- py/packages/cadbuildr/stdlib

### Downstream

- (none)
