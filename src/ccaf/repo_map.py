"""Repo Map: one example repo, drawn like VS Code's Explorer.

Published at /CCAF/repo-map, in the left menu between CCER and the Final
Cheat Sheet. The page is only the repo, customer-support-agent (orders,
refunds and invoices), and your home folder's ~/.claude:

1. Explorer: folders first, then files, A to Z, every folder open on load;
   a chevron folds a folder. Hovering a row shows its one-line description.
   The Explorer takes the site's left pane on this page (rail()), in place
   of the menu; the middle column is the editor.
2. Editor: a click opens the file's pane: what you set up there, in a few
   short paragraphs, with its code (and any command to run), then the
   anti-patterns of its concept, taken from CCER's card (written once).

The text is content/repo-map.json. Its files were run before they went in:
pip install -e ., the unit and MCP-server tests, the hook script. build_site
calls page() to list the page, render() to draw its body in doc_shell,
warnings() for the build report and setup_cards() for CCER's links here.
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
HREF = "/CCAF/repo-map#"
CCER_HREF = "/CCAF/ccer#c-"
LIBRARY_ENTRY = "/CCAF/#nav-repo-map"  # this page's entry in the library's menu, where the rail's back link goes
HOME = "~"
# The live project kinds a "see" link may name, and the folder each one's code is in.
LIVE_DIRS = {"live-example": "scenarios", "exercise": "exercises", "live-domain": "domains"}
# A file's name or extension -> the badge the Explorer shows (as on the code pages).
BADGES = {".md": "MD", ".py": "PY", ".json": "{}", ".yml": "YML", ".toml": "TOML", ".txt": "TXT",
          ".gitignore": "GIT", ".env.example": "ENV"}

# Where a "see" link leads: "live-example1#/hooks/refund_guard.py" -> its code page, or None.
Link = Callable[[str], "str | None"]
# One Explorer entry as content/repo-map.json holds it.
#   n       the file or folder name
#   d       one line: what it is (the row's hover text)
#   story   the pane, in order: a paragraph (str) or {file, code: [lines]}
#   see     [{label, to}]: the same thing in a live example (optional)
#   ccer    the CCER cards whose anti-patterns the pane shows (optional)
#   kids    a folder's entries; a file has none
Node = dict
# CCER card id -> its card from content/ccer.json (title, avoid: [{mistake, why, fix}], ...).
CcerCards = dict[str, dict]

E = lambda s: html.escape(s, quote=False)  # noqa: E731
A = lambda s: html.escape(s, quote=True)  # noqa: E731
INLINE_CODE = re.compile(r"`([^`]+)`")

# A closed and an open folder, and the chevron, as on the code pages.
FOLDER = ('<span class="rmap-ico" aria-hidden="true">'
          '<svg class="shut" viewBox="0 0 16 16"><path d="M1.5 4.5a1 1 0 0 1 1-1h3.6l1.4 1.5h6a1 1 0 0 1 1 1v6.5a1 1 0 '
          '0 1-1 1h-11a1 1 0 0 1-1-1z" fill="currentColor" opacity=".9"/></svg>'
          '<svg class="wide" viewBox="0 0 16 16"><path d="M1.5 4.5a1 1 0 0 1 1-1h3.6l1.4 1.5h5.5a1 1 0 0 1 1 1V7H4.6a1 1 '
          '0 0 0-.95.68L1.5 13.5z" fill="currentColor" opacity=".55"/><path d="M3.7 7.7A1 1 0 0 1 4.65 7h10.2a.6.6 0 0 '
          '1 .57.79l-1.75 5.03a1 1 0 0 1-.95.68H1.5z" fill="currentColor" opacity=".95"/></svg></span>')
CHEV = ('<svg class="rmap-chev" viewBox="0 0 16 16" aria-hidden="true"><path d="M6 4l4 4-4 4" fill="none" '
        'stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>')


def load() -> dict:
    """content/repo-map.json, or an empty page when the file is missing."""
    if not DATA.exists():
        return {"repo": "", "repo_d": "", "repo_story": [], "home_d": "", "home_story": [], "open": "", "setup": {},
                "tree": [], "home": []}
    return json.loads(DATA.read_text(encoding="utf-8"))


def pane_id(path: str) -> str:
    """ "src/support_agent/hooks/refund_guard.py" -> f-src-support-agent-hooks-refund-guard-py."""
    return "f-" + (re.sub(r"[^a-z0-9]+", "-", path.lower()).strip("-") or "root")


def _sorted(nodes: list[Node]) -> list[Node]:
    """As VS Code sorts: folders first, then files, A to Z without case."""
    return sorted(nodes, key=lambda n: ("kids" not in n, n["n"].lower()))


def _walk(nodes: list[Node], base: str = ""):
    """Every entry of a tree, as (path, node), in Explorer order."""
    for n in _sorted(nodes):
        path = f'{base}{n["n"]}'
        yield path, n
        yield from _walk(n.get("kids", []), path + "/")


def _all(data: dict):
    yield from _walk(data["tree"])
    yield from _walk(data["home"], HOME + "/")


# ---------------------------------------------------------------- the page dict


def page(data: dict, index: int) -> dict:
    """The page as build_site lists it. `blocks` hold its text as plain blocks, so "Ask about this page" can read it."""
    nodes = list(_all(data))
    n_dirs = sum(1 for _, n in nodes if "kids" in n)
    return {
        "index": index, "serial": "Repo Map", "title": "What file goes where",
        "group": GROUP, "slug": SLUG, "sort": (12, 7),
        "source": {"book": "content", "sheet": "repo-map.json"},
        "blocks": [{"kind": "prose", "rows": [], "lines": [f"{path}: {n['d']}",
                                                           *(s for s in n["story"] if isinstance(s, str))]}
                   for path, n in nodes],
        "workflows": [],
        "meta": f"{n_dirs} folders \u00b7 {len(nodes) - n_dirs} files",
        "search": "repo map structure explorer folders files where claude.md .md orchestrator subagents skills hooks "
                  "pretooluse mcp .mcp.json scratchpad rules commands settings permissions setup",
    }


def setup_cards(data: dict) -> dict[str, str]:
    """CCER card id -> the pane here that sets it up (repo-map.json "setup"), for CCER's "Set it up" chip."""
    return {cid: pane_id(path) for cid, path in data.get("setup", {}).items()}


