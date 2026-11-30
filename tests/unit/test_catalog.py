from pathlib import Path

from paperlab.catalog import list_papers

ROOT = Path(__file__).resolve().parents[2]


def test_catalog_discovers_committed_paper_packs() -> None:
    papers = list_papers(ROOT)

    assert [paper.slug for paper in papers] == [
        "bahdanau-attention",
        "neural-turing-machine",
        "resnet-residual",
        "transformer-attention",
    ]
    transformer = next(paper for paper in papers if paper.slug == "transformer-attention")
    assert transformer.title == "Attention Is All You Need"
    assert transformer.year == 2017
