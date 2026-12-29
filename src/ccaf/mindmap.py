"""The Mindmap: the whole CCAF exam as one tree on one page.

Published at /CCAF/mindmap, listed in the left menu and on the home page as
its own group, just before the Final Cheat Sheet. Top to bottom:

1. The root: the exam, with its counts.
2. A branch per domain, a card per task statement: its flow, its concepts and
   its anti-patterns with their fixes. The title opens the task's code page.
3. A branch for the scenarios, a card each: its flow, and the tasks its
   practice questions test. The title opens the scenario's live example.

Nothing is written here: the flows come from content/workflows.json, the
concepts and anti-patterns from content/concepts.json, and the tasks a scenario
tests from the practice assessments. build_site.py calls page() to add the page
and render() to draw its body, which it puts in the frame it shares with the
Final Cheat Sheet (doc_shell). app.js plays each flow as it scrolls into view.
"""

from __future__ import annotations

import html
import re
from typing import Callable

from ccaf_content import workflows_for
from final_sheet import task_tag, tasks_in

GROUP = "Mindmap"
SLUG = "mindmap"

# A flow's lane with one of these labels shows the mistake the page teaches.
ANTI_LANE = re.compile(r"^(Before|Single pass|Prose loop|Import trap|Anti-pattern)$")

# Where a concept's or a card's `to` leads: "task-1-1" -> its code page's address, or None.
Link = Callable[[str], "str | None"]
# scenario number -> the task tags ("1.4") its practice questions test
ScenarioTasks = dict[int, set[str]]

E = lambda s: html.escape(s, quote=False)  # noqa: E731
A = lambda s: html.escape(s, quote=True)  # noqa: E731


# ---------------------------------------------------------------- the page dict


def page(concepts: dict, domains: dict[int, str], content: list[dict], tested: ScenarioTasks, index: int) -> dict:
    """The page as build_site lists it. `content` is the scenario and task pages. `blocks` hold its text as plain
    blocks, so "Ask about this page" can read it."""
    n_tasks = sum(len(tasks_in(concepts, d)) for d in domains)
    scenarios = [p for p in content if p["slug"].startswith("scenario-")]
    return {
        "index": index, "serial": "Mindmap", "title": "The whole exam on one map",
        "group": GROUP, "slug": SLUG, "sort": (12, 0),
        "source": {"book": "content", "sheet": "concepts.json"},
        "blocks": _blocks(concepts, domains), "workflows": [],
        "titles": {p["slug"]: p["title"] for p in content}, "scenarios": scenarios, "tested": tested,
        "meta": f"{len(domains)} domains \u00b7 {n_tasks} tasks \u00b7 {len(scenarios)} scenarios",
        "search": "mindmap mind map tree overview domains tasks scenarios flows concepts anti-patterns",
    }


def _blocks(concepts: dict, domains: dict[int, str]) -> list[dict]:
    def text(lines: list[str]) -> dict:
        return {"kind": "prose", "rows": [], "lines": lines}

    out = [text([f"Domain {d}: {name}. {concepts['domains'][d]['summary']}" for d, name in domains.items()])]
    for slug, t in concepts["tasks"].items():
        out.append(text([f"Task {task_tag(slug)}:"] + [c["text"] for c in t["concepts"]]
                        + [f'Anti-pattern: {a["mistake"]}. Fix: {a["fix"]}' for a in t["antipatterns"]]))
    return out


# ---------------------------------------------------------------- flows


def _lane(lane: dict, labelled: bool) -> str:
    """One lane of numbered steps, with its return arrow if it loops. `--i` is a step's place in the whole flow, which
    times its animation; the arrow after a step belongs to that step."""
    first, last = lane["steps"][0]["n"], lane["steps"][-1]["n"]
    steps = "".join(
        f'<li class="flow-step" style="--i:{s["n"] - 1}"><b class="flow-n">{s["n"]}</b>'
        f'<span class="flow-text">{E(s["text"])}</span>'
        + ('<span class="flow-arrow" aria-hidden="true"></span>' if s["n"] < last else "") + "</li>"
        for s in lane["steps"]
    )
    loop = f'<span class="flow-loop" style="--i:{last}"><span>\u21ba back to {first}</span></span>' if lane["loop"] else ""
    label = f'<span class="flow-label">{E(lane["label"])}</span>' if labelled else ""
    cls = "flow-lane" + (" is-loop" if lane["loop"] else "") + (" flow-lane--anti" if ANTI_LANE.search(lane["label"]) else "")
    return (f'<div class="{cls}">{label}<div class="flow-track" style="--n:{len(lane["steps"])}">'
            f'<ol class="flow-steps" start="{first}">{steps}</ol>{loop}</div></div>')


def render_flows(slug: str, workflows: dict[str, dict]) -> str:
    """The flow (or flows) drawn for a page: a scenario, a task, or a CCER topic ("ccer-mcp")."""
    out = []
    for w in workflows_for(slug, workflows):
        labelled = any(lane["label"] for lane in w["lanes"])
        lanes = "".join(_lane(lane, labelled) for lane in w["lanes"])
        out.append(f'<figure class="flow mm-flow{" has-labels" if labelled else ""}" aria-label="Flow: {A(w["title"])}">'
                   f'<figcaption class="flow-head"><span>{E(w["title"])}</span>'
                   '<button class="flow-replay" type="button">Replay \u25b6</button></figcaption>'
                   f'<div class="flow-lanes">{lanes}</div></figure>')
    return "".join(out)


