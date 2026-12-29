"""Draw the figures of the paper from the CSV files in ../data.

Usage: pip install -r requirements.txt; python make_figures.py [output folder]
Writes a PDF for the paper and a PNG for the README.
"""
import csv
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "analysis"))
from resample import by_library, read_by_author
from summary import LANGUAGES, direction, level, update, wilson
DATA = HERE.parent / "data"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
OLD, NEW = "#2a78d6", "#eb6834"  # checked for colour-blind readers
INK, SOFT, GRID, QUIET = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
WIDTH = 6.9  # full text width of the journal page, inches

plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"], "font.size": 8,
    "text.color": INK, "axes.labelcolor": SOFT, "axes.edgecolor": QUIET, "xtick.color": SOFT, "ytick.color": INK,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False, "ytick.major.size": 0,
    "axes.axisbelow": True, "grid.color": GRID, "grid.linewidth": 0.6, "legend.frameon": False, "pdf.fonttype": 42,
})


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{name}.pdf", bbox_inches="tight", metadata={"CreationDate": None})
    fig.savefig(OUT / f"{name}.png", bbox_inches="tight", dpi=200)
    plt.close(fig)


def load(language):
    """All updates of a language with their level, and the confirmed rows that count as a change."""
    with open(DATA / f"{language}_transitions.csv") as f:
        levels = {update(r): level(r) for r in csv.DictReader(f)}
    with open(DATA / f"{language}_confirmed.csv") as f:
        return levels, [r for r in csv.DictReader(f) if r["counted"] == "yes"]


def share_by_level():
    """Left: how often an update of each level changes something. Right: where the changed updates come from."""
    names = [("major", "Major"), ("0.x", "Below 1.0"), ("minor", "Minor")]
    all_levels, all_changed = {}, set()
    for language in LANGUAGES:
        levels, rows = load(language)
        changed = {update(r) for r in rows}
        all_levels |= {(language, u): l for u, l in levels.items()}
        all_changed |= {(language, u) for u in changed}
    fig, (ax, right) = plt.subplots(1, 2, figsize=(WIDTH, 1.75), width_ratios=(1.45, 1))
    for y, (name, _) in enumerate(names):
        group = {u for u, l in all_levels.items() if l == name}
        k, n = len(group & all_changed), len(group)
        low, high = by_library(((u[0], u[1][0]), u in all_changed) for u in sorted(group))  # updates of one library are related
        ax.barh(y, 100 * k / n, height=0.52, color=OLD)
        ax.plot([100 * low, 100 * high], [y, y], color=INK, lw=1)
        ax.text(max(100 * high, 0) + 0.8, y, f"{100 * k / n:.1f}%", va="center", fontsize=8.5, weight="bold")
        ax.text(max(100 * high, 0) + 4.6, y, f"{k} of {n:,}", va="center", fontsize=7, color=SOFT)
        right.barh(y, k, height=0.52, color=OLD)
        right.text(k + 6, y, f"{100 * k / len(all_changed):.0f}%", va="center", fontsize=8.5, weight="bold")
    ax.set_yticks(range(3), [name for _, name in names])
    ax.set_xlim(0, 27)
    ax.set_title("How often an update changes the communication", loc="left", fontsize=8.5, weight="bold")
    right.set_title(f"Where the {len(all_changed)} changed updates come from", loc="left", fontsize=8.5, weight="bold")
    right.set_yticks([])
    right.set_xlim(0, 330)
    for one in (ax, right):
        one.set_ylim(2.5, -0.5)
        one.set_xticks([])
        one.spines["bottom"].set_visible(False)
        one.axvline(0, color=QUIET, lw=1)
    fig.tight_layout(w_pad=2)
    save(fig, "share_by_level")


