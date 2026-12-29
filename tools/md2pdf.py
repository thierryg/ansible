#!/usr/bin/env python3
"""Convert the course Markdown sources to PDF.

Pipeline: course.yml -> modules -> slides -> Mermaid (mmdc, cached) -> HTML
(markdown-it-py, Pygments) -> PDF (WeasyPrint).

Source conventions, described in README.md section 9:

  ---                             separates two slides
  <!-- talk -->                   the slide belongs to the short talk
  <!-- notes: text -->            speaker notes, printed in the handbook only
  *D02.3. Caption text.*          caption, below a Mermaid block or an image
  ```yaml file=labs/x/site.yml    the block must be an exact excerpt of the file
"""

from __future__ import annotations

import argparse
import hashlib
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import urllib.parse
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from markdown_it import MarkdownIt
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name
from pygments.util import ClassNotFound

ROOT = Path(__file__).resolve().parent.parent
BOOK = ROOT / "book"
THEMES = BOOK / "themes"
BUILD = ROOT / "build"
CACHE = BUILD / "cache"

FENCE = re.compile(r"^(\s*)(`{3,}|~{3,})\s*(\S*)\s*(.*)$")
CAPTION = re.compile(r"^\*(D(\d\d)\.(\d+))\. (.+)\*\s*$")
IMAGE = re.compile(r"^!\[([^\]]*)\]\(([^)\s]+)\)\s*$")
NOTES = re.compile(r"<!--\s*notes:\s*(.*?)\s*-->", re.S)
TALK = re.compile(r"<!--\s*talk\s*-->")
HEADING = re.compile(r"^(#{1,4})\s+(.+?)\s*$", re.M)
DENSITY = ("", "dense", "denser")
PALETTE = "friendly"
MMDC_TIMEOUT = 120


class SourceError(Exception):
    """A problem in the sources. The message starts with file:line when known."""


# --- Model ------------------------------------------------------------------


@dataclass
class Slide:
    path: Path
    line: int  # 1-based line of the first line of the slide
    text: str
    notes: str = ""
    talk: bool = False

    @property
    def title(self) -> str:
        match = HEADING.search(strip_code(self.text))
        return match.group(2) if match else ""


@dataclass
class Module:
    path: Path
    meta: dict
    slides: list[Slide] = field(default_factory=list)

    @property
    def ident(self) -> str:
        return str(self.meta["id"])


@dataclass
class Diagram:
    ident: str
    caption: str
    source: str
    path: Path
    line: int


def relative(path: Path) -> str:
    return str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path)


def strip_code(text: str) -> str:
    """Blank the fenced blocks, and keep the line count."""
    out, fence = [], None
    for line in text.split("\n"):
        match = FENCE.match(line)
        if fence:
            if match and match.group(2)[0] == fence[0] and len(match.group(2)) >= len(fence) and not match.group(3):
                fence = None
            out.append("")
        elif match:
            fence = match.group(2)
            out.append("")
        else:
            out.append(line)
    return "\n".join(out)


# --- Parsing ----------------------------------------------------------------


def parse_module(path: Path, text: str | None = None) -> Module:
    text = path.read_text(encoding="utf-8") if text is None else text
    lines = text.split("\n")
    if lines[0] != "---":
        raise SourceError(f"{relative(path)}:1: front matter is missing")
    try:
        end = lines.index("---", 1)
    except ValueError:
        raise SourceError(f"{relative(path)}:1: front matter is never closed") from None
    try:
        meta = yaml.safe_load("\n".join(lines[1:end])) or {}
    except yaml.YAMLError as error:
        raise SourceError(f"{relative(path)}:1: invalid front matter: {error}") from None
    for key in ("id", "title"):
        if key not in meta:
            raise SourceError(f"{relative(path)}:1: front matter has no '{key}'")
    module = Module(path, meta)
    start, fence = end + 1, None
    chunks: list[tuple[int, list[str]]] = []
    for number in range(end + 1, len(lines)):
        line = lines[number]
        match = FENCE.match(line)
        if fence:
            if match and match.group(2)[0] == fence[0] and len(match.group(2)) >= len(fence) and not match.group(3):
                fence = None
        elif match:
            fence, opened = match.group(2), number
        elif line == "---":
            chunks.append((start, lines[start:number]))
            start = number + 1
    if fence:
        raise SourceError(f"{relative(path)}:{opened + 1}: code block is never closed")
    chunks.append((start, lines[start:]))
    for first, chunk in chunks:
        while chunk and not chunk[0].strip():
            chunk, first = chunk[1:], first + 1
        body = "\n".join(chunk)
        if not body.strip():
            continue
        notes = "\n\n".join(textwrap.dedent(n) for n in NOTES.findall(body))
        talk = bool(TALK.search(body))
        # Comments become blank lines, so that line numbers stay correct.
        blank = lambda m: "\n" * m.group(0).count("\n")  # noqa: E731
        body = TALK.sub("", NOTES.sub(blank, body))
        module.slides.append(Slide(path, first + 1, body, notes, talk))
    return module


