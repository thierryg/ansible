"""Put a small course in a temporary folder, and point the converter to it."""

import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import md2pdf  # noqa: E402

THEMES = Path(__file__).resolve().parents[2] / "book" / "themes"

COURSE = """
title: Test course
subtitle: Subtitle
talk_title: Talk
baseline: none
parts:
  - {title: "Part I", modules: [00-first, 01-second]}
appendices: []
tracks:
  short: {title: Short, modules: [M01]}
"""
FIRST = """---
id: M00
title: First
---

# One

<!-- talk -->

Text with a [link](01-second.md).

<!-- notes: Say
this. -->

---

# Two

```yaml file=labs/site.yml
- name: Second
  debug:
```
"""
SECOND = "---\nid: M01\ntitle: Second\n---\n\n# Only slide\n\nText\n"
SITE = "- hosts: all\n  tasks:\n    - name: First\n      ping:\n    - name: Second\n      debug:\n"


@pytest.fixture
def course(tmp_path, monkeypatch):
    for name, text in {
        "book/course.yml": COURSE,
        "book/modules/00-first.md": FIRST,
        "book/modules/01-second.md": SECOND,
        "labs/site.yml": SITE,
    }.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    shutil.copytree(THEMES, tmp_path / "book" / "themes")
    monkeypatch.setattr(md2pdf, "ROOT", tmp_path)
    monkeypatch.setattr(md2pdf, "BOOK", tmp_path / "book")
    monkeypatch.setattr(md2pdf, "THEMES", tmp_path / "book" / "themes")
    monkeypatch.setattr(md2pdf, "BUILD", tmp_path / "build")
    monkeypatch.setattr(md2pdf, "CACHE", tmp_path / "build" / "cache")
    return tmp_path