def attempt_timelines():
    """What does the server see before and after an update? One row per version, one mark per attempt.

    cases.csv holds the examples; cases.jsonl the runs behind them (one of the five repetitions, the one in the middle).
    """
    runs = [json.loads(line) for line in open(HERE / "cases.jsonl")]
    with open(HERE / "cases.csv") as f:
        cases = list(csv.DictReader(f))
    fig, axes = plt.subplots(len(cases), 1, figsize=(WIDTH, 0.9 * len(cases) + 0.2), squeeze=False)
    for ax, case in zip(axes[:, 0], cases):
        end = float(case["seconds"])
        for y, (side, color, marker) in enumerate((("old", OLD, "o"), ("new", NEW, "D"))):
            run = next(r for r in runs if all(r[k] == case[k] for k in ("library", "operation", "fault")) and r["version"] == case[side])
            times = [0]
            for gap in run["gaps"]:
                times.append(times[-1] + gap)
            wait = 660 if run["block_s"] is None else run["block_s"]
            shown = [t for t in times if t <= end]
            ax.plot([0, min(wait, end)], [y, y], color=color, lw=5, alpha=0.22, solid_capstyle="butt")
            for i in range(1, len(shown)):  # attempts that follow at once are drawn side by side
                shown[i] = max(shown[i], shown[i - 1] + end * 0.022)
            ax.plot(shown, [y] * len(shown), marker, color=color, ms=5.5, mec="white", mew=0.7, clip_on=False)
            result = "error" if run["error"] else "success"
            time = f"after {wait:.0f} s" if wait >= 10 else f"after {wait:.2g} s" if wait >= 0.01 else "at once"
            n = run["attempts"]
            ax.text(end * 1.09, y, f"{n:,}", va="center", ha="right", fontsize=9, weight="bold", color=color)
            ax.text(end * 1.105, y, f"attempt{'s' * (n != 1)}, {result} {time}", va="center", fontsize=7, color=INK)
        ax.set_yticks([0, 1], [case["old"], case["new"]], fontsize=7.5)
        ax.set_ylim(1.6, -0.8)
        ax.set_xlim(-end * 0.012, end * 1.4)
        ticks = [t for t in ax.get_xticks() if 0 <= t <= end * 1.001]
        ax.set_xticks(ticks, [f"{t:g} s" for t in ticks], fontsize=6.5)
        ax.tick_params(axis="x", length=0, pad=1)
        ax.spines["bottom"].set_visible(False)
        ax.set_title(case["title"], loc="left", fontsize=8, weight="bold", pad=3)
        ax.grid(axis="x")
    fig.tight_layout(h_pad=0.9)
    save(fig, "attempt_timelines")


def lost_reply():
    """The opening example, as measured in projects/pilot: one lost reply before and after the update of redis-py."""
    fig, axes = plt.subplots(1, 2, figsize=(WIDTH, 2.7))
    lanes = {"rq": 0, "redis-py": 1, "Redis": 2}
    panels = [
        ("redis-py 5.3.1", OLD, [("rq", "redis-py", "add task", 0), ("redis-py", "Redis", "send", 1),
                                 ("Redis", "redis-py", "reply is lost", 2), ("redis-py", "rq", "error", 3)],
         [1], "Program sees an error. The task runs once."),
        ("redis-py 6.0.0", NEW, [("rq", "redis-py", "add task", 0), ("redis-py", "Redis", "send", 1),
                                 ("Redis", "redis-py", "reply is lost", 2), ("redis-py", "Redis", "send again", 3),
                                 ("Redis", "redis-py", "ok", 4), ("redis-py", "rq", "success", 5)],
         [1, 3], "Program sees success. The task runs twice."),
    ]
    for ax, (title, color, messages, stored, result) in zip(axes, panels):
        for name, x in lanes.items():
            ax.plot([x, x], [-0.4, 5.6], color=QUIET, lw=1, zorder=0)
            ax.text(x, -0.7, {"rq": "rq (queue)"}.get(name, name), ha="center", va="bottom", fontsize=8, weight="bold")
        for start, end, label, y in messages:
            a, b = lanes[start], lanes[end]
            lost = "lost" in label
            stop = (a + b) / 2 if lost else b
            ax.annotate("", (stop, y + 0.15), (a, y), arrowprops={
                "arrowstyle": "-" if lost else "-|>", "color": SOFT if lost else color, "lw": 1.5,
                "ls": "--" if lost else "-", "shrinkA": 0, "shrinkB": 0, "mutation_scale": 9})
            if lost:
                ax.plot(stop, y + 0.15, "x", color=INK, ms=7, mew=1.8)
            ax.text((a + b) / 2, y - 0.1, label, ha="center", va="bottom", fontsize=7, color=INK)
        for count, y in enumerate(stored, 1):
            ax.plot(2, y + 0.15, "s", color=color, ms=8, mec="white")
            ax.text(2.1, y + 0.15, f"task stored ({count})", va="center", fontsize=7, color=SOFT)
        ax.set_title(title, fontsize=9, weight="bold", pad=14)
        ax.add_patch(FancyBboxPatch((-0.3, 5.95), 3.1, 1.0, boxstyle="round,pad=0,rounding_size=0.12", facecolor="#e6f0fb" if color == OLD else "#fdece4", edgecolor="none"))
        ax.text(1.25, 6.45, result, ha="center", va="center", fontsize=8, weight="bold")
        ax.set_xlim(-0.35, 2.85)
        ax.set_ylim(7.05, -0.9)
        ax.axis("off")
    fig.tight_layout(w_pad=2)
    save(fig, "lost_reply")


