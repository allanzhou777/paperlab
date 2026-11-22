import json
import math
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACK = ROOT / "papers" / "transformer-attention"


def load_toml(path: Path) -> dict:
    with path.open("rb") as stream:
        return tomllib.load(stream)


def test_catalog_and_curriculum_are_consistent() -> None:
    catalog = load_toml(ROOT / "catalogs" / "aman-top-30-2026-11-20.toml")
    resources = catalog["resource"]
    ids = [resource["id"] for resource in resources]

    assert catalog["visible_entry_count"] == 26
    assert len(resources) == catalog["visible_entry_count"]
    assert len(ids) == len(set(ids))
    assert "authenticated" in catalog["provenance_note"]

    curriculum = load_toml(ROOT / "curricula" / "foundational-default.toml")
    referenced = {
        resource_id for phase in curriculum["phase"] for resource_id in phase["resources"]
    }
    assert referenced == set(ids)
    for edge in curriculum["prerequisite"]:
        assert edge["resource"] in ids
        assert set(edge["requires"]) <= set(ids)


def test_paper_contract_points_only_to_gate0_artifacts() -> None:
    paper = load_toml(PACK / "paper.toml")
    assert paper["id"] == "vaswani-2017-transformer"
    assert paper["source_version"] == "arXiv:1706.03762v7"
    assert paper["demonstration_class"] == "mechanism_oracle"
    assert len(paper["non_claims"]) >= 4

    for relative_path in paper["source"].values():
        assert (PACK / relative_path).is_file()
    for relative_path in paper["study"].values():
        assert (PACK / relative_path).is_file()
    for relative_path in paper["lab"].values():
        assert (PACK / relative_path).is_file()


def test_fixtures_are_finite_and_asymmetric() -> None:
    for fixture_id, size in (("public", 2), ("challenge", 3)):
        fixture = json.loads((PACK / "lab" / "fixtures" / f"{fixture_id}.json").read_text())
        assert fixture["id"] == fixture_id
        assert fixture["d_k"] == 2
        assert len(fixture["q"]) == len(fixture["k"]) == len(fixture["v"]) == size
        assert all(
            math.isfinite(value)
            for name in ("q", "k", "v")
            for row in fixture[name]
            for value in row
        )

    public = json.loads((PACK / "lab" / "fixtures" / "public.json").read_text())
    challenge = json.loads((PACK / "lab" / "fixtures" / "challenge.json").read_text())
    assert public["q"] != public["k"]
    assert challenge["q"] != challenge["k"]


def test_reproduction_targets_equal_independent_oracle() -> None:
    contract = load_toml(PACK / "lab" / "repro.toml")
    expected = json.loads((PACK / contract["oracle"]).read_text())["fixtures"]
    fixture_ids = {fixture["id"] for fixture in contract["fixture"]}

    assert contract["executor"] == "python-script"
    assert contract["trust_boundary"] == "committed-pack-local-python"
    assert fixture_ids == set(expected)
    assert (PACK / contract["script"]).is_file()
    mutant_ids = {mutant["id"] for mutant in contract["mutant"]}
    assert mutant_ids == {
        "missing-scale",
        "wrong-softmax-axis",
        "wrong-product",
        "mask-after-softmax",
        "missing-mask",
    }
    assert all((PACK / mutant["script"]).is_file() for mutant in contract["mutant"])

    actual = {fixture_id: {} for fixture_id in fixture_ids}
    for comparison in contract["comparison"]:
        actual[comparison["fixture"]][comparison["metric"]] = comparison["target"]

    assert actual == expected
    assert all(
        math.isfinite(value)
        for fixture_metrics in expected.values()
        for value in fixture_metrics.values()
    )