def load_course() -> tuple[dict, list[Module]]:
    """Read course.yml and every module and appendix it names, in order."""
    course = yaml.safe_load((BOOK / "course.yml").read_text(encoding="utf-8"))
    paths = [BOOK / "modules" / f"{name}.md" for part in course["parts"] for name in part["modules"]]
    paths += [BOOK / "appendices" / f"{name}.md" for name in course["appendices"]]
    for path in paths:
        if not path.exists():
            raise SourceError(f"book/course.yml: {relative(path)} does not exist")
    return course, [parse_module(path) for path in paths]


def select(course: dict, modules: list[Module], track: str | None, only: list[str] | None) -> list[Module]:
    """Apply --track and --module."""
    if only:
        known = {m.ident for m in modules}
        if missing := [i for i in only if i not in known]:
            raise SourceError(f"unknown module: {', '.join(missing)}")
        return [m for m in modules if m.ident in only]
    if track == "talk":
        chosen = [Module(m.path, m.meta, [s for s in m.slides if s.talk]) for m in modules]
        return [m for m in chosen if m.slides]
    if track:
        if track not in course["tracks"]:
            raise SourceError(f"unknown track '{track}': use talk, {', '.join(course['tracks'])}")
        wanted = course["tracks"][track]["modules"]
        return [m for m in modules if m.ident in wanted]
    return modules


# --- Excerpts ---------------------------------------------------------------


def repository_file(name: str, where: str) -> Path:
    """Resolve a path given in a source file, and keep it in the repository."""
    path = (ROOT / name).resolve()
    if not path.is_relative_to(ROOT):
        raise SourceError(f"{where}: path leaves the repository: {name}")
    if not path.is_file():
        raise SourceError(f"{where}: file not found: {name}")
    return path


def is_excerpt(block: str, content: str) -> bool:
    """True if the block is a run of consecutive lines of the file, at any indentation.

    A line with only "# ..." marks a cut: the text continues further down.
    """
    pieces, current = [], []
    for line in block.strip("\n").split("\n"):
        if line.strip() == "# ...":
            pieces.append(current)
            current = []
        else:
            current.append(line.rstrip())
    pieces.append(current)
    lines = [line.rstrip() for line in content.split("\n")]
    position = 0
    for piece in pieces:
        wanted = textwrap.dedent("\n".join(piece)).strip("\n").split("\n")
        if wanted == [""]:
            continue
        for start in range(position, len(lines) - len(wanted) + 1):
            window = textwrap.dedent("\n".join(lines[start : start + len(wanted)])).split("\n")
            if window == wanted:
                position = start + len(wanted)
                break
        else:
            return False
    return True


# --- Mermaid ----------------------------------------------------------------


def diagram_digest(source: str) -> str:
    config = (THEMES / "mermaid.json").read_bytes()
    return hashlib.sha256(config + b"\0" + source.encode()).hexdigest()[:24]


def diagram_file(source: str) -> Path:
    return CACHE / f"{diagram_digest(source)}.png"


def find_diagrams(modules: list[Module]) -> list[Diagram]:
    """List the Mermaid blocks. Each one needs a caption just below it."""
    found = []
    for module in modules:
        for slide in module.slides:
            lines = slide.text.split("\n")
            number = 0
            while number < len(lines):
                match = FENCE.match(lines[number])
                if not match:
                    number += 1
                    continue
                end = number + 1
                while end < len(lines) and lines[end].strip() != match.group(2):
                    end += 1
                if match.group(3) == "mermaid":
                    after = next((line for line in lines[end + 1 :] if line.strip()), "")
                    caption = CAPTION.match(after)
                    where = slide.line + number
                    if not caption:
                        raise SourceError(f"{relative(slide.path)}:{where}: diagram has no '*Dnn.n. Caption*' line")
                    source = "\n".join(lines[number + 1 : end]) + "\n"
                    found.append(Diagram(caption.group(1), caption.group(4), source, slide.path, where))
                number = end + 1
    return found


