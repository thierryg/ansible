"""Unit tests of the converter. They need no browser: no Mermaid diagram is rendered."""

import subprocess

import md2pdf
import pytest


def module(text, course):
    return md2pdf.parse_module(course / "book/modules/00-first.md", f"---\nid: M00\ntitle: T\n---\n{text}")


# --- Parsing ---


def test_slides_notes_and_talk(course):
    _, modules = md2pdf.load_course()
    one, two = modules[0].slides
    assert (one.title, one.notes, one.talk) == ("One", "Say\nthis.", True)
    assert "notes" not in one.text and "talk" not in one.text
    assert (two.title, two.talk) == ("Two", False)


def test_line_numbers_survive_the_removal_of_notes(course):
    _, modules = md2pdf.load_course()
    slide = modules[0].slides[1]
    source = (course / "book/modules/00-first.md").read_text().split("\n")
    assert source[slide.line - 1] == "# Two"


def test_separator_inside_a_code_block_does_not_split(course):
    assert len(module("\n# A\n\n```yaml\n---\nkey: 1\n---\n```\n", course).slides) == 1


@pytest.mark.parametrize(("text", "message"), [
    ("no front matter", ":1: front matter is missing"),
    ("---\nid: M00\n", "never closed"),
    ("---\nid: M00\n---\n", "no 'title'"),
    ("---\nid: [\n---\n", "invalid front matter"),
    ("---\nid: M00\ntitle: T\n---\n\n```yaml\nkey: 1\n", ":6: code block is never closed"),
])
def test_source_errors_give_file_and_line(course, text, message):
    with pytest.raises(md2pdf.SourceError, match=r"00-first\.md:\d+: ") as error:
        md2pdf.parse_module(course / "book/modules/00-first.md", text)
    assert message in str(error.value)


# --- Excerpts ---


def test_excerpt_at_another_indentation():
    assert md2pdf.is_excerpt("- name: Second\n  debug:", "  tasks:\n    - name: Second\n      debug:\n")


def test_excerpt_with_a_cut():
    content = "a: 1\nb: 2\nc: 3\nd: 4\n"
    assert md2pdf.is_excerpt("a: 1\n# ...\nd: 4", content)
    assert not md2pdf.is_excerpt("d: 4\n# ...\na: 1", content)


def test_changed_code_is_not_an_excerpt():
    assert not md2pdf.is_excerpt("a: 1\nc: 3", "a: 1\nb: 2\nc: 3\n")


@pytest.mark.parametrize("name", ["../secret", "/etc/passwd", "labs/../../secret"])
def test_path_traversal_is_rejected(course, name):
    (course.parent / "secret").write_text("x")
    with pytest.raises(md2pdf.SourceError, match="leaves the repository"):
        md2pdf.repository_file(name, "x.md:1")


def test_symbolic_link_out_of_the_repository_is_rejected(course):
    (course.parent / "outside").write_text("x")
    (course / "labs/link").symlink_to(course.parent / "outside")
    with pytest.raises(md2pdf.SourceError, match="leaves the repository"):
        md2pdf.repository_file("labs/link", "x.md:1")


def test_pdf_cannot_load_a_resource_from_outside(course):
    (course.parent / "outside.png").write_bytes(b"x")
    with pytest.raises(md2pdf.SourceError, match="blocked resource"):
        md2pdf.layout(f'<img src="file://{course.parent}/outside.png">')


# --- Tracks ---


def test_tracks_and_modules(course):
    data, modules = md2pdf.load_course()
    assert [m.ident for m in md2pdf.select(data, modules, "short", None)] == ["M01"]
    assert [m.ident for m in md2pdf.select(data, modules, None, ["M00"])] == ["M00"]
    talk = md2pdf.select(data, modules, "talk", None)
    assert [(m.ident, [s.title for s in m.slides]) for m in talk] == [("M00", ["One"])]


def test_unknown_track_or_module(course):
    data, modules = md2pdf.load_course()
    with pytest.raises(md2pdf.SourceError, match="unknown track"):
        md2pdf.select(data, modules, "other", None)
    with pytest.raises(md2pdf.SourceError, match="unknown module: M99"):
        md2pdf.select(data, modules, None, ["M99"])


# --- Diagrams ---

DIAGRAM = "\n# A\n\n```mermaid\nflowchart LR\n  a --> b\n```\n\n*D00.1. Question?*\n"