# ---------------------------------------------------------------- checks


def _live_file(to: str) -> Path | None:
    """ "live-example1#/hooks/refund_guard.py" -> that file in its project, or None when `to` names no project file."""
    m = re.fullmatch(r"(live-example|exercise|live-domain)(\d+)#/(.+)", to)
    return LIVE / LIVE_DIRS[m[1]] / m[2] / "repo" / m[3] if m else None


def warnings(data: dict, ccer_ids: set[str]) -> list[str]:
    """What the build reports: an entry with no text, a link to nothing, a CCER card that doesn't exist."""
    out = []
    paths = {path for path, _ in _all(data)}
    for path, n in _all(data):
        if not n.get("d") or not n.get("story"):
            out.append(f"{path}: no description or no story")
        out += [f"{path}: CCER card {c} does not exist" for c in n.get("ccer", []) if c not in ccer_ids]
        for s in n.get("see", []):
            f = _live_file(s["to"])
            if f is None or not f.is_file():
                out.append(f'{path}: see {s["to"]} is not a file of a live project')
    out += [f"setup {cid}: {path} is not in the tree" for cid, path in data.get("setup", {}).items() if path not in paths]
    out += [f"setup {cid}: CCER card does not exist" for cid in data.get("setup", {}) if cid not in ccer_ids]
    if data.get("open") not in paths:
        out.append(f'open: {data.get("open")} is not in the tree')
    return out


# ---------------------------------------------------------------- the Explorer


def _inline(s: str) -> str:
    """Text with `name` marks shown as code."""
    return INLINE_CODE.sub(lambda m: f"<code>{m.group(1)}</code>", E(s))


def _badge(name: str) -> str:
    """The badge a file gets: by its whole name (.gitignore), else by its extension."""
    tag = BADGES.get(name) or BADGES.get(Path(name).suffix, "\u2022")
    return f'<span class="rmap-badge" data-b="{A(tag)}">{E(tag)}</span>'


def _row(path: str, n: Node, depth: int, base: str | None = None) -> str:
    """One Explorer row: a folder with its open list, or a file. `base` starts its children's paths (path + "/")."""
    pid = pane_id(path)
    base = path + "/" if base is None else base
    if "kids" not in n:
        return (f'<li class="rmap-node" style="--d:{depth}"><button type="button" class="rmap-row" data-pane="{pid}" '
                f'title="{A(n["d"])}"><span class="rmap-chev-gap"></span>{_badge(n["n"])}'
                f'<span class="rmap-name">{E(n["n"])}</span></button></li>')
    kids = "".join(_row(f'{base}{k["n"]}', k, depth + 1) for k in _sorted(n["kids"]))
    return (f'<li class="rmap-node is-dir is-open" style="--d:{depth}"><button type="button" class="rmap-row" '
            f'data-pane="{pid}" title="{A(n["d"])}" aria-expanded="true">{CHEV}{FOLDER}'
            f'<span class="rmap-name">{E(n["n"])}</span><span class="rmap-count">{len(n["kids"])}</span></button>'
            f'<ul>{kids}</ul></li>')