def visibility():
    """What the release notes say about a change, as read by the author."""
    cases = [(row["library"], answer) for row, answer in read_by_author()]
    kinds = [("Named with direction", "clear", OLD), ("Only a hint", "hint", "#9dbfe8"), ("Not mentioned", "none", "#bdbdbd"), ("No release notes", "no notes", "#bdbdbd")]
    fig, ax = plt.subplots(figsize=(WIDTH, 1.35))
    bars(ax, [(name, sum(answer == code for _, answer in cases), len(cases), color, by_library((library, answer == code) for library, answer in cases)) for name, code, color in kinds])
    fig.tight_layout()
    save(fig, "visibility")


def overview():
    """How one update is measured, and what the four questions add."""
    fig, ax = plt.subplots(figsize=(WIDTH, 2.75))

    def box(x, y, w, h, color, edge="none"):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.9", facecolor=color, edgecolor=edge, lw=1))

    def arrow(x1, y1, x2, y2, color=SOFT, style="-|>"):
        ax.annotate("", (x2, y2), (x1, y1), arrowprops={"arrowstyle": style, "color": color, "lw": 1.4, "shrinkA": 0, "shrinkB": 0, "mutation_scale": 9})

    for y, name, color, tint in ((29, "old version", OLD, "#e6f0fb"), (19.5, "new version", NEW, "#fdece4")):
        box(-1.5, y, 25, 7.5, tint)
        ax.text(11, y + 4.9, "same program", ha="center", va="center", fontsize=7, color=SOFT)
        ax.text(11, y + 2.4, f"{name} of the library", ha="center", va="center", fontsize=7, weight="bold", color=color)
        arrow(24.1, y + 3.75, 33.4, y + 3.75, color, "<|-|>")
    ax.text(28.8, 34.4, "requests", ha="center", fontsize=7, color=SOFT)
    box(34, 19.5, 30, 17, "#f4f4f4")
    ax.text(49, 34.2, "Test server", ha="center", va="center", fontsize=8.5, weight="bold")
    faults = [("answers normally", ""), ("answers 503", ""), ("answers 429, wait 2 s", ""), ("resets the connection", ""), ("stays silent", ""), ("loses one reply", "")]
    for i, (text, _) in enumerate(faults):
        y = 31.4 - i * 2.05
        ax.plot(38, y, "o", ms=3.5, color="#1baf7a" if i == 0 else INK)
        ax.text(39.6, y, text, va="center", fontsize=7)
    arrow(64.6, 28, 71.4, 28)
    box(72, 19.5, 28, 17, "#f4f4f4")
    ax.text(86, 34.2, "Compare", ha="center", va="center", fontsize=8.5, weight="bold")
    for i, text in enumerate(("What was sent?", "How many attempts?", "How long until the caller\ngets an answer or an error?")):
        ax.text(75, 30.6 - i * 3.2 - (0.8 if i == 2 else 0), text, va="center", fontsize=7, linespacing=1.3)
    tested = len({row["now"] for row in csv.DictReader(open(DATA / "pairs.csv")) if row["status"] == "tested"})
    libraries, updates = counts()
    with open(DATA / "own_code.csv") as file:
        drawn = sum(r["outcome"] != "left out" for r in csv.DictReader(file))
    steps = [("RQ1", "Changes", f"{updates:,} updates of\n{libraries} libraries"), ("RQ2", "Release notes", f"{len(read_by_author())} cases read:\nare changes named?"),
             ("RQ3", "Projects", f"{tested} projects: tests,\n{drawn} projects: own call"), ("RQ4", "Practices", "comparison, limits,\nand a build test")]
    for i, (question, title, text) in enumerate(steps):
        x = -1.5 + i * 25.8
        ax.plot([x, x + 24], [13.5, 13.5], color=OLD, lw=2, solid_capstyle="butt")
        ax.text(x, 10.7, question, fontsize=8, weight="bold", color=OLD, va="center")
        ax.text(x + 5.4, 10.7, title, fontsize=8, weight="bold", va="center")
        ax.text(x, 5.6, text, fontsize=7, color=INK, va="center", linespacing=1.35)
    for x, text in ((-1.5, "Steps 1–3: install and call"), (34, "Steps 4–5: fail and record"), (72, "Steps 6–8: compare")):
        ax.text(x, 38.6, text, fontsize=7.5, weight="bold", color=OLD, va="center")
    ax.set_xlim(-2, 100.5)
    ax.set_ylim(2.5, 40)
    ax.axis("off")
    save(fig, "overview")


