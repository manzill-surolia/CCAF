"""Repo Map: one repo, every Claude Code and Agent SDK file in its place.

Published at /CCAF/repo-map, in the left menu between CCER and the Final
Cheat Sheet. The page is one example project, customer-support-agent:

1. Concept chips: Orchestrator, Sub-agents, Skills, Hooks, MCP, ... A click
   lights the concept's files in the tree and makes their folders blink.
2. The tree: every folder open on load, each file tagged with its concepts.
3. A card per concept: where its files go (who loads them, in git or not),
   the config to copy, sample code, the steps to set it up, how to check it
   works, and links to the same thing in a live example.

The text is content/repo-map.json (one source of truth). Its sample code
was run before it went in: the hook script blocks a $900 refund, the MCP
server lists its tools. build_site.py calls page() to list the page,
render() to draw its body in doc_shell and warnings() for the build report.
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Callable

from ccaf_parse import comment_spans

HERE = Path(__file__).parent
DATA = HERE / "content" / "repo-map.json"
LIVE = HERE.parent / "ccaf-live"

GROUP = "Repo Map"
SLUG = "repo-map"
CCER_HREF = "/CCAF/ccer#c-"
OVERVIEW = "md"  # the card about every .md file: it sets up nothing itself, so CCER links to the specific cards
# The live project kinds a "see" link may name, and the folder each one's code is in.
LIVE_DIRS = {"live-example": "scenarios", "exercise": "exercises", "live-domain": "domains"}
WHERE_COLUMNS = ("File", "Who reads it, and when", "In git")
# A file's extension -> the badge the tree shows (as on the code pages).
BADGES = {".md": "MD", ".py": "PY", ".json": "{}", ".txt": "TXT", ".gitignore": "GIT"}

# Where a "see" link leads: "live-example1#/hooks/refund_guard.py" -> its code page, or None.
Link = Callable[[str], "str | None"]
# One tree entry as content/repo-map.json holds it.
#   n      the file or folder name
#   note   a few words: what it is (a folder's says what lies inside)
#   c      the concept ids it belongs to (optional)
#   kids   the folder's entries; a file has none
Node = dict
# One concept card.
#   id, chip, title, what     anchor, chip label, heading, one-paragraph lead
#   where                     [[file, who reads it and when, in git]]
#   config, code              [{file, lines}]: the files to copy
#   steps                     [{do, why, cmd?: [lines]}]
#   check                     bullets: how to see it working
#   see                       [{label, to}]: the same thing in a live example
#   ccer                      the CCER card with its why and anti-patterns
Concept = dict

# A closed folder and an open one, as on the code pages; CSS shows the one that fits.
FOLDER_SVG = (
    '<span class="rmap-ico" aria-hidden="true">'
    '<svg class="shut" viewBox="0 0 16 16"><path d="M1.5 4.5a1 1 0 0 1 1-1h3.6l1.4 1.5h6a1 1 0 0 1 1 1v6.5a1 1 0 0 1-1 '
    '1h-11a1 1 0 0 1-1-1z" fill="currentColor" opacity=".9"/></svg>'
    '<svg class="wide" viewBox="0 0 16 16"><path d="M1.5 4.5a1 1 0 0 1 1-1h3.6l1.4 1.5h5.5a1 1 0 0 1 1 1V7H4.6a1 1 0 0 '
    '0-.95.68L1.5 13.5z" fill="currentColor" opacity=".55"/><path d="M3.7 7.7A1 1 0 0 1 4.65 7h10.2a.6.6 0 0 1 '
    '.57.79l-1.75 5.03a1 1 0 0 1-.95.68H1.5z" fill="currentColor" opacity=".95"/></svg></span>')

E = lambda s: html.escape(s, quote=False)  # noqa: E731
A = lambda s: html.escape(s, quote=True)  # noqa: E731
INLINE_CODE = re.compile(r"`([^`]+)`")


def load() -> dict:
    """content/repo-map.json, or an empty page when the file is missing."""
    if not DATA.exists():
        return {"about": "", "repo": "", "tree": [], "home": [], "concepts": []}
    return json.loads(DATA.read_text(encoding="utf-8"))


# ---------------------------------------------------------------- the page dict


def page(data: dict, index: int) -> dict:
    """The page as build_site lists it. `blocks` hold its text as plain blocks, so "Ask about this page" can read it."""
    concepts = data["concepts"]
    n_files = sum(1 for _ in _files(data["tree"]))
    n_steps = sum(len(c.get("steps", [])) for c in concepts)
    return {
        "index": index, "serial": "Repo Map", "title": "What file goes where",
        "group": GROUP, "slug": SLUG, "sort": (12, 7),
        "source": {"book": "content", "sheet": "repo-map.json"},
        "blocks": _blocks(concepts), "workflows": [],
        "meta": f"{len(concepts)} concepts \u00b7 {n_files} files \u00b7 {n_steps} setup steps",
        "search": "repo map structure folders files where claude.md .md orchestrator subagents skills hooks pretooluse "
                  "mcp .mcp.json scratchpad rules commands settings permissions setup config",
    }


def _files(nodes: list[Node], base: str = ""):
    """Every file of a tree, as (path, node)."""
    for n in nodes:
        path = f'{base}{n["n"]}'
        if "kids" in n:
            yield from _files(n["kids"], path + "/")
        else:
            yield path, n


def _blocks(concepts: list[Concept]) -> list[dict]:
    out = []
    for c in concepts:
        lines = [c["title"], c["what"]]
        lines += [f"{f}: {who} (in git: {git})" for f, who, git in c["where"]]
        lines += [f'Step {i}: {s["do"]} {s["why"]}' for i, s in enumerate(c.get("steps", []), 1)]
        lines += c.get("check", [])
        out.append({"kind": "prose", "rows": [], "lines": lines})
    return out


def setup_cards(data: dict) -> dict[str, str]:
    """CCER card id -> the first Repo Map card that sets it up, so each CCER card can link to its setup."""
    out: dict[str, str] = {}
    for c in data["concepts"]:
        if c.get("ccer") and c["id"] != OVERVIEW:
            out.setdefault(c["ccer"], c["id"])
    return out


# ---------------------------------------------------------------- checks


def _concepts_of(nodes: list[Node]) -> set[str]:
    out: set[str] = set()
    for n in nodes:
        out |= set(n.get("c", []))
        out |= _concepts_of(n.get("kids", []))
    return out


def _live_file(to: str) -> Path | None:
    """ "live-example1#/hooks/refund_guard.py" -> that file in its project, or None when `to` names no project file."""
    m = re.fullmatch(r"(live-example|exercise|live-domain)(\d+)#/(.+)", to)
    return LIVE / LIVE_DIRS[m[1]] / m[2] / "repo" / m[3] if m else None


def warnings(data: dict, ccer_ids: set[str]) -> list[str]:
    """What the build reports: a concept no file lights, a tag no concept has, a link to nothing."""
    ids = {c["id"] for c in data["concepts"]}
    tagged = _concepts_of(data["tree"]) | _concepts_of(data["home"])
    out = [f"concept {i} lights no file in the tree" for i in sorted(ids - tagged)]
    out += [f"the tree tags {i}, which no concept has" for i in sorted(tagged - ids)]
    for c in data["concepts"]:
        if c.get("ccer") and c["ccer"] not in ccer_ids:
            out.append(f'{c["id"]}: ccer card {c["ccer"]} does not exist')
        for s in c.get("see", []):
            path = _live_file(s["to"])
            if path is None or not path.is_file():
                out.append(f'{c["id"]}: see {s["to"]} is not a file of a live project')
    return out


# ---------------------------------------------------------------- the tree


def _inline(s: str) -> str:
    """Text with `name` marks shown as code."""
    return INLINE_CODE.sub(lambda m: f"<code>{m.group(1)}</code>", E(s))


def _badge(name: str) -> str:
    ext = name if name.startswith(".") and name.count(".") == 1 else Path(name).suffix
    return BADGES.get(ext, "\u2022")


def _tags(n: Node) -> str:
    """A folder carries its own concepts and every one inside it, so it blinks for each."""
    return " ".join(sorted(set(n.get("c", [])) | _concepts_of(n.get("kids", []))))


def _node(n: Node, depth: int) -> str:
    tags = _tags(n)
    note = f'<span class="rmap-note">{E(n["note"])}</span>'
    if "kids" not in n:
        return (f'<li class="rmap-file" data-c="{A(tags)}" style="--d:{depth}">'
                f'<button type="button" class="rmap-row" title="{A(n["note"])}">'
                f'<span class="rmap-badge" data-b="{A(_badge(n["n"]))}">{E(_badge(n["n"]))}</span>'
                f'<span class="rmap-name">{E(n["n"])}</span>{note}</button></li>')
    kids = "".join(_node(k, depth + 1) for k in n["kids"])
    count = f'<span class="rmap-count">{len(n["kids"])}</span>' if n["kids"] else ""
    return (f'<li class="rmap-dir" data-c="{A(tags)}" style="--d:{depth}"><details open>'
            f'<summary class="rmap-row" title="{A(n["note"])}">{FOLDER_SVG}'
            f'<span class="rmap-name">{E(n["n"])}</span>{count}{note}</summary>'
            f'<ul>{kids}</ul></details></li>')


def _tree(data: dict) -> str:
    repo = "".join(_node(n, 1) for n in data["tree"])
    home = "".join(_node(n, 1) for n in data["home"])
    return (f'<div class="rmap-tree" aria-label="Files of {A(data["repo"])}">'
            f'<ul><li class="rmap-dir rmap-root" style="--d:0"><details open><summary class="rmap-row">'
            f'{FOLDER_SVG}<span class="rmap-name">{E(data["repo"])}/</span>'
            f'<span class="rmap-count">{len(data["tree"])}</span><span class="rmap-note">the repo</span></summary>'
            f'<ul>{repo}</ul></details></li>'
            f'<li class="rmap-dir rmap-root rmap-home" style="--d:0"><details open><summary class="rmap-row">'
            f'{FOLDER_SVG}<span class="rmap-name">~/</span>'
            f'<span class="rmap-count">{len(data["home"])}</span>'
            f'<span class="rmap-note">your home folder: not in the repo</span></summary>'
            f'<ul>{home}</ul></details></li></ul></div>')


def _chips(concepts: list[Concept]) -> str:
    chips = "".join(f'<button type="button" class="rmap-chip" data-go="{A(c["id"])}" aria-pressed="false">'
                    f'{E(c["chip"])}</button>' for c in concepts)
    return (f'<div class="rmap-chips" role="toolbar" aria-label="Light a concept in the tree">'
            f'<span class="rmap-chips-label">Show me where</span>{chips}</div>')


# ---------------------------------------------------------------- a concept card


def _code(file: str, lines: list[str]) -> str:
    """One file to copy, in the site's code block (its Copy button copies the .ln lines)."""
    body = "".join('<span class="ln">' + "".join(f'<span class="c">{E(t)}</span>' if c else E(t) for t, c in segs)
                   + "</span>" for segs in comment_spans(lines))
    return (f'<figure class="code"><figcaption class="code-label"><span class="code-file">{E(file)}</span>'
            f'<span class="code-tools"><button class="copy" type="button" aria-label="Copy code">Copy</button>'
            f'</span></figcaption><pre><code>{body}</code></pre></figure>')


