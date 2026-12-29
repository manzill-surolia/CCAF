"""CCER: every core CCAF concept explained as why, build, configure, avoid.

Published at /CCAF/ccer, listed in the left menu and on the home page as its
own group, between the Mindmap and the Final Cheat Sheet. Each concept card,
top to bottom:

1. Why you need it: the problem, shown in one of the exam's scenarios.
2. How it flows: an animated diagram (the Mindmap's flows, from
   content/workflows.json, page "ccer-<id>").
3. What it is: the parts and the choices.
4. Build it: how to do it in code, with a snippet.
5. Configure it: which file, where it is saved, what goes in it.
6. What happens when it runs.
7. Anti-patterns to avoid: mistake, why it fails, the fix.
8. Do this: the right way, the exam's answer.

The name keeps the four aspects in mind (Code, Configuration, Extensibility,
Runtime) without making them the headings. The text is content/ccer.json
(one source of truth). build_site.py calls page() to add the page, render()
to draw its body in the frame it shares with the Mindmap (doc_shell) and
warnings() for the build report.
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Callable

from final_sheet import domain_of, scenarios
from mindmap import render_flows

HERE = Path(__file__).parent
DATA = HERE / "content" / "ccer.json"
# The exam guide's task statements: the page must not copy their wording.
TASKS = HERE.parent / "ccaf-live" / "tasks.json"

GROUP = "CCER"
REPO_MAP_HREF = "/CCAF/repo-map#c-"
SLUG = "ccer"
SNIPPET_LINES = 6
SNIPPET_WIDTH = 100
TABLE_COLUMNS = ("What", "File or command", "Scope")
# A run this long shared with the guide counts as copying it (the rule concepts.json follows).
COPY_RUN = 8

# The bullet lists of a card, in the order they are drawn: key, heading, (fewest, most) bullets.
LISTS = {
    "why": ("Why you need it", (2, 3)),
    "what": ("What it is", (2, 5)),
    "runtime": ("What happens when it runs", (2, 3)),
    "do": ("Do this", (2, 4)),
}
# The two sections that hold code: key, heading.
CODE_PARTS = {"build": "Build it", "configure": "Configure it"}
AVOID = ("Anti-patterns to avoid", (2, 4))

# Where a chip leads: "task-1-1" / "scenario-1" -> its code page's address, or None.
Link = Callable[[str], "str | None"]
# One concept as content/ccer.json holds it.
#   id, title, tasks   the card's anchor, heading and task tags ("1.1")
#   scenario           the exam scenario (1-6) its "why" is set in
#   why, what, runtime, do        lists of bullets
#   build, configure   {points: [..], snippet: [<= 6 lines], lang, table?: [[what, file, scope]]}
#   avoid              [{mistake, why, fix}]
Topic = dict
# workflow id -> its spec (ccaf_content.load_workflows)
Workflows = dict[str, dict]

E = lambda s: html.escape(s, quote=False)  # noqa: E731
A = lambda s: html.escape(s, quote=True)  # noqa: E731
INLINE_CODE = re.compile(r"`([^`]+)`")


def load() -> dict:
    """content/ccer.json, or an empty page when the file is missing."""
    if not DATA.exists():
        return {"about": "", "topics": []}
    return json.loads(DATA.read_text(encoding="utf-8"))


def task_slug(tag: str) -> str:
    """ "1.5" -> task-1-5."""
    return "task-" + tag.replace(".", "-")


def flow_page(t: Topic) -> str:
    """The `pages` entry in content/workflows.json that puts a flow on this card."""
    return f'ccer-{t["id"]}'


# ---------------------------------------------------------------- the page dict


def page(data: dict, domains: dict[int, str], index: int) -> dict:
    """The page as build_site lists it. `blocks` hold its text as plain blocks, so "Ask about this page" can read it."""
    topics = data["topics"]
    n_tasks = len({t for topic in topics for t in topic["tasks"]})
    n_avoid = sum(len(t["avoid"]) for t in topics)
    return {
        "index": index, "serial": "CCER", "title": "Every concept: why, build, configure, avoid",
        "group": GROUP, "slug": SLUG, "sort": (12, 5),
        "source": {"book": "content", "sheet": "ccer.json"},
        "blocks": _blocks(topics), "workflows": [],
        "meta": f"{len(topics)} concepts \u00b7 {n_avoid} anti-patterns \u00b7 {n_tasks} tasks",
        "search": "ccer concepts why build configure anti-patterns mcp subagents hooks agentic loop errors skills "
                  "claude.md tool_choice batch context sdk settings",
    }


def _text(t: Topic) -> list[str]:
    """Every sentence of a card, in reading order."""
    out = [*t["why"], *t["what"]]
    for key in CODE_PARTS:
        out += t[key]["points"] + [" | ".join(row) for row in t[key].get("table", [])]
    out += [*t["runtime"], *(f'{a["mistake"]}: {a["why"]} Fix: {a["fix"]}' for a in t["avoid"]), *t["do"]]
    return out


def _blocks(topics: list[Topic]) -> list[dict]:
    return [{"kind": "prose", "rows": [],
             "lines": [f'{t["title"]} (tasks {", ".join(t["tasks"])}; scenario {t["scenario"]})', *_text(t)]}
            for t in topics]


# ---------------------------------------------------------------- checks


def _words(s: str) -> list[str]:
    return re.findall(r"[a-z0-9']+", s.lower())


def _runs(words: list[str]) -> set[tuple[str, ...]]:
    return {tuple(words[i:i + COPY_RUN]) for i in range(len(words) - COPY_RUN + 1)}


def _guide_runs() -> set[tuple[str, ...]]:
    """Every COPY_RUN-word run of the task statements' own text."""
    if not TASKS.exists():
        return set()
    runs: set[tuple[str, ...]] = set()
    for t in json.loads(TASKS.read_text(encoding="utf-8")).values():
        for line in [t["title"], *t["knowledge"], *t["skills"]]:
            runs |= _runs(_words(line))
    return runs