def counts():
    updates = set()
    for language in LANGUAGES:
        with open(DATA / f"{language}_transitions.csv") as file:
            updates |= {(language, *update(row)) for row in csv.DictReader(file)}
    return len({u[:2] for u in updates}), len(updates)


def bars(ax, rows, scale=100):
    """Plain horizontal bars with their 95% interval: label, count, total, colour, and the interval if it is not Wilson's."""
    for y, (_, k, n, color, *interval) in enumerate(rows):
        low, high = interval[0] if interval else wilson(k, n)
        ax.barh(y, scale, height=0.6, color="#f3f3f3")
        ax.barh(y, scale * k / n, height=0.6, color=color)
        ax.plot([scale * low, scale * high], [y, y], color=INK, lw=1.2)
        ax.text(scale * 1.03, y, f"{100 * k / n:.0f}%", va="center", fontsize=8.5, weight="bold")
        ax.text(scale * 1.12, y, f"{k} of {n}  ({100 * low:.0f}–{100 * high:.0f}%)", va="center", fontsize=7.5, color=SOFT)
    ax.set_yticks(range(len(rows)), [row[0] for row in rows], fontsize=8)
    ax.set_ylim(len(rows) - 0.5, -0.5)
    ax.set_xlim(0, scale * 1.5)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)


def reveal():
    """What the comparison finds in three tests, and how often it flags an update that we do not count."""
    with open(DATA / "check_test.csv") as file:
        tested = [r for r in csv.DictReader(file) if r["measured"] == "1"]
    mine, others = ([r for r in tested if r["counted"] == c] for c in "10")
    with open(DATA / "project_check.csv") as file:
        calls = [r for r in csv.DictReader(file) if r["RQ3"] == "changed"]
    with open(DATA / "described_result.csv") as file:
        described = [r for r in csv.DictReader(file) if r["result"] != "could not be run"]
    fig, (ax, low) = plt.subplots(2, 1, figsize=(WIDTH, 1.95), height_ratios=(3, 1.15))
    bars(ax, [("Changed updates of RQ1, measured again", sum(r["known change found"] == "1" for r in mine), len(mine), OLD),
              ("Changed calls of real projects", sum(r["comparison"] == "differs" for r in calls), len(calls), OLD),
              ("Changes that maintainers describe", sum(r["result"] == "shown" and not r["reason"].startswith("429") for r in described), len(described), OLD)])
    ax.set_title("Changes that the comparison finds (more is better)", loc="left", fontsize=8.5, weight="bold")
    bars(low, [("Updates without a counted change", sum(bool(r["alarms"]) for r in others), len(others), NEW)])
    low.set_title("Other updates that it flags (fewer is better)", loc="left", fontsize=8.5, weight="bold")
    fig.tight_layout(h_pad=1)
    save(fig, "reveal")


