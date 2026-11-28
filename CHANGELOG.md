# Changelog

All notable changes to `cadbuildr-labware` are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## [0.1.0] - 2026-11-28

### Added

- ANSI/SLAS microplates:
  - 6 to 1536 wells; flat, U or V bottoms; round or square sections; deep-well presets;
  - SLAS 3 flanges and the A1 notch;
  - `well_center` / `well_positions` (SLAS 4);
  - `PlateLid` and `PlateWithLid`.
- Tubes: `MicroTube` (1.5 / 2.0 mL), `MicroTubeCapEnvelope`, `ConicalTube` (15 / 50 mL, self-standing), `Cryovial`, `TestTube` (ISO 4142).
- Racks:
  - `TubeRack` (SBS footprint) and `GridTubeRack`;
  - the `PrintableTubeRack` generator, using stdlib printed clearances;
  - `LoadedTubeRack` and `PrintableRack50mL`.
- Pipette tips (10 / 200 / 1000 uL), `TipRack` and `LoadedTipRack`.
- Glassware: `Beaker` (ISO 3819), `ErlenmeyerFlask` (ISO 1773), `GraduatedCylinder` (ISO 4788), and the 90 mm `PetriDish`, `PetriDishBase` and `PetriDishLid`.
- Hardware: `RetortStand`, `RetortStandBase`, `SupportRod`, `BossHead`, `ThumbScrew` and `LabJackEnvelope`.
- Automation: `PlateNest` and its risers, `DeckPlate`, and `PlateHotel`.
- Envelopes: `BiosafetyCabinetEnvelope` and `FumeHoodEnvelope`.
- Interfaces and mate rules: `SBSFootprint`/`SBSSeat`, `PlateTop`/`PlateLidSkirt`, `TubeBase`/`TubeBore`, `TipShoulder`/`TipHole`, `StandRod`/`RodBoss`, `RodFoot`/`RodSocket`, and `BenchFoot`/`BenchTop`.
- Checks: well working volume, tube-to-rack fit, hotel pitch and the print bed.
- Demo: `LiquidHandlerDeck`.
