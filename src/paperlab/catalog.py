import tomllib
from dataclasses import dataclass
from pathlib import Path

from .errors import PaperLabError


@dataclass(frozen=True)
class PaperSummary:
    slug: str
    title: str
    authors: tuple[str, ...]
    year: int
    supported_claim: str
    source_version: str


def list_papers(project_root: Path) -> tuple[PaperSummary, ...]:
    papers_directory = project_root / "papers"
    summaries = []
    for directory in sorted(papers_directory.iterdir()):
        metadata_path = directory / "paper.toml"
        if not directory.is_dir() or not metadata_path.is_file():
            continue
        try:
            with metadata_path.open("rb") as stream:
                metadata = tomllib.load(stream)
            summary = PaperSummary(
                slug=_required(metadata, "slug", str),
                title=_required(metadata, "title", str),
                authors=tuple(_required(metadata, "authors", list)),
                year=_required(metadata, "year", int),
                supported_claim=_required(metadata, "supported_claim", str),
                source_version=_required(metadata, "source_version", str),
            )
        except (OSError, tomllib.TOMLDecodeError, TypeError, ValueError) as error:
            raise PaperLabError(
                "CONTENT_INVALID", f"cannot load paper metadata from {metadata_path}: {error}"
            ) from error
        if summary.slug != directory.name:
            raise PaperLabError(
                "CONTENT_INVALID", f"paper slug does not match directory: {directory.name}"
            )
        summaries.append(summary)
    return tuple(summaries)


def _required(metadata: dict, key: str, expected_type: type):
    value = metadata.get(key)
    if type(value) is not expected_type:
        raise ValueError(f"{key} must be {expected_type.__name__}")
    return value
