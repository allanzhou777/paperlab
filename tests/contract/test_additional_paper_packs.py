import tomllib
from pathlib import Path

import pytest

from paperlab.content import load_study_content
from paperlab.contract import load_contract

ROOT = Path(__file__).resolve().parents[2]
PACKS = {
    "bahdanau-attention": ("bahdanau-2014-alignment", "uniform-alignment"),
    "neural-turing-machine": ("graves-2014-ntm", "no-sharpening"),
    "resnet-residual": ("he-2015-resnet", "missing-shortcut"),
}


def test_catalog_local_pack_links_resolve_to_matching_metadata() -> None:
    with (ROOT / "catalogs" / "aman-top-30-2026-11-20.toml").open("rb") as stream:
        catalog = tomllib.load(stream)
    linked = {
        item["id"]: item["local_pack"] for item in catalog["resource"] if "local_pack" in item
    }

    assert len(linked) == 4
    for resource_id, slug in linked.items():
        with (ROOT / "papers" / slug / "paper.toml").open("rb") as stream:
            paper = tomllib.load(stream)
        assert paper["catalog_resource_id"] == resource_id


@pytest.mark.parametrize(("slug", "identity"), PACKS.items())
def test_additional_pack_has_complete_study_and_two_oracles(
    slug: str, identity: tuple[str, str]
) -> None:
    paper_id, mutant_id = identity
    study = load_study_content(ROOT, slug)

    assert study.paper_id == paper_id
    assert study.demo_challenge == mutant_id
    assert len(study.questions) == 12
    assert sum(question.answer_type == "prediction" for question in study.questions) == 1
    assert load_contract(ROOT, slug, "public").paper_id == paper_id
    assert load_contract(ROOT, slug, "challenge").paper_id == paper_id
    assert load_contract(ROOT, slug, "public", mutant_id).implementation_id == mutant_id
