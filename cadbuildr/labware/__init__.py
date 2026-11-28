"""cadbuildr-labware: laboratory equipment and fixtures.

* ANSI/SLAS microplates, 6 to 1536 wells, flat / U / V, round / square,
  deep-well, and lids (:mod:`.plates`); well positions per SLAS 4.
* Tubes (:mod:`.tubes`): 1.5 / 2.0 mL microtubes, 15 / 50 mL conicals,
  cryovials, ISO 4142 test tubes, the microtube open-cap envelope.
* Tube racks (:mod:`.racks`): SBS-footprint, custom-grid and a
  3D-printable rack generator; pipette tips and 96 tip racks (:mod:`.tips`).
* Glassware (:mod:`.glassware`): ISO 3819 beakers, ISO 1773 conical
  flasks, ISO 4788 graduated cylinders, 90 mm Petri dishes.
* Bench hardware (:mod:`.hardware`): retort stand with boss head, lab-jack
  envelopes; automation fixtures (:mod:`.automation`): nests / risers, a
  deck plate, plate hotels; enclosure envelopes (:mod:`.enclosures`).

Everything that mates binds an interface (:mod:`.interfaces`), so
``assembly.connect(plate.interface("bottom"), nest.interface("seat"))``
places it and ``check()`` validates the fit; ``__checks__`` add the well
volume, tube-to-rack fit, hotel pitch and print-bed checks.
"""

from . import interfaces  # noqa: F401  (registers the labware mate rules)
from .automation import DeckPlate, PlateHotel, PlateNest, pocket_size, stack_height
from .demos import LiquidHandlerDeck
from .enclosures import BiosafetyCabinetEnvelope, FumeHoodEnvelope
from .errors import (
    FitError,
    LabwareError,
    OutOfRange,
    UnknownSize,
    UnsupportedWellShape,
)
from .glassware import (
    Beaker,
    ErlenmeyerFlask,
    GraduatedCylinder,
    PetriDish,
    PetriDishBase,
    PetriDishLid,
)
from .hardware import (
    BossHead,
    LabJackEnvelope,
    RetortStand,
    RetortStandBase,
    SupportRod,
    ThumbScrew,
)
from .interfaces import (
    BenchFoot,
    BenchTop,
    PlateLidSkirt,
    PlateTop,
    RodBoss,
    RodFoot,
    RodSocket,
    SBSFootprint,
    SBSSeat,
    StandRod,
    TipHole,
    TipShoulder,
    TubeBase,
    TubeBore,
)
from .plates import (
    Microplate,
    PlateLid,
    PlateWithLid,
    well_center,
    well_positions,
    well_volume_ul,
)
from .racks import (
    GridTubeRack,
    LoadedTubeRack,
    PrintableRack50mL,
    PrintableTubeRack,
    TubeRack,
    bore_fit_issues,
)
from .tables import FLANGES, FORMATS, PLATES, SLAS, TUBE_KINDS
from .tips import LoadedTipRack, PipetteTip, TipRack
from .tubes import (
    ConicalTube,
    Cryovial,
    MicroTube,
    MicroTubeCapEnvelope,
    TestTube,
    tube_for,
)

LIBRARY_ID = "labware"
LIBRARY_NAME = "Labware"
LIBRARY_TAB = "Lab"

TOOLBAR = {
    "tab": LIBRARY_TAB,
    "sections": [
        {
            "id": "plates",
            "label": "Microplates",
            "items": ["Microplate", "PlateLid", "PlateWithLid"],
        },
        {
            "id": "tubes",
            "label": "Tubes",
            "items": [
                "MicroTube",
                "ConicalTube",
                "Cryovial",
                "TestTube",
                "MicroTubeCapEnvelope",
            ],
        },
        {
            "id": "racks",
            "label": "Racks",
            "items": [
                "TubeRack",
                "GridTubeRack",
                "PrintableTubeRack",
                "LoadedTubeRack",
            ],
        },
        {
            "id": "tips",
            "label": "Tips",
            "items": ["PipetteTip", "TipRack", "LoadedTipRack"],
        },
        {
            "id": "glassware",
            "label": "Glassware",
            "items": [
                "Beaker",
                "ErlenmeyerFlask",
                "GraduatedCylinder",
                "PetriDish",
                "PetriDishBase",
                "PetriDishLid",
            ],
        },
        {
            "id": "hardware",
            "label": "Hardware",
            "items": [
                "RetortStand",
                "RetortStandBase",
                "SupportRod",
                "BossHead",
                "ThumbScrew",
                "LabJackEnvelope",
            ],
        },
        {
            "id": "automation",
            "label": "Automation",
            "items": ["PlateNest", "DeckPlate", "PlateHotel"],
        },
        {
            "id": "enclosures",
            "label": "Enclosures",
            "items": ["BiosafetyCabinetEnvelope", "FumeHoodEnvelope"],
        },
        {
            "id": "demos",
            "label": "Demos",
            "items": ["LiquidHandlerDeck", "PrintableRack50mL"],
        },
    ],
}

__all__ = [
    "BenchFoot",
    "BenchTop",
    "Beaker",
    "BiosafetyCabinetEnvelope",
    "BossHead",
    "ConicalTube",
    "Cryovial",
    "DeckPlate",
    "ErlenmeyerFlask",
    "FLANGES",
    "FORMATS",
    "FitError",
    "FumeHoodEnvelope",
    "GraduatedCylinder",
    "GridTubeRack",
    "LabJackEnvelope",
    "LabwareError",
    "LiquidHandlerDeck",
    "LoadedTipRack",
    "LoadedTubeRack",
    "MicroTube",
    "MicroTubeCapEnvelope",
    "Microplate",
    "OutOfRange",
    "PLATES",
    "PetriDish",
    "PetriDishBase",
    "PetriDishLid",
    "PipetteTip",
    "PlateHotel",
    "PlateLid",
    "PlateLidSkirt",
    "PlateNest",
    "PlateTop",
    "PlateWithLid",
    "PrintableRack50mL",
    "PrintableTubeRack",
    "RetortStand",
    "RetortStandBase",
    "RodBoss",
    "RodFoot",
    "RodSocket",
    "SBSFootprint",
    "SBSSeat",
    "SLAS",
    "StandRod",
    "SupportRod",
    "TUBE_KINDS",
    "TestTube",
    "ThumbScrew",
    "TipHole",
    "TipRack",
    "TipShoulder",
    "TubeBase",
    "TubeBore",
    "TubeRack",
    "UnknownSize",
    "UnsupportedWellShape",
    "bore_fit_issues",
    "pocket_size",
    "stack_height",
    "tube_for",
    "well_center",
    "well_positions",
    "well_volume_ul",
]