def projects():
    """Left: do the tests notice the change? Right: does the project's own call change?"""
    with open(DATA / "pairs.csv") as file:
        tested = len({r["now"] for r in csv.DictReader(file) if r["status"] == "tested"})
    with open(DATA / "noticed_causes.csv") as file:
        failing = {r["project"]: r["cause"] for r in csv.DictReader(file)}
    reacted = sum(cause != "interface" for cause in failing.values())
    with open(DATA / "own_code.csv") as file:
        drawn = [r for r in csv.DictReader(file) if r["outcome"] != "left out"]
    count = lambda test: sum(map(test, drawn))
    left = [("Tests stay green", tested - len(failing), QUIET), ("Tests fail for another reason", len(failing) - reacted, QUIET),
            ("Tests react to the change", reacted, NEW)]
    right = [("Yes, only the request", count(lambda r: r["outcome"] == "changed" and r["part"] == "request"), OLD),
             ("Yes, when the service fails", count(lambda r: r["outcome"] == "changed" and r["part"] != "request"), OLD),
             ("No", count(lambda r: r["outcome"] == "same"), QUIET),
             ("No call seen, or not run", count(lambda r: r["outcome"] in ("not reachable", "could not be run")), QUIET)]
    assert sum(n for _, n, _ in right) == len(drawn)
    fig, axes = plt.subplots(1, 2, figsize=(WIDTH, 1.65))
    for ax, rows, title in ((axes[0], left, f"(a) Do the tests notice? ({tested} projects)"), (axes[1], right, f"(b) Does the project's own call change? ({len(drawn)} projects)")):
        top = max(n for _, n, _ in rows)
        for y, (_, n, color) in enumerate(rows):
            ax.barh(y, n, height=0.62, color=color)
            ax.text(n + top * 0.03, y, n, va="center", fontsize=9, weight="bold")
        ax.set_yticks(range(len(rows)), [name for name, _, _ in rows], fontsize=8)
        ax.set_ylim(len(rows) - 0.5, -0.5)
        ax.set_xlim(0, top * 1.15)
        ax.set_xticks([])
        ax.spines["bottom"].set_visible(False)
        ax.set_title(title, loc="right", fontsize=8.5, weight="bold")
    fig.tight_layout(w_pad=2)
    save(fig, "projects")


def routine():
    """What to do when an update arrives: compare, decide, record again, and let the build test guard the result."""
    fig, ax = plt.subplots(figsize=(WIDTH, 2.0))

    def box(x, y, w, h, title, text, color="#f4f4f4", ink=INK):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.8", facecolor=color, edgecolor="none"))
        ax.text(x + w / 2, y + h / 2 + (1.7 if text else 0), title, ha="center", va="center", fontsize=7.4, weight="bold", color=ink)
        ax.text(x + w / 2, y + h / 2 - 1.7, text, ha="center", va="center", fontsize=6.3)

    def arrow(*points):
        xs, ys = zip(*points)
        ax.plot(xs[:-1], ys[:-1], color=SOFT, lw=1.3, solid_capstyle="butt")
        ax.annotate("", points[-1], points[-2], arrowprops={"arrowstyle": "-|>", "color": SOFT, "lw": 1.3, "shrinkA": 0, "shrinkB": 0, "mutation_scale": 9})

    box(-0.4, 10, 14.5, 8, "Update arrives", "new library version")
    box(18, 10, 17.5, 8, "Compare the calls", "normal and with faults", "#e6f0fb", OLD)
    for y, title, text in ((20, "Accept", "the change is harmless"), (10, "Adjust", "set limits or the old value"), (0, "Postpone", "old version, set a date")):
        box(45.5, y, 19.5, 8, title, text, "#fdece4", NEW)
    box(70, 10, 13, 8, "Record again", "store new calls", "#e6f0fb", OLD)
    box(87.5, 10, 12.5, 8, "Build test", "in every build", "#e6f0fb", OLD)
    arrow((14.5, 14), (17.6, 14))
    arrow((35.9, 14), (45.1, 14))
    arrow((42.5, 14), (42.5, 24), (45.1, 24))
    arrow((42.5, 14), (42.5, 4), (45.1, 4))
    ax.text(39.2, 15.0, "changed", ha="center", fontsize=6.5, color=SOFT)
    arrow((26.7, 18.4), (26.7, 31), (93.7, 31), (93.7, 18.4))
    ax.text(58, 32.2, "nothing changed", ha="center", fontsize=6.5, color=SOFT)
    arrow((65.4, 24), (76.5, 24), (76.5, 18.4))
    arrow((65.4, 14), (69.6, 14))
    arrow((83.4, 14), (87.1, 14))
    ax.set_xlim(-0.5, 100.5)
    ax.set_ylim(-0.5, 35)
    ax.axis("off")
    save(fig, "routine")


def main():
    overview()
    routine()
    lost_reply()
    share_by_level()
    reveal()
    projects()
    visibility()
    attempt_timelines()


if __name__ == "__main__":
    main()
