"""Shared part behaviour: catalogue facts (standard, material, estimated
values), the closed-form volume every part keeps, mass and the ``__bom__``
record, and the envelope base class."""

from __future__ import annotations

from typing import Any, ClassVar, Dict, List, Optional, Sequence

from cadbuildr.foundation import Part

from . import _geom as g

__all__ = ["COLORS", "DENSITY", "Envelope", "LabPart", "density_of"]

COLORS = {
    "polystyrene": "#e9eef2",
    "polypropylene": "#f3efe2",
    "tip": "#f4f1e6",
    "glass": "#cfe8f2",
    "aluminium": "#c7ccd1",
    "anodized": "#3a3f45",
    "cast iron": "#3d4248",
    "steel": "#9aa0a6",
    "printed": "#4f8fc0",
    "envelope": "#e0a030",
    "cap blue": "#2f6fb5",
    "cap orange": "#e07b39",
}

#: kg/m3 of the lab materials stdlib's material table does not list.
#: Polystyrene / polypropylene: ISO 1183 typical; borosilicate 3.3: ISO 3585.
DENSITY = {
    "polystyrene": 1050.0,
    "polypropylene": 900.0,
    "borosilicate 3.3": 2230.0,
    "cast iron": 7200.0,
}

#: Our material names -> stdlib.standards.materials keys.
_STDLIB = {
    "aluminium 6061": "6061_t6",
    "stainless 304": "stainless_304",
    "steel": "s235",
    "PLA": "pla",
    "PETG": "petg",
    "polycarbonate": "pc",
}


def density_of(material: str) -> float:
    """kg/m3 of ``material``: stdlib's material table when it has it."""
    key = _STDLIB.get(material)
    if key is not None:
        from cadbuildr.stdlib.standards import material as std_material

        return float(std_material(key).density)
    return float(DENSITY.get(material, 1000.0))


class LabPart(Part):
    """Base of every labware part: call :meth:`_setup` first in ``__init__``."""

    is_envelope: ClassVar[bool] = False

    def _setup(
        self,
        *,
        standard: str,
        material: str,
        estimated: Sequence[str] = (),
        compatible: Optional[str] = None,
    ) -> None:
        self.standard = standard
        self.material_name = material
        self.estimated: List[str] = list(estimated)
        self.compatible = compatible
        self.solid_volume = 0.0

    def _anchor(self, name: str, at, z_axis=(0, 0, 1), x_axis=None):
        return g.anchor(self, name, at, z_axis, x_axis)

    # -- quantities ----------------------------------------------------- #
    def volume_mm3(self) -> float:
        """Closed-form solid volume (mm3) of the modelled geometry."""
        return float(self.solid_volume)

    def mass_kg(self) -> float:
        return self.volume_mm3() * 1e-9 * density_of(self.material_name)

    def describe(self) -> str:
        return type(self).__name__

    def __bom__(self) -> Dict[str, Any]:
        record: Dict[str, Any] = {
            "name": type(self).__name__,
            "description": self.describe(),
            "standard": self.standard,
            "material": self.material_name,
            "quantity": 1,
            "mass_kg": round(self.mass_kg(), 4),
            "mass_source": "computed",
        }
        if self.compatible:
            record["compatible_with"] = self.compatible
        if self.estimated:
            record["estimated"] = list(self.estimated)
        return record


class Envelope(LabPart):
    """A keep-out / layout envelope, not a model of the real object: named
    ``...Envelope``, painted amber, no mass, excluded from the BOM."""

    is_envelope: ClassVar[bool] = True

    def mass_kg(self) -> float:
        return 0.0

    def __bom__(self) -> Dict[str, Any]:
        record = super().__bom__()
        record.update(quantity=0, mass_kg=None, mass_source=None, envelope=True)
        return record
