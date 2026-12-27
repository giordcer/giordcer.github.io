#!/usr/bin/env python3
"""Build the static portfolio from markdown files in content/."""

from __future__ import annotations

import html
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote, unquote

import markdown

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
ASSETS = ROOT / "assets"
STATIC = ROOT / "static"
OUTPUT = ROOT / "_site"

SITE_TITLE = "Gio Cerutti"
PUBLISHED_PDFS = {"GCResume-0626.pdf", "cerutti-ai-final.pdf"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".bmp", ".JPEG", ".JPG", ".PNG"}
PREFIX_RE = re.compile(r"^\d+_")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$", re.MULTILINE)
EMBED_RE = re.compile(r"!\[\[([^\]]+)\]\]")
WIKI_RE = re.compile(r"\[\[([^\]]+)\]\]")
MD_IMAGE_RE = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")

# Current live URLs. Destinations match the new canonical addresses.
REDIRECTS = {
    "/portfolio/coffee-grinder": "/portfolio/coffee-grinder",
    "/portfolio/whoop-frame": "/portfolio/whoop-frame",
    "/portfolio/Checkers-Engine": "/portfolio/Checkers-Engine",
    "/portfolio/Tailsitter-VTOL": "/portfolio/Tailsitter-VTOL",
    "/posts/Correlating-Filament-Dryer-Settings-to-Numerical-Values": "/posts/Correlating-Filament-Dryer-Settings-to-Numerical-Values",
    "/posts/Krakwing-Build-Notes": "/posts/Krakwing-Build-Notes",
    "/posts/Sync-Obsidian-Data-Between-Platforms": "/posts/Sync-Obsidian-Data-Between-Platforms",
    "/posts/SRAM-Gx-T-Type-Pogo-Pin-Repair": "/posts/SRAM-Gx-T-Type-Pogo-Pin-Repair",
}


def strip_prefix(name: str) -> str:
    return PREFIX_RE.sub("", name)


def display_name(name: str) -> str:
    stem = strip_prefix(name)
    if stem.endswith(".md"):
        stem = stem[:-3]
    label = stem.replace("-", " ").replace("_", " ")
    if label.islower():
        return label.title()
    return label


def slug_heading(text: str) -> str:
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text).strip().lower()
    text = re.sub(r"[^\w\s-]", "", text, flags=re.UNICODE)
    text = re.sub(r"[\s_]+", "-", text)
    return text.strip("-")


def first_heading(source: str) -> str | None:
    for match in HEADING_RE.finditer(source):
        if match.group(1) == "#":
            return match.group(2).strip()
    return None


def page_title(source: str, filename: str) -> str:
    heading = first_heading(source)
    if heading:
        return heading
    return display_name(filename)


def url_segment(name: str) -> str:
    stem = strip_prefix(name)
    if stem.endswith(".md"):
        stem = stem[:-3]
    return stem


@dataclass
class Page:
    source_path: Path
    rel_md: Path
    url: str
    title: str
    body: str
    headings: dict[str, str] = field(default_factory=dict)


@dataclass
class Folder:
    name: str
    label: str
    children: list[Folder | Page] = field(default_factory=list)


def collect_headings(source: str) -> dict[str, str]:
    headings: dict[str, str] = {}
    for match in HEADING_RE.finditer(source):
        title = match.group(2).strip()
        headings[slug_heading(title)] = title
        headings[title.lower()] = title
    return headings


def load_tree() -> tuple[Folder, list[Page], Page]:
    pages: list[Page] = []
    home: Page | None = None

    def walk(directory: Path, url_parts: list[str]) -> Folder:
        folder = Folder(name=directory.name, label=display_name(directory.name) if directory != CONTENT else SITE_TITLE)
        entries = sorted(directory.iterdir(), key=lambda p: p.name)
        for entry in entries:
            if entry.name.startswith("."):
                continue
            if entry.is_dir():
                child_url = url_parts + [url_segment(entry.name)]
                folder.children.append(walk(entry, child_url))
            elif entry.suffix == ".md":
                source = entry.read_text(encoding="utf-8")
                rel = entry.relative_to(CONTENT)
                if rel.as_posix() == "index.md":
                    url = "/"
                else:
                    url = "/" + "/".join(url_parts + [url_segment(entry.name)])
                page = Page(
                    source_path=entry,
                    rel_md=rel,
                    url=url,
                    title=page_title(source, entry.name),
                    body=source,
                    headings=collect_headings(source),
                )
                pages.append(page)
                folder.children.append(page)
                if url == "/":
                    nonlocal home
                    home = page
        return folder

    tree = walk(CONTENT, [])
    if home is None:
        raise SystemExit("content/index.md is required")
    return tree, pages, home


def asset_index() -> dict[str, Path]:
    index: dict[str, Path] = {}
    if not ASSETS.exists():
        return index
    for path in ASSETS.rglob("*"):
        if path.is_file() and not path.name.startswith("."):
            index[path.name] = path
            index[path.name.lower()] = path
    return index


def published_asset(path: Path) -> bool:
    if path.suffix.lower() == ".pdf":
        return path.name in PUBLISHED_PDFS
    return True