def find_mmdc() -> str:
    local = ROOT / "tools" / "node_modules" / ".bin" / "mmdc"
    program = str(local) if local.exists() else shutil.which("mmdc")
    if not program:
        raise SourceError("mmdc not found: run 'npm install' in tools/, or use 'make pdf-docker'")
    return program


def browser_environment() -> dict[str, str]:
    environment = dict(os.environ)
    if "PUPPETEER_EXECUTABLE_PATH" not in environment:
        for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
            if browser := shutil.which(name):
                environment["PUPPETEER_EXECUTABLE_PATH"] = browser
                break
    return environment


def render_diagrams(diagrams: list[Diagram], jobs: int) -> None:
    pending = list({diagram_file(d.source): d for d in diagrams if not diagram_file(d.source).exists()}.values())
    if not pending:
        return
    mmdc, environment = find_mmdc(), browser_environment()
    CACHE.mkdir(parents=True, exist_ok=True)

    def render(diagram: Diagram) -> str | None:
        where = f"{relative(diagram.path)}:{diagram.line}: {diagram.ident}"
        with tempfile.TemporaryDirectory(dir=CACHE) as folder:
            source, output = Path(folder, "in.mmd"), Path(folder, "out.png")
            source.write_text(diagram.source, encoding="utf-8")
            command = [mmdc, "-q", "-i", str(source), "-o", str(output), "-s", "3", "-w", "1600",
                       "-b", "white", "-c", str(THEMES / "mermaid.json")]
            if os.environ.get("MD2PDF_NO_SANDBOX"):  # Chromium as root in a container
                config = Path(folder, "puppeteer.json")
                config.write_text('{"args": ["--no-sandbox"]}', encoding="utf-8")
                command += ["-p", str(config)]
            try:
                result = subprocess.run(command, env=environment, capture_output=True, text=True,
                                        timeout=MMDC_TIMEOUT)
            except subprocess.TimeoutExpired:
                return f"{where}: mmdc timed out after {MMDC_TIMEOUT} s"
            if result.returncode or not output.exists():
                return f"{where}: mmdc failed:\n{(result.stderr or result.stdout).strip()[:800]}"
            output.replace(diagram_file(diagram.source))
        return None

    print(f"Rendering {len(pending)} diagram(s)")
    with ThreadPoolExecutor(jobs) as pool:
        if errors := [e for e in pool.map(render, pending) if e]:
            raise SourceError("\n".join(errors))


# --- Markdown to HTML -------------------------------------------------------


def png_size(path: Path) -> tuple[int, int]:
    header = path.read_bytes()[:24]
    return int.from_bytes(header[16:20], "big"), int.from_bytes(header[20:24], "big")


def inline_code(text: str) -> str:
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", html.escape(text, quote=False))


def highlight_code(code: str, language: str) -> str:
    aliases = {"jinja": "jinja", "yaml+jinja": "yaml+jinja", "text": "text", "yaml": "yaml+jinja", "": "text"}
    try:
        lexer = get_lexer_by_name(aliases.get(language, language))
    except ClassNotFound:
        raise SourceError(f"unknown code language '{language}'") from None
    body = highlight(code, lexer, HtmlFormatter(nowrap=True, style=PALETTE))
    return f'<pre class="code"><code>{body}</code></pre>\n'


def build_parser() -> MarkdownIt:
    parser = MarkdownIt("commonmark", {"html": False}).enable("table").enable("strikethrough")

    def fence(self, tokens, index, options, env):  # noqa: ANN001
        return highlight_code(tokens[index].content, tokens[index].info.split(" ")[0])

    parser.add_render_rule("fence", fence)
    return parser


MARKDOWN = build_parser()


def figure(image: str, ident: str, caption: str, alt: str, width: float | None) -> str:
    style = f' style="width:{width:.0f}mm"' if width else ""
    return (f'<figure id="{ident}"><img src="{image}" alt="{html.escape(alt, quote=True)}"{style}/>'
            f"<figcaption><b>{ident}</b> {inline_code(caption)}</figcaption></figure>")


