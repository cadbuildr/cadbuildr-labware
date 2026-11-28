"""Manifest, discovery and "every documented configuration builds"."""

import pytest

from cadbuildr.foundation.dag_utils import show_dag
from cadbuildr.foundation.library import get_manifest
from cadbuildr.foundation.library.evaluate import evaluate
from cadbuildr.foundation.library.registry import discover, items

import cadbuildr.labware as lw

discover("cadbuildr.labware")
MANIFEST = get_manifest("cadbuildr.labware")
ITEMS = {i["cls"]: i for i in MANIFEST["items"]}
EXPECTED = {
    "Microplate", "PlateLid", "PlateWithLid", "MicroTube", "MicroTubeCapEnvelope", "ConicalTube",
    "Cryovial", "TestTube", "TubeRack", "GridTubeRack", "PrintableTubeRack", "LoadedTubeRack",
    "PrintableRack50mL", "PipetteTip", "TipRack", "LoadedTipRack", "Beaker", "ErlenmeyerFlask",
    "GraduatedCylinder", "PetriDish", "PetriDishBase", "PetriDishLid", "RetortStand",
    "RetortStandBase", "SupportRod", "BossHead", "ThumbScrew", "LabJackEnvelope", "PlateNest",
    "DeckPlate", "PlateHotel", "BiosafetyCabinetEnvelope", "FumeHoodEnvelope", "LiquidHandlerDeck",
}  # fmt: skip


def errors(issues):
    return [i for i in issues if i["severity"] == "error"]


def test_manifest_lists_every_item_without_errors():
    assert "errors" not in MANIFEST
    assert EXPECTED == set(ITEMS)
    assert MANIFEST["toolbar"]["tab"] == "Lab"
    listed = {i for s in MANIFEST["toolbar"]["sections"] for i in s["items"]}
    assert listed == {i["id"] for i in MANIFEST["items"]}
    assert all(i["id"].startswith("labware:") for i in MANIFEST["items"])


def test_manifest_interfaces():
    types = lambda cls: sorted(
        {i["type"] for i in ITEMS[cls]["interfaces"]}
    )  # noqa: E731
    assert types("Microplate") == ["PlateTop", "SBSFootprint"]
    assert types("TubeRack") == ["SBSFootprint", "TubeBore"]
    assert types("TipRack") == ["SBSFootprint", "TipHole"]
    assert types("PlateNest") == ["SBSFootprint", "SBSSeat"]
    assert types("PipetteTip") == ["TipShoulder"]
    assert types("SupportRod") == ["RodFoot", "StandRod"]
    assert types("BossHead") == ["RodBoss", "ScrewHole"]
    assert types("Beaker") == ["BenchFoot"]


def test_every_item_is_documented_with_a_standard():
    for cls in EXPECTED:
        obj = getattr(lw, cls)
        assert obj.__doc__ and len(obj.__doc__) > 80, cls
        assert ITEMS[cls].get("standard"), cls


@pytest.mark.parametrize("cls", sorted(EXPECTED))
def test_default_builds_a_clean_dag(cls):
    obj = getattr(lw, cls)()
    dag = show_dag(obj)
    assert dag["DAG"]
    assert [c for c in dag.get("checks", []) if c["severity"] != "info"] == []


CONFIGS = [
    (cls, name, inputs)
    for cls, item in sorted(ITEMS.items())
    for name, inputs in (
        (c["name"], c["values"]) for c in item.get("configurations", [])
    )
    if cls not in ("LiquidHandlerDeck", "LoadedTipRack")
]


@pytest.mark.parametrize(
    "cls,name,inputs", CONFIGS, ids=[f"{c}:{n}" for c, n, _ in CONFIGS]
)
def test_every_configuration_builds(cls, name, inputs):
    obj = getattr(lw, cls)(**inputs)
    if hasattr(obj, "volume_mm3"):
        assert obj.volume_mm3() > 0
    assert errors(obj.check()) == []


@pytest.mark.parametrize(
    "item,inputs",
    [
        (
            "labware:Microplate",
            {"format": 384, "section": "square", "well": 3.63, "depth": 11.43},
        ),
        ("labware:Beaker", {"form": "tall", "capacity": 600}),
        ("labware:PrintableTubeRack", {"tube": "15 mL conical", "rows": 3, "cols": 5}),
        ("labware:LoadedTipRack", {"volume": "10 uL", "count": 8}),
        ("labware:FumeHoodEnvelope", {"width": "6 ft"}),
    ],
)
def test_eval(item, inputs):
    result = evaluate({"item": item, "inputs": inputs})
    assert result["ok"], result


def test_registry_items_belong_to_labware():
    mine = [i for i in items("cadbuildr.labware")]
    assert {i.cls for i in mine} == EXPECTED
    assert {i.library_id for i in mine} == {"labware"}


def test_bom_records():
    rec = lw.Beaker("low", 250).__bom__()
    assert rec["standard"] == "ISO 3819:1985" and rec["material"] == "borosilicate 3.3"
    assert 0.05 < rec["mass_kg"] < 0.1  # 27.5 cm3 of borosilicate 3.3 (2.23 g/cm3)
    env = lw.BiosafetyCabinetEnvelope().__bom__()
    assert env["envelope"] is True and env["quantity"] == 0 and env["mass_kg"] is None
    alu = lw.PlateNest().__bom__()
    assert alu["mass_kg"] == pytest.approx(
        lw.PlateNest().volume_mm3() * 2.7e-6, rel=1e-3
    )