def resolve_asset(name: str, assets: dict[str, Path]) -> Path | None:
    raw = unquote(name.strip())
    raw = raw.split("|", 1)[0].strip()
    candidates = [raw, Path(raw).name]
    for candidate in candidates:
        path = assets.get(candidate) or assets.get(candidate.lower())
        if path and published_asset(path):
            return path
        direct = ASSETS / candidate
        if direct.is_file() and published_asset(direct):
            return direct
    return None


def asset_url(path: Path) -> str:
    rel = path.relative_to(ASSETS).as_posix()
    return "/assets/" + "/".join(quote(part) for part in rel.split("/"))


def missing_note(name: str) -> str:
    safe = html.escape(name)
    return f'<p class="missing-image">Missing image: {safe}</p>'


def embed_html(target: str, assets: dict[str, Path]) -> str:
    alias = None
    if "|" in target:
        target, alias = target.split("|", 1)
        target, alias = target.strip(), alias.strip()
    path = resolve_asset(target, assets)
    label = alias or Path(unquote(target)).name
    if path is None:
        return missing_note(Path(unquote(target)).name)
    url = asset_url(path)
    if path.suffix.lower() == ".pdf":
        return (
            f'<object class="pdf-embed" data="{html.escape(url)}" type="application/pdf" '
            f'width="100%" height="900px">'
            f'<p>Download the PDF: <a href="{html.escape(url)}">{html.escape(label)}</a>.</p>'
            f"</object>"
        )
    return f'<img src="{html.escape(url)}" alt="{html.escape(label)}">'


def page_lookup(pages: list[Page]) -> dict[str, Page]:
    lookup: dict[str, Page] = {}
    for page in pages:
        keys = {
            page.title.lower(),
            page.url.strip("/").lower(),
            page.rel_md.stem.lower(),
            strip_prefix(page.rel_md.stem).lower(),
            display_name(page.rel_md.name).lower(),
            page.rel_md.as_posix()[:-3].lower(),
        }
        for key in keys:
            if key:
                lookup[key] = page
    return lookup


def resolve_wiki(target: str, current: Page, lookup: dict[str, Page]) -> str:
    alias = None
    if "|" in target:
        target, alias = target.split("|", 1)
        target, alias = target.strip(), alias.strip()
    heading = None
    page_part = target
    if "#" in target:
        page_part, heading = target.split("#", 1)
        page_part, heading = page_part.strip(), heading.strip()

    text = alias or heading or page_part or target
    dest: Page | None
    if page_part == "":
        dest = current
    else:
        dest = lookup.get(page_part.lower()) or lookup.get(page_part.replace(" ", "-").lower())

    if dest is None:
        return html.escape(text)

    href = dest.url
    if heading:
        slug = slug_heading(heading)
        if slug not in dest.headings and heading.lower() not in dest.headings:
            return html.escape(text)
        href = f"{dest.url}#{slug}" if dest.url != "/" else f"/#{slug}"
        if dest.url == "/":
            href = f"/#{slug}"
    return f'<a href="{html.escape(href)}">{html.escape(text)}</a>'


def rewrite_markdown_images(source: str, assets: dict[str, Path]) -> str:
    def replace(match: re.Match[str]) -> str:
        alt, src = match.group(1), match.group(2).strip()
        src = src.split()[0] if src else src
        if src.startswith("http://") or src.startswith("https://"):
            if "giordcer.github.io/assets/" in src:
                src = "/assets/" + src.split("/assets/", 1)[1]
            else:
                return match.group(0)
        name = Path(unquote(src)).name
        path = resolve_asset(name, assets)
        if path is None and (src.startswith("/assets/") or src.startswith("assets/")):
            return missing_note(name)
        if path is None:
            return match.group(0)
        return f'<img src="{html.escape(asset_url(path))}" alt="{html.escape(alt or path.name)}">'

    return MD_IMAGE_RE.sub(replace, source)


LIST_RE = re.compile(r"^(\s*)([-*+]|\d+\.)\s+")
HEADING_LINE_RE = re.compile(r"^#{1,6}\s+")
IMAGE_LINE_RE = re.compile(r"^(!\[|<img |<p class=\"missing-image\"|<iframe |<object )")


def loosen_blocks(source: str) -> str:
    lines = source.splitlines()
    out: list[str] = []
    for line in lines:
        stripped = line.lstrip()
        prev = out[-1] if out else ""
        needs_gap = False
        if stripped and prev.strip():
            if LIST_RE.match(line) and not LIST_RE.match(prev):
                needs_gap = True
            elif HEADING_LINE_RE.match(stripped) or IMAGE_LINE_RE.match(stripped):
                needs_gap = True
            elif IMAGE_LINE_RE.match(prev.lstrip()) or prev.lstrip().startswith("<img "):
                needs_gap = True
        if needs_gap:
            out.append("")
        out.append(line)
    ending = "\n" if source.endswith("\n") else ""
    return "\n".join(out) + ending


