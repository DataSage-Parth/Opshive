import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_review_links_resolve():
    for path in ["README.md", "docs/SUBMISSION.md", "docs/AUDIT_REPORT.md", "docs/DEMO.md", "docs/ARCHITECTURE.md", "docs/NATIVE_MEKO.md", "docs/DEMO_SCRIPT.md"]:
        page = ROOT / path
        for target in re.findall(r"\]\(([^)]+)\)", page.read_text(encoding="utf-8")):
            if "://" not in target:
                filename, _, anchor = target.partition("#")
                linked = page.parent / filename if filename else page
                assert linked.is_file(), target
                if anchor:
                    titles = re.findall(r"^#+ (.+)$", linked.read_text(encoding="utf-8"), re.M)
                    assert anchor in {title.lower().replace(" ", "-") for title in titles}, target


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


def test_demo_and_form_keep_the_recorded_order_and_timings():
    import json
    recording = json.loads((ROOT / "benchmarks/recorded_handoffs.json").read_text(encoding="utf-8"))
    rejected, used = recording["runs"][1]["candidates"]
    for name in ("README.md", "docs/SUBMISSION.md", "docs/DEMO_SCRIPT.md", "docs/ARCHITECTURE.md"):
        text = (ROOT / name).read_text(encoding="utf-8")
        assert text.index(f"{rejected['similarity']:.2%}") < text.index(f"{used['similarity']:.2%}")
    form = (ROOT / "docs/SUBMISSION.md").read_text(encoding="utf-8")
    assert "17 January 2027" in form and "9:30 AM Pacific" in form and "11:00 PM IST" in form
