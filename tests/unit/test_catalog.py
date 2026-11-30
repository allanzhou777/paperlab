from pathlib import Path

from paperlab.catalog import list_papers

ROOT = Path(__file__).resolve().parents[2]


def test_catalog_discovers_committed_paper_packs() -> None:
    papers = list_papers(ROOT)

    assert [paper.slug for paper in papers] == ["transformer-attention"]
    assert papers[0].title == "Attention Is All You Need"
    assert papers[0].year == 2017
