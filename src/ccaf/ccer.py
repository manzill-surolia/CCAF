"""CCER: each core CCAF topic in plain English, then its setup in four lenses.

Published at /CCAF/ccer, listed in the left menu and on the home page as its
own group, between the Mindmap and the Final Cheat Sheet. Per topic card:

1. In plain English: a short story set in one of the exam's six scenarios
   (the customer support agent most often), in simple words, no code.
2. Setup, as four lenses, each a short narrative and a snippet of two lines
   at most:
     Code           the API and SDK lines that do it
     Configuration  where it is set (CLAUDE.md, settings, tool_choice, ...)
     Extensibility  how hooks, MCP, skills and subagents extend it
     Runtime        what happens live: turns, context, errors, cost

The text is content/ccer.json (one source of truth); each topic names the
task statements it serves, and its chips open their code pages. build_site.py
calls page() to add the page, render() to draw its body in the frame it
shares with the Mindmap (doc_shell) and warnings() for the build report.
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Callable

from final_sheet import domain_of, scenarios

HERE = Path(__file__).parent
DATA = HERE / "content" / "ccer.json"
# The exam guide's task statements: the page must not copy their wording.
TASKS = HERE.parent / "ccaf-live" / "tasks.json"

GROUP = "CCER"
SLUG = "ccer"
LENSES = ("code", "config", "ext", "runtime")
SNIPPET_LINES = 2
SNIPPET_WIDTH = 100
PLAIN_SENTENCES = (3, 5)
# A run this long shared with the guide counts as copying it (the rule concepts.json follows).
COPY_RUN = 8

# Where a task's chip leads: "task-1-1" -> its code page's address, or None.
Link = Callable[[str], "str | None"]
# One topic as content/ccer.json holds it.
#   id, title       the card's anchor and heading
#   tasks           the task tags it serves, "1.1"
#   scenario        the exam scenario (1-6) its story is set in
#   plain           the plain-English story
#   code ... runtime  {text, snippet: [<= 2 lines], lang}
Topic = dict

E = lambda s: html.escape(s, quote=False)  # noqa: E731
A = lambda s: html.escape(s, quote=True)  # noqa: E731
INLINE_CODE = re.compile(r"`([^`]+)`")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z])")


def load() -> dict:
    """content/ccer.json, or an empty page when the file is missing."""
    if not DATA.exists():
        return {"about": "", "lenses": {}, "topics": []}
    return json.loads(DATA.read_text(encoding="utf-8"))


def task_slug(tag: str) -> str:
    """ "1.5" -> task-1-5."""
    return "task-" + tag.replace(".", "-")


# ---------------------------------------------------------------- the page dict


def page(data: dict, domains: dict[int, str], index: int) -> dict:
    """The page as build_site lists it. `blocks` hold its text as plain blocks, so "Ask about this page" can read it."""
    topics = data["topics"]
    n_tasks = len({t for topic in topics for t in topic["tasks"]})
    return {
        "index": index, "serial": "CCER", "title": "Code, Configuration, Extensibility, Runtime",
        "group": GROUP, "slug": SLUG, "sort": (12, 5),
        "source": {"book": "content", "sheet": "ccer.json"},
        "blocks": _blocks(topics), "workflows": [],
        "meta": f"{len(topics)} topics \u00b7 {len(topics) * len(LENSES)} lenses \u00b7 {n_tasks} tasks",
        "search": "ccer code configuration extensibility runtime plain english setup mcp subagents hooks loop "
                  "errors skills claude.md tool_choice batch context",
    }


def _blocks(topics: list[Topic]) -> list[dict]:
    def text(lines: list[str]) -> dict:
        return {"kind": "prose", "rows": [], "lines": lines}

    out = []
    for t in topics:
        lines = [f'{t["title"]} (tasks {", ".join(t["tasks"])}; scenario {t["scenario"]}). In plain English: {t["plain"]}']
        for lens in LENSES:
            snippet = " / ".join(t[lens]["snippet"])
            lines.append(f'{lens}: {t[lens]["text"]}' + (f" Snippet: {snippet}" if snippet else ""))
        out.append(text(lines))
    return out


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


def _lens_warnings(tid: str, lens: str, part: dict | None) -> list[str]:
    if not part or not part.get("text", "").strip():
        return [f"{tid}: the {lens} lens has no text"]
    out = []
    snippet = part.get("snippet", [])
    if len(snippet) > SNIPPET_LINES:
        out.append(f"{tid}: the {lens} snippet has {len(snippet)} lines (at most {SNIPPET_LINES})")
    out += [f"{tid}: a {lens} snippet line is {len(line)} characters (at most {SNIPPET_WIDTH})"
            for line in snippet if len(line) > SNIPPET_WIDTH]
    if snippet and not part.get("lang"):
        out.append(f"{tid}: the {lens} snippet has no lang")
    return out


def _plain_warnings(tid: str, plain: str) -> list[str]:
    if not plain.strip():
        return [f"{tid}: no plain-English story"]
    out = []
    if "`" in plain or INLINE_CODE.search(plain):
        out.append(f"{tid}: the plain-English story has code marks")
    n = len(SENTENCE_END.split(plain.strip()))
    lo, hi = PLAIN_SENTENCES
    if not lo <= n <= hi:
        out.append(f"{tid}: the plain-English story has {n} sentences ({lo}-{hi})")
    return out


def warnings(data: dict, known: set[str]) -> list[str]:
    """What the build reports as `ccer warning:`. `known` is the task tags ("1.1") the exam has."""
    topics = data["topics"]
    if not topics:
        return []
    out: list[str] = []
    ids = [t["id"] for t in topics]
    out += [f"{i}: two topics share this id" for i in sorted({i for i in ids if ids.count(i) > 1})]
    guide = _guide_runs()
    for t in topics:
        tid = t["id"]
        if not t.get("tasks"):
            out.append(f"{tid}: names no task")
        out += [f"{tid}: task {tag} is not an exam task" for tag in t.get("tasks", []) if tag not in known]
        out += _plain_warnings(tid, t.get("plain", ""))
        for lens in LENSES:
            out += _lens_warnings(tid, lens, t.get(lens))
        texts = [t.get("plain", "")] + [t.get(lens, {}).get("text", "") for lens in LENSES]
        if any(_runs(_words(s)) & guide for s in texts):
            out.append(f"{tid}: copies {COPY_RUN} or more words in a row from a task statement")
    covered = {tag for t in topics for tag in t.get("tasks", [])}
    out += [f"task {tag} is in no topic" for tag in sorted(known - covered)]
    n_scen = {s["n"] for s in scenarios()}
    out += [f'{t["id"]}: scenario {t.get("scenario")!r} is not one of the exam scenarios'
            for t in topics if t.get("scenario") not in n_scen]
    used = {t.get("scenario") for t in topics}
    out += [f"scenario {n} sets no topic's story" for n in sorted(n_scen - used)]
    return out


# ---------------------------------------------------------------- the body


class _Toc:
    """The "On this page" entries: a domain, then its topics."""

    def __init__(self) -> None:
        self.items: list[dict] = []

    def h(self, hid: str, text: str, level: int, tag: str, cls: str, inner: str) -> str:
        self.items.append({"id": hid, "text": text, "level": level})
        return f'<{tag} id="{hid}" class="doc-h {cls}">{inner}</{tag}>'


def _inline(s: str) -> str:
    """Lens text: escaped, with `name` marks shown as code."""
    return INLINE_CODE.sub(lambda m: f"<code>{m.group(1)}</code>", E(s))


def _lens(lens: str, label: str, about: str, part: dict) -> str:
    snippet = part["snippet"]
    code = (f'<pre class="ccer-snip" data-lang="{A(part.get("lang", "text"))}"><code>{E(chr(10).join(snippet))}</code></pre>'
            if snippet else "")
    return (f'<div class="ccer-lens ccer-lens--{lens}" title="{A(about)}"><h4><span class="ccer-letter">{E(label[0])}</span>'
            f'{E(label)}</h4><p>{_inline(part["text"])}</p>{code}</div>')


def _chips(t: Topic, titles: dict[int, str], link: Link) -> str:
    """The topic's task chips, then the scenario its story is set in; each opens its code page."""
    chips = "".join(
        f'<a class="mm-chip" href="{A(link(task_slug(tag)) or "#")}">{E(tag)}</a>' for tag in t["tasks"])
    n = t["scenario"]
    scen = (f'<span class="mm-chips-label ccer-scen-label">Scenario</span><a class="mm-chip ccer-scen" '
            f'href="{A(link(f"scenario-{n}") or "#")}">S{n} \u00b7 {E(titles.get(n, ""))}</a>')
    return f'<p class="mm-chips ccer-tasks"><span class="mm-chips-label">Task statements</span>{chips}{scen}</p>'