# ---------------------------------------------------------------- cards and branches


class _Toc:
    """The "On this page" entries; a heading's id comes from its task or domain, so the addresses stay the same."""

    def __init__(self) -> None:
        self.items: list[dict] = []

    def h(self, hid: str, text: str, level: int, tag: str, cls: str, inner: str) -> str:
        self.items.append({"id": hid, "text": text, "level": level})
        return f'<{tag} id="{hid}" class="doc-h {cls}">{inner}</{tag}>'


def _linked(inner: str, to: str, slug: str, link: Link) -> str:
    """The text of a branch. It is a link only when it leads somewhere the card's own title doesn't."""
    href = link(to) if to != slug else None
    return f'<a href="{A(href)}">{inner}</a>' if href else inner


def _card(toc: _Toc, slug: str, num: str, title: str, link: Link, body: str) -> str:
    """A task's or a scenario's card. Its title opens the code page."""
    anchor = slug.removeprefix("task-")
    inner = f'<a href="{A(link(slug) or "#m-" + anchor)}"><span class="mm-num">{E(num)}</span>{E(title)}</a>'
    head = toc.h(f"h-{anchor}", f"{num} {title}", 2, "h3", "mm-task-h", inner)
    return f'<section class="mm-task mm-block" id="m-{anchor}">{head}{body}</section>'


def _branches(slug: str, t: dict, link: Link) -> str:
    """A task's concepts beside its anti-patterns."""
    concepts = "".join(f'<li>{_linked(E(c["text"]), c["to"], slug, link)}</li>' for c in t["concepts"])
    anti = "".join(
        "<li>" + _linked(f'<span class="mm-bad">{E(a["mistake"])}</span><span class="mm-fix">{E(a["fix"])}</span>',
                         a["to"], slug, link) + "</li>"
        for a in t["antipatterns"])
    return ('<div class="mm-branches">'
            f'<div class="mm-br mm-br--concepts"><h4>Concepts</h4><ul>{concepts}</ul></div>'
            f'<div class="mm-br mm-br--anti"><h4>Anti-patterns \u2192 fix</h4><ul>{anti}</ul></div></div>')


def _tested(tags: set[str]) -> str:
    """The tasks a scenario's practice questions test, each a link to its card on this page."""
    if not tags:
        return ""
    chips = "".join(f'<a class="mm-chip" href="#m-{tag.replace(".", "-")}">{E(tag)}</a>'
                    for tag in sorted(tags, key=lambda tag: [int(x) for x in tag.split(".")]))
    return f'<p class="mm-chips"><span class="mm-chips-label">Tests tasks</span>{chips}</p>'


def _branch(head: str, colour: str, summary: str, cards: list[str]) -> str:
    return (f'<section class="mm-dom" style="--dc:var(--dom-{colour})">{head}'
            f'<p class="mm-sum">{E(summary)}</p><div class="mm-tasks">{"".join(cards)}</div></section>')


def _branch_head(toc: _Toc, hid: str, text: str, badge: str, name: str) -> str:
    return toc.h(hid, text, 1, "h2", "mm-dom-h", f'<span class="mm-dnum">{badge}</span>{E(name)}')


def render(p: dict, concepts: dict, domains: dict[int, str], workflows: dict[str, dict],
           link: Link) -> tuple[str, str, list[dict], str]:
    """The page's source line, lead, "On this page" entries and body."""
    toc = _Toc()
    body = [f'<div class="mm-root"><b>Claude Certified Architect: Foundations</b><span>{E(p["meta"])}</span></div>']
    for d, name in domains.items():
        head = _branch_head(toc, f"d-{d}", f"Domain {d}: {name}", f"D{d}", name)
        cards = [_card(toc, slug, task_tag(slug), p["titles"][slug], link, render_flows(slug, workflows) + _branches(slug, t, link))
                 for slug, t in tasks_in(concepts, d)]
        body.append(_branch(head, str(d), concepts["domains"][d]["summary"], cards))
    head = _branch_head(toc, "scenarios", "Scenarios", "S", "Scenarios")
    cards = []
    for q in p["scenarios"]:
        n = int(q["slug"].removeprefix("scenario-"))
        cards.append(_card(toc, q["slug"], f"S{n}", q["title"], link,
                           render_flows(q["slug"], workflows) + _tested(p["tested"].get(n, set()))))
    body.append(_branch(head, "s", "The exam's scenarios: each one's flow, and the task statements its practice "
                        "questions test.", cards))
    n_concepts = sum(len(t["concepts"]) for t in concepts["tasks"].values())
    n_anti = sum(len(t["antipatterns"]) for t in concepts["tasks"].values())
    src = f"content/workflows.json and content/concepts.json \u00b7 {n_concepts} concepts, {n_anti} anti-patterns"
    lead = ("Every domain, task statement and scenario on one map, top to bottom. Each task shows how it flows, its "
            "concepts, and its anti-patterns with their fixes. A card's title opens its code.")
    return src, E(lead), toc.items, f'<div class="mm">{"".join(body)}</div>'
