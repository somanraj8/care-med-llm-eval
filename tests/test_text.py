from tests.conftest import ROOT

SKIP_DIRS = {".git", ".pytest_cache", ".ruff_cache", "__pycache__", ".venv"}
FORBIDDEN = ("\u2014", "\u2013")


def test_no_em_or_en_dashes_in_the_repo():
    offenders = []
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.suffix in {".png", ".svg"} and path.name == "chart.svg":
            text = path.read_text(encoding="utf-8")
        else:
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
        for mark in FORBIDDEN:
            if mark in text:
                offenders.append("%s contains %r" % (path.relative_to(ROOT), mark))
                break
    assert offenders == []