def preprocess(source: str, current: Page, lookup: dict[str, Page], assets: dict[str, Path]) -> str:
    source = source.replace("\t", "    ")
    source = re.sub(r"\\\n", "  \n", source)
    source = re.sub(r"(?m)^#([A-Za-z][\w/-]*)$", r"`#\1`", source)
    source = EMBED_RE.sub(lambda m: embed_html(m.group(1), assets), source)
    source = WIKI_RE.sub(lambda m: resolve_wiki(m.group(1), current, lookup), source)
    source = rewrite_markdown_images(source, assets)
    source = source.replace("https://giordcer.github.io/assets/", "/assets/")
    source = loosen_blocks(source)
    return source


def render_markdown(source: str) -> str:
    return markdown.markdown(
        source,
        extensions=["extra", "sane_lists", "tables", "toc"],
        output_format="html5",
    )


def sidebar_html(tree: Folder, current_url: str) -> str:
    parts = ['<nav class="sidebar-nav" aria-label="Pages">']
    home_cls = "active" if current_url == "/" else ""
    parts.append(f'<a class="nav-home {home_cls}" href="/">{html.escape(SITE_TITLE)}</a>')

    def render_nodes(nodes: list[Folder | Page], depth: int) -> None:
        for node in nodes:
            if isinstance(node, Page):
                if node.url == "/":
                    continue
                cls = "active" if node.url == current_url else ""
                parts.append(
                    f'<a class="nav-page {cls}" href="{html.escape(node.url)}">{html.escape(node.title)}</a>'
                )
            else:
                parts.append(f'<div class="nav-section depth-{depth}">')
                parts.append(f'<div class="nav-label">{html.escape(node.label)}</div>')
                render_nodes(node.children, depth + 1)
                parts.append("</div>")

    render_nodes(tree.children, 0)
    parts.append("</nav>")
    return "\n".join(parts)


def layout(title: str, body: str, sidebar: str, current_url: str) -> str:
    page_title = SITE_TITLE if current_url == "/" else f"{title} · {SITE_TITLE}"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(page_title)}</title>
  <link rel="stylesheet" href="/site.css">
</head>
<body>
  <button class="menu-toggle" type="button" aria-expanded="false" aria-controls="sidebar">Menu</button>
  <div class="shell">
    <aside class="sidebar" id="sidebar">
      {sidebar}
    </aside>
    <main class="page">
      <article class="content">
        {body}
      </article>
    </main>
  </div>
  <script src="/site.js"></script>
</body>
</html>
"""


def write_page(url: str, html_text: str) -> None:
    if url == "/":
        (OUTPUT / "index.html").write_text(html_text, encoding="utf-8")
        return
    rel = url.lstrip("/")
    html_path = OUTPUT / f"{rel}.html"
    html_path.parent.mkdir(parents=True, exist_ok=True)
    html_path.write_text(html_text, encoding="utf-8")
    index_path = OUTPUT / rel / "index.html"
    index_path.parent.mkdir(parents=True, exist_ok=True)
    index_path.write_text(html_text, encoding="utf-8")


def redirect_html(destination: str) -> str:
    safe = html.escape(destination)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta http-equiv="refresh" content="0; url={safe}">
  <link rel="canonical" href="{safe}">
  <title>Redirecting</title>
  <script>location.replace({destination!r});</script>
</head>
<body>
  <p>This page has moved to <a href="{safe}">{safe}</a>.</p>
</body>
</html>
"""


def copy_assets() -> None:
    dest = OUTPUT / "assets"
    dest.mkdir(parents=True, exist_ok=True)
    if not ASSETS.exists():
        return
    for path in ASSETS.iterdir():
        if not path.is_file() or path.name.startswith("."):
            continue
        if path.suffix.lower() == ".pdf" and path.name not in PUBLISHED_PDFS:
            continue
        shutil.copy2(path, dest / path.name)


def build() -> None:
    if OUTPUT.exists():
        shutil.rmtree(OUTPUT)
    OUTPUT.mkdir(parents=True)

    tree, pages, _home = load_tree()
    lookup = page_lookup(pages)
    assets = asset_index()

    for page in pages:
        prepared = preprocess(page.body, page, lookup, assets)
        rendered = render_markdown(prepared)
        sidebar = sidebar_html(tree, page.url)
        write_page(page.url, layout(page.title, rendered, sidebar, page.url))

    for old, new in REDIRECTS.items():
        if old == new:
            continue
        write_page(old, redirect_html(new))

    not_found_body = (
        "<h1>404</h1>"
        "<p>Page not found.</p>"
        '<p><a href="/">Return home</a></p>'
    )
    (OUTPUT / "404.html").write_text(
        layout("Page not found", not_found_body, sidebar_html(tree, ""), "/404"),
        encoding="utf-8",
    )

    copy_assets()
    shutil.copy2(STATIC / "site.css", OUTPUT / "site.css")
    shutil.copy2(STATIC / "site.js", OUTPUT / "site.js")
    (OUTPUT / ".nojekyll").write_text("", encoding="utf-8")
    print(f"Built {len(pages)} pages into {OUTPUT}")


if __name__ == "__main__":
    build()