def _card(toc: _Toc, n: int, t: Topic, lenses: dict, titles: dict[int, str], link: Link) -> str:
    head = toc.h(f'h-{t["id"]}', t["title"], 2, "h3", "ccer-topic-h", f'<span class="mm-num">{n}</span>{E(t["title"])}')
    grid = "".join(_lens(lens, lenses[lens]["label"], lenses[lens]["about"], t[lens]) for lens in LENSES)
    return (f'<section class="ccer-topic" id="c-{A(t["id"])}">{head}{_chips(t, titles, link)}'
            f'<div class="ccer-plain"><h4>In plain English</h4><p>{E(t["plain"])}</p></div>'
            f'<h4 class="ccer-setup-h">Setup</h4><div class="ccer-lenses">{grid}</div></section>')


def _legend(lenses: dict) -> str:
    items = "".join(
        f'<li class="ccer-lens--{lens}"><span class="ccer-letter">{E(lenses[lens]["label"][0])}</span>'
        f'<b>{E(lenses[lens]["label"])}</b> {E(lenses[lens]["about"])}</li>' for lens in LENSES)
    return f'<ul class="ccer-legend">{items}</ul>'


def render(p: dict, data: dict, domains: dict[int, str], link: Link) -> tuple[str, str, list[dict], str]:
    """The page's source line, lead, "On this page" entries and body. Topics sit under the domain of their first task."""
    toc = _Toc()
    lenses = data["lenses"]
    titles = {s["n"]: s["title"] for s in scenarios()}
    body = [_legend(lenses)]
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
            cards.append(_card(toc, n, t, lenses, titles, link))
        body.append(f'<section class="ccer-dom" style="--dc:var(--dom-{d})">{head}{"".join(cards)}</section>')
    src = f"content/ccer.json \u00b7 {E(p['meta'])}"
    return src, E(data["about"]), toc.items, f'<div class="ccer">{"".join(body)}</div>'
