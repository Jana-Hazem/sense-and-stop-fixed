"""Repository-integrity checks: catch broken paths after renames or moves."""
import csv
import pathlib
import re

import pytest
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
LOCAL_PREFIXES = ("results/", "data/", "src/", "scripts/", "configs/", "docs/", "reports/")


def _walk(node):
    if isinstance(node, dict):
        for value in node.values():
            yield from _walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from _walk(value)
    else:
        yield node


def test_required_files_exist():
    for name in ["README.md", "LICENSE", "CITATION.cff", "requirements.txt", "run_pipeline.py"]:
        assert (ROOT / name).is_file(), f"missing {name}"


def test_citation_is_filled_in():
    data = yaml.safe_load((ROOT / "CITATION.cff").read_text(encoding="utf-8"))
    assert data and data.get("cff-version")
    assert data.get("title")
    assert data.get("authors")


@pytest.mark.parametrize("cfg", sorted((ROOT / "configs").glob("*.yaml")), ids=lambda p: p.name)
def test_config_results_folders_exist(cfg):
    """A config pointing at results/<X>/... needs results/<X> to exist."""
    data = yaml.safe_load(cfg.read_text(encoding="utf-8"))
    bad = []
    for value in _walk(data):
        if isinstance(value, str) and value.startswith("results/"):
            top = ROOT / "results" / value.split("/")[1]
            if not top.is_dir():
                bad.append(value)
    assert not bad, f"{cfg.name} points to missing results folders: {bad}"


def _index_paths(row):
    """Yield each path in a CSV row; cells may hold several paths separated by ';'."""
    for cell in row:
        for part in cell.split(";"):
            part = part.strip()
            if part.startswith(LOCAL_PREFIXES):
                yield part


def test_figure_index_paths_exist():
    index = ROOT / "results" / "figure_index.csv"
    missing = []
    with index.open(newline="", encoding="utf-8") as handle:
        for row in csv.reader(handle):
            for path in _index_paths(row):
                if path.startswith("data/raw/"):
                    continue  # original recordings are intentionally not committed
                if "*" in path:
                    found = any(ROOT.glob(path))
                else:
                    found = (ROOT / path).exists()
                if not found:
                    missing.append(path)
    assert not missing, f"figure_index.csv references missing paths: {missing}"


def test_readme_local_links_exist():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    links = set(re.findall(r"(?:tree|blob)/main/([^)\s#]+)", text))
    links |= set(re.findall(r"\]\(((?:results|docs|reports|data)/[^)\s#]+)\)", text))
    missing = [l for l in sorted(links) if not (ROOT / l.rstrip("/")).exists()]
    assert not missing, f"README links to missing paths: {missing}"