def _roots(data: dict) -> list[tuple[str, str, Node]]:
    """The two top rows, (path, children's base, node): the repo (its entries' paths start bare) and ~."""
    return [(data["repo"], "", {"n": data["repo"], "d": data["repo_d"], "story": data["repo_story"],
                                "kids": data["tree"]}),
            (HOME, HOME + "/", {"n": "~ (your home folder)", "d": data["home_d"], "story": data["home_story"],
                                "kids": data["home"]})]


def rail(data: dict) -> str:
    """What this page shows in the site's left pane in place of the menu: the way back to the library, the Explorer."""
    repo, home = (_row(path, n, 0, base) for path, base, n in _roots(data))
    back = (f'<a class="rmap-home" href="{LIBRARY_ENTRY}" title="Back to this page in the CCAF-Architect '
            f'library\'s menu">\u2190 CCAF-Architect Library</a>')
    return (f'{back}<div class="rmap-explorer" aria-label="Files of {A(data["repo"])}">'
            f'<p class="rmap-ex-head">Explorer</p><ul class="rmap-tree">{repo}{home}</ul></div>')


# ---------------------------------------------------------------- the editor


def _code(file: str, lines: list[str]) -> str:
    """One file or command, in the site's code block (its Copy button copies the .ln lines)."""
    body = "".join('<span class="ln">' + "".join(f'<span class="c">{E(t)}</span>' if c else E(t) for t, c in segs)
                   + "</span>" for segs in comment_spans(lines))
    return (f'<figure class="code"><figcaption class="code-label"><span class="code-file">{E(file)}</span>'
            f'<span class="code-tools"><button class="copy" type="button" aria-label="Copy code">Copy</button>'
            f'</span></figcaption><pre><code>{body}</code></pre></figure>')


def _avoid(n: Node, cards: CcerCards) -> str:
    """The anti-patterns of the entry's concepts, from their CCER cards: mistake, why it fails, the fix."""
    rows = []
    for cid in n.get("ccer", []):
        card = cards.get(cid)
        if not card:
            continue
        rows += [f'<li><span class="rmap-bad">{_inline(a["mistake"])}</span><span class="rmap-why">{_inline(a["why"])}'
                 f'</span><span class="rmap-fix">{_inline(a["fix"])}</span></li>' for a in card["avoid"]]
    if not rows:
        return ""
    return f'<section class="rmap-avoid"><h4>Anti-patterns</h4><ul>{"".join(rows)}</ul></section>'


def _see(n: Node, link: Link, cards: CcerCards) -> str:
    links = [f'<a href="{A(link(s["to"]) or "#")}">{E(s["label"])}</a>' for s in n.get("see", [])]
    links += [f'<a href="{A(CCER_HREF + c)}">CCER: {E(cards[c]["title"])}</a>' for c in n.get("ccer", []) if c in cards]
    return f'<p class="rmap-see">See also: {" \u00b7 ".join(links)}</p>' if links else ""


def _crumbs(path: str, repo: str) -> str:
    parts = path.split("/") if path.startswith(HOME) or path == repo else [repo, *path.split("/")]
    return '<p class="rmap-crumbs">' + ' <span aria-hidden="true">\u203a</span> '.join(E(p) for p in parts) + "</p>"


def _pane(path: str, n: Node, data: dict, link: Link, cards: CcerCards) -> str:
    icon = FOLDER if "kids" in n else _badge(n["n"])
    body = "".join(_code(s["file"], s["code"]) if isinstance(s, dict) else f"<p>{_inline(s)}</p>" for s in n["story"])
    return (f'<article class="rmap-pane" id="{pane_id(path)}" hidden><header class="rmap-tab">{icon}'
            f'<span class="rmap-tab-name">{E(n["n"])}</span><button type="button" class="rmap-back" '
            f'aria-controls="railLeft">\u2630 Files</button></header>{_crumbs(path, data["repo"])}<div class="rmap-body">'
            f'<p class="rmap-d">{_inline(n["d"])}</p>{body}{_avoid(n, cards)}{_see(n, link, cards)}</div></article>')


def render(p: dict, data: dict, link: Link, ccer_topics: list[dict]) -> tuple[str, str, list[dict], str]:
    """The page's source line, lead (none), "On this page" entries (none) and body: the open file (rail() is the tree)."""
    cards = {t["id"]: t for t in ccer_topics}
    entries = [(path, n) for path, _, n in _roots(data)] + list(_all(data))
    panes = "".join(_pane(path, n, data, link, cards) for path, n in entries)
    body = (f'<div class="rmap" data-open="{A(pane_id(data["open"]))}">'
            f'<section class="rmap-editor" aria-label="The open file">{panes}</section></div>')
    return f"content/repo-map.json \u00b7 {E(p['meta'])}", "", [], body