def slide_html(slide: Slide, mode: str) -> tuple[str, list[str]]:
    """Return the title and the HTML blocks of one slide."""
    blocks: list[str] = []
    text: list[str] = []
    lines = slide.text.split("\n")
    title = ""

    def flush() -> None:
        source = "\n".join(text)
        text.clear()
        if source.strip():
            blocks.append(style_lists(MARKDOWN.render(source)))

    number = 0
    while number < len(lines):
        line = lines[number]
        fence = FENCE.match(line)
        if fence:
            end = number + 1
            while lines[end].strip() != fence.group(2):
                end += 1
            if fence.group(3) != "mermaid":
                text.extend(lines[number : end + 1])
                number = end + 1
                continue
            flush()
            source = "\n".join(lines[number + 1 : end]) + "\n"
            number = next(n for n in range(end + 1, len(lines)) if lines[n].strip())
            caption = CAPTION.match(lines[number])
            png = diagram_file(source)
            blocks.append(figure(png.as_uri(), caption.group(1), caption.group(4), caption.group(4),
                                 figure_width(png_size(png), mode)))
        elif image := IMAGE.match(line):
            flush()
            target = (slide.path.parent / image.group(2)).resolve()
            number = next((n for n in range(number + 1, len(lines)) if lines[n].strip()), number)
            caption = CAPTION.match(lines[number])
            if not caption:
                raise SourceError(f"{relative(slide.path)}:{slide.line + number}: image has no caption")
            blocks.append(figure(target.as_uri(), caption.group(1), caption.group(4), image.group(1), None))
        elif not title and (heading := HEADING.match(line)):
            title = heading.group(2)
        else:
            text.append(line)
        number += 1
    flush()
    return title, blocks


def figure_width(size: tuple[int, int], mode: str) -> float:
    """Width in millimeters: natural size (scale 3 at 96 dpi), limited by the page."""
    width, height = (value / 3 * 25.4 / 96 for value in size)
    if mode == "handbook":
        return width * min(0.9, 168 / width, 190 / height)
    return width * min(1.7, 300 / width, 128 / height)


def rewrite_links(document: str, module: Module, included: dict[Path, str]) -> str:
    """Turn links between source files into links inside the PDF."""

    def replace(match: re.Match) -> str:
        target = html.unescape(match.group(1))
        if re.match(r"[a-z][a-z0-9+.-]*:", target) or target.startswith("#"):
            return match.group(0)
        path = (module.path.parent / urllib.parse.unquote(target.partition("#")[0])).resolve()
        return f'href="#{included[path]}"' if path in included else 'class="external"'

    return re.sub(r'(?<=<a )href="([^"]*)"', replace, document)


CALLOUTS = ("Pitfall", "Security", "Version", "Lab", "Remember")


def style_lists(document: str) -> str:
    """WeasyPrint ignores <ol start>, and CommonMark has no check boxes."""
    document = re.sub(r'<ol start="(\d+)">', lambda m: f'<ol style="counter-reset: list-item {int(m[1]) - 1}">', document)
    return re.sub(r"<li>\[([ x])\] ", lambda m: f'<li class="box">{"☑" if m[1] == "x" else "☐"} ', document)


def style_callouts(document: str) -> str:
    """Give each callout that starts with a known word its own color."""
    pattern = rf"<blockquote>\s*<p><strong>({'|'.join(CALLOUTS)})([ :.])"
    return re.sub(pattern, lambda m: f'<blockquote class="{m[1].lower()}"><p><strong>{m[1]}{m[2]}', document)


def slides_body(modules: list[Module], density: dict[tuple[str, int], int]) -> str:
    out = []
    for module in modules:
        meta = module.meta
        facts = [f"{meta['duration']} min" if "duration" in meta else "", f"Lab {meta['lab']}" if meta.get("lab") else ""]
        out.append(f'<section class="opener" id="{module.ident}"><p class="ident">{module.ident}</p>'
                   f"<h1>{inline_code(meta['title'])}</h1><p>{inline_code(str(meta.get('goal', '')))}</p>"
                   f'<p class="facts">{" · ".join(f for f in facts if f)}</p></section>')
        for index, slide in enumerate(module.slides):
            title, blocks = slide_html(slide, "slides")
            level = DENSITY[density.get((module.ident, index), 0)]
            solo = " solo" if len(blocks) == 1 and blocks[0].startswith("<figure") else ""
            out.append(f'<section class="slide {level}{solo}" id="{module.ident}-{index + 1}">'
                       f"<h2>{inline_code(title)}</h2>{''.join(blocks)}</section>")
    return "\n".join(out)