def test_diagram_needs_a_caption(course):
    assert md2pdf.find_diagrams([module(DIAGRAM, course)])[0].ident == "D00.1"
    with pytest.raises(md2pdf.SourceError, match=r"00-first\.md:8: diagram has no"):
        md2pdf.find_diagrams([module(DIAGRAM.replace("*D00.1. Question?*", ""), course)])


def test_cache_depends_on_source_and_theme(course):
    before = md2pdf.diagram_digest("a")
    assert before != md2pdf.diagram_digest("b")
    (course / "book/themes/mermaid.json").write_text("{}")
    assert before != md2pdf.diagram_digest("a")


def fake_mmdc(monkeypatch, returncode=0, error=None):
    calls = []

    def run(command, **options):
        calls.append((command, options))
        if error:
            raise error
        if not returncode:
            open(command[command.index("-o") + 1], "wb").write(b"png")
        return subprocess.CompletedProcess(command, returncode, "", "Parse error")

    monkeypatch.setattr(md2pdf, "find_mmdc", lambda: "mmdc")
    monkeypatch.setattr(md2pdf.subprocess, "run", run)
    return calls


def test_cached_diagram_is_rendered_once_without_a_shell(course, monkeypatch):
    calls = fake_mmdc(monkeypatch)
    diagrams = md2pdf.find_diagrams([module(DIAGRAM, course)])
    md2pdf.render_diagrams(diagrams, 1)
    md2pdf.render_diagrams(diagrams, 1)
    assert len(calls) == 1
    command, options = calls[0]
    assert isinstance(command, list) and not options.get("shell") and options["timeout"] > 0


@pytest.mark.parametrize(("options", "message"), [
    ({"returncode": 1}, "Parse error"),
    ({"error": subprocess.TimeoutExpired("mmdc", 1)}, "timed out"),
])
def test_diagram_errors_name_the_source(course, monkeypatch, options, message):
    fake_mmdc(monkeypatch, **options)
    with pytest.raises(md2pdf.SourceError, match=rf"00-first\.md:8: D00\.1: mmdc {'' if message == 'timed out' else 'failed'}"):
        md2pdf.render_diagrams(md2pdf.find_diagrams([module(DIAGRAM, course)]), 1)


# --- Checks and output ---


def test_check_passes(course, capsys):
    assert md2pdf.main(["--check", "--jobs", "1"]) == 0
    assert "no problem found" in capsys.readouterr().out


@pytest.mark.parametrize(("old", "new", "message"), [
    ("01-second.md", "missing.md", "00-first.md:10: broken link: missing.md"),
    ("- name: Second", "- name: Third", "block is not an excerpt of labs/site.yml"),
    ("# Two", "Two", "slide has no title"),
])
def test_check_reports_problems(course, capsys, old, new, message):
    path = course / "book/modules/00-first.md"
    path.write_text(path.read_text().replace(old, new))
    assert md2pdf.main(["--check", "--jobs", "1"]) == 1
    assert message in capsys.readouterr().err


def test_check_reports_duplicate_and_unlisted_figures(course, capsys):
    path = course / "book/modules/00-first.md"
    path.write_text(path.read_text() + "\n---\n" + DIAGRAM + "\n---\n" + DIAGRAM)
    (course / "README.md").write_text("Figures: D00.7\n")
    assert md2pdf.main(["--check"]) == 1
    errors = capsys.readouterr().err
    assert "duplicate identifier D00.1" in errors
    assert "D00.7 is promised but has no figure" in errors
    assert "D00.1 is not listed" in errors


def test_overflow_is_reported_for_the_right_slide(course):
    text = "\n# Short\n\nText\n\n---\n\n# Long\n\n" + "- line\n" * 80 + "\n---\n\n# Last\n\nText\n"
    density, problems = md2pdf.fit_module(module(text, course))
    assert [p.rpartition(": ")[2] for p in problems] == ["Long"]
    assert density[("M00", 0)] == density[("M00", 2)] == 0


def test_pdf_is_reproducible(course, monkeypatch):
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1767225600")
    for name in ("a.pdf", "b.pdf"):
        assert md2pdf.main(["--output", str(course / name), "--jobs", "1"]) == 0
    first = (course / "a.pdf").read_bytes()
    assert first.startswith(b"%PDF") and first == (course / "b.pdf").read_bytes()