def _count(tid: str, name: str, items: list, bounds: tuple[int, int]) -> list[str]:
    lo, hi = bounds
    if lo <= len(items) <= hi and all(str(i).strip() for i in items):
        return []
    return [f"{tid}: {name} has {len(items)} items, or an empty one ({lo}-{hi})"]


def _code_warnings(tid: str, key: str, part: dict | None) -> list[str]:
    if not part:
        return [f"{tid}: no {key} section"]
    out = _count(tid, key, part.get("points", []), (2, 4))
    snippet = part.get("snippet", [])
    if len(snippet) > SNIPPET_LINES:
        out.append(f"{tid}: the {key} snippet has {len(snippet)} lines (at most {SNIPPET_LINES})")
    out += [f"{tid}: a {key} snippet line is {len(line)} characters (at most {SNIPPET_WIDTH})"
            for line in snippet if len(line) > SNIPPET_WIDTH]
    out += [f"{tid}: a {key} table row has {len(row)} cells ({len(TABLE_COLUMNS)})"
            for row in part.get("table", []) if len(row) != len(TABLE_COLUMNS)]
    return out


def _topic_warnings(t: Topic, known: set[str], workflows: Workflows, guide: set[tuple[str, ...]]) -> list[str]:
    tid = t["id"]
    out = [f"{tid}: task {tag} is not an exam task" for tag in t.get("tasks", []) if tag not in known]
    if not t.get("tasks"):
        out.append(f"{tid}: names no task")
    for key, (name, bounds) in LISTS.items():
        out += _count(tid, name, t.get(key, []), bounds)
    for key in CODE_PARTS:
        out += _code_warnings(tid, key, t.get(key))
    avoid = t.get("avoid", [])
    out += _count(tid, AVOID[0], avoid, AVOID[1])
    out += [f"{tid}: an anti-pattern lacks its mistake, why or fix"
            for a in avoid if not all(str(a.get(k, "")).strip() for k in ("mistake", "why", "fix"))]
    if not any(flow_page(t) in w.get("pages", []) for w in workflows.values()):
        out.append(f"{tid}: no flow in content/workflows.json lists page {flow_page(t)!r}")
    if any(_runs(_words(s)) & guide for s in _text(t)):
        out.append(f"{tid}: copies {COPY_RUN} or more words in a row from a task statement")
    return out


def warnings(data: dict, known: set[str], workflows: Workflows) -> list[str]:
    """What the build reports as `ccer warning:`. `known` is the task tags ("1.1") the exam has."""
    topics = data["topics"]
    if not topics:
        return []
    ids = [t["id"] for t in topics]
    out = [f"{i}: two topics share this id" for i in sorted({i for i in ids if ids.count(i) > 1})]
    guide = _guide_runs()
    for t in topics:
        out += _topic_warnings(t, known, workflows, guide)
    covered = {tag for t in topics for tag in t.get("tasks", [])}
    out += [f"task {tag} is in no topic" for tag in sorted(known - covered)]
    n_scen = {s["n"] for s in scenarios()}
    out += [f'{t["id"]}: scenario {t.get("scenario")!r} is not one of the exam scenarios'
            for t in topics if t.get("scenario") not in n_scen]
    used = {t.get("scenario") for t in topics}
    out += [f"scenario {n} sets no topic's 'why'" for n in sorted(n_scen - used)]
    return out


# ---------------------------------------------------------------- the body


class _Toc:
    """The "On this page" entries: a domain, then its concepts."""

    def __init__(self) -> None:
        self.items: list[dict] = []

    def h(self, hid: str, text: str, level: int, tag: str, cls: str, inner: str) -> str:
        self.items.append({"id": hid, "text": text, "level": level})
        return f'<{tag} id="{hid}" class="doc-h {cls}">{inner}</{tag}>'


