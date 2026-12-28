import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_review_links_resolve():
    for path in ["README.md", "docs/SUBMISSION.md", "docs/AUDIT_REPORT.md", "docs/DEMO.md"]:
        page = ROOT / path
        for target in re.findall(r"\]\(([^)]+)\)", page.read_text(encoding="utf-8")):
            if "://" not in target:
                assert (page.parent / target.split("#")[0]).is_file(), target


def test_demo_clock_is_continuous_and_under_five_minutes():
    script = (ROOT / "docs/DEMO_SCRIPT.md").read_text(encoding="utf-8")
    elapsed = 0
    for start, end in re.findall(r"## (\d+:\d\d)–(\d+:\d\d)", script):
        assert elapsed == int(start[0]) * 60 + int(start[-2:])
        stop = int(end[0]) * 60 + int(end[-2:])
        assert stop > elapsed
        elapsed = stop
    assert elapsed == 270


def test_portable_lock():
    lock = (ROOT / "requirements-lock.txt").read_text(encoding="utf-8")
    assert not lock.startswith("\ufeff")
    assert re.search(r'^pywin32==\d+; sys_platform == "win32"$', lock, re.MULTILINE)