def handbook_body(modules: list[Module]) -> str:
    out = []
    for module in modules:
        meta = module.meta
        facts = [f"Duration: {meta['duration']} min" if "duration" in meta else "",
                 f"Lab: {meta['lab']}" if meta.get("lab") else "",
                 f"ansible-core {meta['core_version']}" if "core_version" in meta else ""]
        out.append(f'<section class="chapter" id="{module.ident}"><h1>{module.ident}. {inline_code(meta["title"])}</h1>'
                   f'<p class="facts">{" · ".join(f for f in facts if f)}</p>')
        if "goal" in meta:
            out.append(f'<p class="goal">Goal: {inline_code(str(meta["goal"]))}</p>')
        for index, slide in enumerate(module.slides):
            title, blocks = slide_html(slide, "handbook")
            notes = MARKDOWN.render(slide.notes) if slide.notes else ""
            out.append(f'<h2 id="{module.ident}-{index + 1}">{inline_code(title)}</h2>{"".join(blocks)}'
                       f'<div class="notes">{notes}</div>')
        out.append("</section>")
    return "\n".join(out)


def contents(course: dict, modules: list[Module], sections: bool) -> str:
    chosen = {m.path.stem: m for m in modules}
    groups = [(part["title"], part["modules"]) for part in course["parts"]] + [("Appendices", course["appendices"])]
    out = ['<nav class="toc"><h1>Contents</h1>']
    for title, names in groups:
        present = [chosen[name] for name in names if name in chosen]
        if not present:
            continue
        out.append(f'<div class="group"><h3>{html.escape(title)}</h3><ul>')
        for module in present:
            out.append(f'<li><a href="#{module.ident}">{module.ident}. {inline_code(module.meta["title"])}</a>')
            if sections:
                items = "".join(f'<li><a href="#{module.ident}-{i + 1}">{inline_code(s.title)}</a></li>'
                                for i, s in enumerate(module.slides))
                out.append(f"<ul>{items}</ul>")
            out.append("</li>")
        out.append("</ul></div>")
    return "".join(out) + "</nav>"


def html_page(theme: str, title: str, body: str) -> str:
    palette = HtmlFormatter(style=PALETTE).get_style_defs("pre.code")
    return (f'<!DOCTYPE html><html lang="en-US"><head><meta charset="utf-8"/><title>{html.escape(title)}</title>'
            f"<style>{palette}</style>"
            f'<link rel="stylesheet" href="{(THEMES / theme).as_uri()}"/></head><body>{body}</body></html>')


# --- PDF --------------------------------------------------------------------


def layout(document: str):  # noqa: ANN201
    """Lay out one HTML document, with repository files only: no network, no other path."""
    from weasyprint import HTML
    from weasyprint.urls import FatalURLFetchingError, URLFetcher

    class LocalFetcher(URLFetcher):
        def fetch(self, url, headers=None):  # noqa: ANN001, ANN201
            parts = urllib.parse.urlparse(url)
            path = Path(urllib.parse.unquote(parts.path)).resolve()
            if parts.scheme != "file" or not path.is_relative_to(ROOT):
                raise SourceError(f"blocked resource: {url}")
            return super().fetch(url, headers)

    fetcher = LocalFetcher(allowed_protocols=("file",), fail_on_errors=True)
    try:
        return HTML(string=document, base_url=str(ROOT), url_fetcher=fetcher).render()
    except FatalURLFetchingError as error:
        raise SourceError(str(error.__cause__ or error)) from None


def fit_module(module: Module) -> tuple[dict[tuple[str, int], int], list[str]]:
    """Find the smallest density that keeps each slide on one page."""
    density: dict[tuple[str, int], int] = {}
    pending = list(range(len(module.slides)))
    for level in range(len(DENSITY)):
        density.update({(module.ident, i): level for i in pending})
        subset = Module(module.path, module.meta, module.slides)
        pages = layout(html_page("slides.css", module.ident, slides_body([subset], density))).pages
        # A slide on two pages has its anchor on both: keep the first one.
        starts = {name: number for number, page in reversed(list(enumerate(pages))) for name in page.anchors}
        first = [starts[f"{module.ident}-{i + 1}"] for i in range(len(module.slides))] + [len(pages)]
        pending = [i for i in range(len(module.slides)) if first[i + 1] - first[i] > 1]
        if not pending:
            break
    problems = [f"{relative(module.path)}:{module.slides[i].line}: slide overflows: {module.slides[i].title}"
                for i in pending]
    return density, problems


