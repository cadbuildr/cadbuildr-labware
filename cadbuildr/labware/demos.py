"""Demo assemblies: a liquid-handler deck layout. (The printable 4 x 6
rack for 50 mL tubes is :class:`cadbuildr.labware.racks.PrintableRack50mL`.)"""

from __future__ import annotations

from cadbuildr.foundation import Assembly
from cadbuildr.foundation.library import OneOf, assembly

from .automation import DeckPlate, PlateNest
from .plates import Microplate, PlateWithLid, _preset
from .racks import LoadedTubeRack
from .tips import LoadedTipRack, TipRack

__all__ = ["LiquidHandlerDeck"]

TIP_LOADS = {"full": 96, "half": 48, "none": 0}


@assembly(
    category="Labware/Demos",
    name="Liquid-handler deck layout",
    standard="ANSI SLAS 1-4-2004 labware on a generic 2 x 3 SBS deck",
    configurations={
        "Full tips": {"tips": "full"},
        "Empty tip racks (light)": {"tips": "none"},
    },
)
class LiquidHandlerDeck(Assembly):
    """Demo deck: a 2 x 3 SBS deck plate with a plate nest in every
    position and, on the nests, a 200 uL and a 1000 uL tip rack, a lidded
    96-well plate, a 384-well plate, a rack of 24 x 1.5 mL tubes and a rack
    of 6 x 50 mL conical tubes. Everything is placed by ``connect``
    (footprint on seat, tip on hole, tube on bore), so ``check()`` covers
    every fit.

    Args:
        tips: tips in the racks (``full`` 96, ``half`` 48, ``none``).
    """

    def __init__(self, tips: OneOf[TIP_LOADS] = "full"):
        n = TIP_LOADS[tips] if tips in TIP_LOADS else 96
        self.deck = DeckPlate(2, 3)
        self.ground(self.deck)
        self.nests = {}
        for pos in self.deck.positions:
            nest = PlateNest(12.0)
            self.connect(nest.interface("bottom"), self.deck.interface(pos))
            self.nests[pos] = nest
        self.tips200 = LoadedTipRack("200 uL", n) if n else TipRack("200 uL")
        self.tips1000 = LoadedTipRack("1000 uL", n) if n else TipRack("1000 uL")
        self.plate96 = PlateWithLid("96 well flat (360 uL)")
        self.plate384 = Microplate(**_preset("384 well flat (112 uL)"))
        self.micro = LoadedTubeRack("1.5 mL micro")
        self.conical = LoadedTubeRack("50 mL conical")
        layout = {
            "pos_A1": self.tips200,
            "pos_A2": self.tips1000,
            "pos_A3": self.plate96,
            "pos_B1": self.plate384,
            "pos_B2": self.micro,
            "pos_B3": self.conical,
        }
        for pos, item in layout.items():
            self.connect(item.interface("bottom"), self.nests[pos].interface("seat"))