def _where(rows: list[list[str]]) -> str:
    head = "".join(f"<th>{E(c)}</th>" for c in WHERE_COLUMNS)
    body = "".join("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in row) + "</tr>" for row in rows)
    return f'<div class="rmap-table-wrap"><table class="rmap-table"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def _steps(steps: list[dict]) -> str:
    items = []
    for s in steps:
        cmd = _code("Run", s["cmd"]) if s.get("cmd") else ""
        items.append(f'<li><strong>{_inline(s["do"])}</strong> {_inline(s["why"])}{cmd}</li>')
    return f'<ol class="rmap-steps">{"".join(items)}</ol>'


def _section(key: str, heading: str, inner: str) -> str:
    return f'<section class="rmap-sec rmap-sec--{key}"><h4>{E(heading)}</h4>{inner}</section>'


def _see(c: Concept, link: Link) -> str:
    links = [f'<a class="mm-chip" href="{A(link(s["to"]) or "#")}">{E(s["label"])}</a>' for s in c.get("see", [])]
    if c.get("ccer"):
        links.append(f'<a class="mm-chip rmap-ccer" href="{A(CCER_HREF + c["ccer"])}">Why, and the anti-patterns: CCER</a>')
    return f'<p class="mm-chips rmap-see"><span class="mm-chips-label">See it working</span>{"".join(links)}</p>'


def _card(toc: _Toc, n: int, c: Concept, link: Link) -> str:
    head = toc.h(f'h-{c["id"]}', c["title"], 1, "h2", "rmap-concept-h",
                 f'<span class="mm-num">{n}</span>{E(c["title"])}')
    show = f'<button type="button" class="rmap-totree" data-go="{A(c["id"])}">Show in the tree \u2191</button>'
    parts = [show, f'<p class="rmap-what">{_inline(c["what"])}</p>', _section("where", "Where it goes", _where(c["where"]))]
    if c.get("config"):
        parts.append(_section("config", "Config", "".join(_code(f["file"], f["lines"]) for f in c["config"])))
    if c.get("code"):
        parts.append(_section("code", "Sample code", "".join(_code(f["file"], f["lines"]) for f in c["code"])))
    if c.get("steps"):
        parts.append(_section("steps", "Set it up", _steps(c["steps"])))
    if c.get("check"):
        parts.append(_section("check", "Check it works", "<ul>" + "".join(f"<li>{_inline(x)}</li>" for x in c["check"]) + "</ul>"))
    parts.append(_see(c, link))
    return f'<section class="rmap-concept" id="c-{A(c["id"])}" data-c="{A(c["id"])}">{head}{"".join(parts)}</section>'


class _Toc:
    """The "On this page" entries: one per concept."""

    def __init__(self) -> None:
        self.items: list[dict] = []

    def h(self, hid: str, text: str, level: int, tag: str, cls: str, inner: str) -> str:
        self.items.append({"id": hid, "text": text, "level": level})
        return f'<{tag} id="{hid}" class="doc-h {cls}">{inner}</{tag}>'


def render(p: dict, data: dict, link: Link) -> tuple[str, str, list[dict], str]:
    """The page's source line, lead, "On this page" entries and body."""
    toc = _Toc()
    cards = "".join(_card(toc, n, c, link) for n, c in enumerate(data["concepts"], 1))
    body = (f'<div class="rmap">{_chips(data["concepts"])}<div class="rmap-grid">'
            f'<aside class="rmap-side">{_tree(data)}'
            f'<p class="rmap-hint">Every folder is open. Pick a concept above: its files light up and their folders blink. Click a file to open its card.</p>'
            f'</aside><div class="rmap-cards">{cards}</div></div></div>')
    src = f"content/repo-map.json \u00b7 {E(p['meta'])}"
    return src, _inline(data["about"]), toc.items, body