def _inline(s: str) -> str:
    """Bullet text: escaped, with `name` marks shown as code."""
    return INLINE_CODE.sub(lambda m: f"<code>{m.group(1)}</code>", E(s))


def _section(key: str, heading: str, inner: str) -> str:
    return f'<section class="ccer-sec ccer-sec--{key}"><h4>{E(heading)}</h4>{inner}</section>'


def _bullets(items: list[str]) -> str:
    return "<ul>" + "".join(f"<li>{_inline(i)}</li>" for i in items) + "</ul>"


def _snippet(part: dict) -> str:
    if not part["snippet"]:
        return ""
    return (f'<pre class="ccer-snip" data-lang="{A(part.get("lang", "text"))}">'
            f'<code>{E(chr(10).join(part["snippet"]))}</code></pre>')


def _table(rows: list[list[str]]) -> str:
    if not rows:
        return ""
    head = "".join(f"<th>{E(c)}</th>" for c in TABLE_COLUMNS)
    body = "".join("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in row) + "</tr>" for row in rows)
    return f'<div class="ccer-table-wrap"><table class="ccer-table"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def _avoid(items: list[dict]) -> str:
    rows = "".join(
        f'<li><span class="ccer-bad">{_inline(a["mistake"])}</span><span class="ccer-why">{_inline(a["why"])}</span>'
        f'<span class="ccer-fix">{_inline(a["fix"])}</span></li>' for a in items)
    return f'<ul class="ccer-avoid">{rows}</ul>'


def _chips(t: Topic, titles: dict[int, str], link: Link, setup: dict[str, str]) -> str:
    """The concept's task chips, then the scenario its "why" is set in; each opens its code page. Then, when the
    Repo Map sets this concept up step by step, a chip to its card there."""
    chips = "".join(
        f'<a class="mm-chip" href="{A(link(task_slug(tag)) or "#")}">{E(tag)}</a>' for tag in t["tasks"])
    n = t["scenario"]
    scen = (f'<span class="mm-chips-label ccer-scen-label">Scenario</span><a class="mm-chip ccer-scen" '
            f'href="{A(link(f"scenario-{n}") or "#")}">S{n} \u00b7 {E(titles.get(n, ""))}</a>')
    how = (f'<a class="mm-chip ccer-setup" href="{A(REPO_MAP_HREF + setup[t["id"]])}">Set it up: Repo Map</a>'
           if t["id"] in setup else "")
    return f'<p class="mm-chips ccer-tasks"><span class="mm-chips-label">Task statements</span>{chips}{scen}{how}</p>'


def _card(toc: _Toc, n: int, t: Topic, titles: dict[int, str], workflows: Workflows, link: Link,
          setup: dict[str, str]) -> str:
    head = toc.h(f'h-{t["id"]}', t["title"], 2, "h3", "ccer-topic-h", f'<span class="mm-num">{n}</span>{E(t["title"])}')
    parts = [
        _section("why", LISTS["why"][0], _bullets(t["why"])),
        render_flows(flow_page(t), workflows),
        _section("what", LISTS["what"][0], _bullets(t["what"])),
        *(_section(key, name, _bullets(t[key]["points"]) + _table(t[key].get("table", [])) + _snippet(t[key]))
          for key, name in CODE_PARTS.items()),
        _section("runtime", LISTS["runtime"][0], _bullets(t["runtime"])),
        _section("avoid", AVOID[0], _avoid(t["avoid"])),
        _section("do", LISTS["do"][0], _bullets(t["do"])),
    ]
    return f'<section class="ccer-topic mm-block" id="c-{A(t["id"])}">{head}{_chips(t, titles, link, setup)}{"".join(parts)}</section>'


def render(p: dict, data: dict, domains: dict[int, str], workflows: Workflows,
           link: Link, setup: dict[str, str] | None = None) -> tuple[str, str, list[dict], str]:
    """The page's source line, lead, "On this page" entries and body. Concepts sit under the domain of their first task.
    `setup` maps a card's id to the Repo Map card that sets it up (repo_map.setup_cards)."""
    toc = _Toc()
    titles = {s["n"]: s["title"] for s in scenarios()}
    body = []
    n = 0
    for d, name in domains.items():
        topics = [t for t in data["topics"] if domain_of(task_slug(t["tasks"][0])) == d]
        if not topics:
            continue
        head = toc.h(f"d-{d}", f"Domain {d}: {name}", 1, "h2", "mm-dom-h ccer-dom-h",
                     f'<span class="mm-dnum">D{d}</span>{E(name)}')
        cards = []
        for t in topics:
            n += 1
            cards.append(_card(toc, n, t, titles, workflows, link, setup or {}))
        body.append(f'<section class="ccer-dom" style="--dc:var(--dom-{d})">{head}{"".join(cards)}</section>')
    src = f"content/ccer.json and content/workflows.json \u00b7 {E(p['meta'])}"
    return src, E(data["about"]), toc.items, f'<div class="ccer">{"".join(body)}</div>'