def fit_slides(modules: list[Module], jobs: int) -> tuple[dict[tuple[str, int], int], list[str]]:
    density: dict[tuple[str, int], int] = {}
    problems: list[str] = []
    with ProcessPoolExecutor(jobs) as pool:
        for part, errors in pool.map(fit_module, modules):
            density.update(part)
            problems += errors
    return density, problems


def write_pdf(document: str, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    epoch = os.environ.get("SOURCE_DATE_EPOCH")
    options = {"pdf_identifier": hashlib.sha256(document.encode()).digest()[:16]} if epoch else {}
    rendered = layout(document)
    rendered.write_pdf(str(output), **options)
    print(f"Wrote {relative(output.resolve())} ({len(rendered.pages)} pages)")


# --- Checks -----------------------------------------------------------------


def check_module(module: Module, seen: dict[str, str]) -> list[str]:
    """Check titles, captions, links, images, and excerpts of one module."""
    errors = []
    number_in_course = re.fullmatch(r"M(\d\d)", module.ident)
    for slide in module.slides:
        base = f"{relative(slide.path)}"
        if not slide.title:
            errors.append(f"{base}:{slide.line}: slide has no title")
        prose = strip_code(slide.text)
        for number, line in enumerate(prose.split("\n")):
            where = f"{base}:{slide.line + number}"
            if caption := CAPTION.match(line):
                ident = caption.group(1)
                if ident in seen:
                    errors.append(f"{where}: duplicate identifier {ident}, first used at {seen[ident]}")
                seen[ident] = where
                if not number_in_course or caption.group(2) != number_in_course.group(1):
                    errors.append(f"{where}: {ident} does not belong to {module.ident}")
            for target in re.findall(r"\]\(([^)\s]+)\)", re.sub(r"`[^`]*`", "", line)):
                if re.match(r"[a-z][a-z0-9+.-]*:", target) or target.startswith("#"):
                    continue
                path = (slide.path.parent / urllib.parse.unquote(target.partition("#")[0])).resolve()
                if not path.exists():
                    errors.append(f"{where}: broken link: {target}")
                elif not path.is_relative_to(ROOT):
                    errors.append(f"{where}: link leaves the repository: {target}")
        errors += check_blocks(slide)
    return errors


def check_blocks(slide: Slide) -> list[str]:
    errors = []
    lines = slide.text.split("\n")
    number = 0
    while number < len(lines):
        match = FENCE.match(lines[number])
        if not match:
            number += 1
            continue
        where = f"{relative(slide.path)}:{slide.line + number}"
        end = number + 1
        while lines[end].strip() != match.group(2):
            end += 1
        code = "\n".join(lines[number + 1 : end])
        if not match.group(3):
            errors.append(f"{where}: code block has no language")
        elif match.group(3) != "mermaid":
            try:
                highlight_code("x", match.group(3))
            except SourceError as error:
                errors.append(f"{where}: {error}")
        if source := re.search(r"\bfile=(\S+)", match.group(4)):
            try:
                path = repository_file(source.group(1), where)
                if not is_excerpt(code, path.read_text(encoding="utf-8")):
                    errors.append(f"{where}: block is not an excerpt of {source.group(1)}")
            except SourceError as error:
                errors.append(str(error))
        number = end + 1
    return errors


def check_outline(modules: list[Module], seen: dict[str, str]) -> list[str]:
    """Compare the figures of the modules with the ones promised in README.md."""
    readme = ROOT / "README.md"
    if not readme.exists():
        return []
    promised = set(re.findall(r"\bD\d\d\.\d+\b", readme.read_text(encoding="utf-8")))
    errors = [f"README.md: {i} is promised but has no figure" for i in sorted(promised - seen.keys())]
    return errors + [f"README.md: {i} is not listed" for i in sorted(seen.keys() - promised)]


def check(modules: list[Module], jobs: int) -> None:
    seen: dict[str, str] = {}
    errors: list[str] = []
    for module in modules:
        errors += check_module(module, seen)
    if len(modules) > 1:
        errors += check_outline(modules, seen)
    if errors:
        raise SourceError("\n".join(errors) + f"\n{len(errors)} problem(s) found")
    render_diagrams(find_diagrams(modules), jobs)
    density, errors = fit_slides(modules, jobs)
    if errors:
        raise SourceError("\n".join(errors) + f"\n{len(errors)} problem(s) found")
    slides = sum(len(m.slides) + 1 for m in modules)
    reduced = sum(1 for level in density.values() if level == len(DENSITY) - 1)
    print(f"Checked {len(modules)} file(s), {slides} slides, {len(seen)} figures: no problem found")
    print(f"{reduced} slide(s) use the smallest text size")


# --- Commands ---------------------------------------------------------------


def convert(course: dict, modules: list[Module], args: argparse.Namespace) -> None:
    render_diagrams(find_diagrams(modules), args.jobs)
    included = {m.path.resolve(): m.ident for m in modules}
    subtitle = course["tracks"].get(args.track, {}).get("title", course["subtitle"])
    if args.track == "talk":
        subtitle = course["talk_title"]
    cover = (f'<section class="cover"><h1>{html.escape(course["title"])}</h1><p class="subtitle">{html.escape(subtitle)}'
             f'</p><p class="facts">{html.escape(course["baseline"])}</p></section>')
    if args.format == "slides":
        density, problems = fit_slides(modules, args.jobs)
        for problem in problems:
            print(f"warning: {problem}", file=sys.stderr)
        parts = [slides_body([m], density) for m in modules]
        if args.track == "talk":
            # The talk is one continuous deck: no opener for each module.
            parts = [re.sub(r'<section class="opener".*?</section>', "", p, flags=re.S) for p in parts]
    else:
        parts = [handbook_body([m]) for m in modules]
    body = "\n".join(rewrite_links(p, m, included) for p, m in zip(parts, modules, strict=True))
    toc = "" if len(modules) == 1 or args.track == "talk" else contents(course, modules, args.format == "handbook")
    front = "" if len(modules) == 1 else cover
    document = html_page(f"{args.format}.css", course["title"], front + toc + style_callouts(body))
    default = "-".join([args.format, *([args.track] if args.track else []), *(args.module or [])]).lower()
    write_pdf(document, args.output or BUILD / f"{default}.pdf")


def convert_file(path: Path, output: Path | None) -> None:
    """Convert any Markdown file, such as README.md, with the handbook theme."""
    text = path.read_text(encoding="utf-8")
    title = (HEADING.search(strip_code(text)) or [None, None, path.stem])[2]
    module = Module(path, {"id": path.stem, "title": title})
    # Mermaid blocks of a free-form file need no caption: give them a number.
    count = iter(range(1, 1000))
    text = re.sub(r"(```mermaid\n.*?\n```)(?!\n+\*D\d)", lambda m: f"{m.group(1)}\n\n*D00.{next(count)}. Diagram*", text,
                  flags=re.S)
    slide = Slide(path, 1, text)
    render_diagrams(find_diagrams([Module(path, module.meta, [slide])]), 4)
    _, blocks = slide_html(slide, "handbook")
    body = rewrite_links("".join(blocks), module, {})
    write_pdf(html_page("handbook.css", title, f'<section class="chapter"><h1>{inline_code(title)}</h1>{body}</section>'),
              output or BUILD / f"{path.stem.lower()}.pdf")


def parse_arguments(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--format", choices=("slides", "handbook"), default="slides", help="default: slides")
    parser.add_argument("--track", help="'talk', or a track of book/course.yml")
    parser.add_argument("--module", action="append", metavar="ID", help="only this module, for example M10 (repeatable)")
    parser.add_argument("--output", type=Path, help="PDF file to write (default: in build/)")
    parser.add_argument("--file", type=Path, help="convert one Markdown file outside the course, such as README.md")
    parser.add_argument("--check", action="store_true", help="validate the sources and the slide layout, write no PDF")
    parser.add_argument("--jobs", type=int, default=min(8, os.cpu_count() or 1), help="parallel processes")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_arguments(argv)
    try:
        if args.file:
            convert_file(args.file.resolve(), args.output)
            return 0
        course, modules = load_course()
        modules = select(course, modules, args.track, args.module)
        if args.check:
            check(modules, args.jobs)
        else:
            convert(course, modules, args)
    except (SourceError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
