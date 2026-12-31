"""Draw the seven figures of the journal article, one column wide (8.9 cm), from the CSV files in ../../data.

Usage: pip install -r ../requirements.txt; python figures.py     Output: one PNG per figure in this folder
"""
import csv, json, os, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.argv = sys.argv[:1]
import make_figures as mf
from make_figures import plt, FancyBboxPatch, OLD, NEW, INK, SOFT, QUIET, DATA
W = 3.5
os.chdir(DATA.parent / "analysis")  # the helpers of the study read ../data
plt.rcParams.update({"font.family": "sans-serif", "font.size": 8})


def save(fig, name):
    for t in fig.findobj(plt.Text): t.set_text(re.sub(r"(\d)%", r"\1 %", t.get_text()))
    fig.savefig(HERE / f"{name}.png", dpi=600, bbox_inches="tight", pad_inches=0.02); plt.close(fig)


def lost_reply():
    fig, axes = plt.subplots(1, 2, figsize=(W, 2.35))
    panels = [("redis-py 5.3.1", OLD, "#e6f0fb", [(0, 1, "enqueue task", 0), (1, 0, "reply is lost", 1.2)], [0], "Application: error\nTask runs once"),
              ("redis-py 6.0.0", NEW, "#fdece4", [(0, 1, "enqueue task", 0), (1, 0, "reply is lost", 1.2), (0, 1, "retry", 2.4), (1, 0, "success", 3.6)], [0, 2.4], "Application: success\nTask runs twice")]
    for ax, (title, color, tint, messages, stored, result) in zip(axes, panels):
        for x, name in ((0, "Client"), (1, "Redis")):
            ax.plot([x, x], [-0.5, 4.3], color=QUIET, lw=1, zorder=0); ax.text(x, -0.75, name, ha="center", va="bottom", fontsize=8)
        for a, b, label, y in messages:
            lost = "lost" in label; stop = .5 if lost else b
            ax.annotate("", (stop, y + .2), (a, y), arrowprops={"arrowstyle": "-" if lost else "-|>", "color": SOFT if lost else color, "lw": 1.5, "ls": "--" if lost else "-", "shrinkA": 0, "shrinkB": 0, "mutation_scale": 9})
            if lost: ax.plot(stop, y + .2, "x", color=INK, ms=7, mew=1.8)
            ax.text(.5, y - .12, label, ha="center", va="bottom", fontsize=8)
        for n, y in enumerate(stored, 1):
            ax.plot(1, y + .2, "s", color=color, ms=8, mec="white"); ax.text(1.09, y + .2, f"stored\n({n})", va="center", fontsize=7.5, color=SOFT)
        ax.set_title(title, fontsize=9, weight="bold", pad=10, x=.45)
        ax.add_patch(FancyBboxPatch((-.2, 4.55), 1.65, 1.5, boxstyle="round,pad=0,rounding_size=0.1", facecolor=tint, edgecolor="none"))
        ax.text(.62, 5.3, result, ha="center", va="center", fontsize=8, weight="bold", linespacing=1.3)
        ax.set_xlim(-.22, 1.5); ax.set_ylim(6.1, -1); ax.axis("off")
    fig.tight_layout(w_pad=.6); save(fig, "lost_reply")


def axis(ax, label, x=True):
    """Visible axes with ticks, a light grid and a label with the unit."""
    for s in ("left", "bottom"): ax.spines[s].set_visible(True); ax.spines[s].set_color(INK); ax.spines[s].set_linewidth(.7)
    ax.tick_params(length=2.5, width=.7, color=INK, labelcolor=INK, labelsize=8); ax.grid(axis="x" if x else "y"); ax.set_axisbelow(True)
    (ax.set_xlabel if x else ax.set_ylabel)(label, fontsize=8, color=INK)


def model():
    """Equation (1) without backoff, and the two measured points of PyGithub."""
    fig, ax = plt.subplots(figsize=(W, 2.35)); n = range(1, 12)
    for limit, c, m in ((30, "#7a7a7a", "^"), (15, NEW, "D"), (5, OLD, "o")):
        ax.plot(n, [k * limit for k in n], color=c, lw=1.4, marker=m, ms=3.5, label=f"Timeout $t$ = {limit} s")
    ax.plot([1, 11], [15, 165], "o", ms=10, mfc="none", mec=INK, mew=1.2, ls="none", label="Measured, PyGithub")
    ax.axhline(20, color=INK, lw=1, ls="--", label="Deadline $D$ = 20 s")
    axis(ax, "Blocking time $W$ (s)", x=False); ax.set_xlabel("Number of attempts $n$", fontsize=8, color=INK); ax.set_xticks(range(1, 12)); ax.set_xlim(.5, 11.6); ax.set_ylim(0, 345)
    ax.legend(fontsize=8, loc="upper left", handlelength=1.8, labelspacing=.3); fig.tight_layout(); save(fig, "model")


def attempts():
    """Cumulative number of attempts at the server; a cross marks the moment when the caller receives the error."""
    runs = [json.loads(l) for l in open(mf.HERE / "cases.jsonl")]
    cases = {c["library"]: c for c in csv.DictReader(open(mf.HERE / "cases.csv"))}
    fig, axes = plt.subplots(2, 1, figsize=(W, 3.7))
    for ax, name, title, top in zip(axes, ("mixpanel", "pygithub"), ("(a)", "(b)"), (6, 13)):
        case = cases[name]
        for side, c, m, z in (("old", OLD, "o", 6), ("new", NEW, "D", 3)):
            run = next(r for r in runs if all(r[k] == case[k] for k in ("library", "operation", "fault")) and r["version"] == case[side])
            at = [0]
            for g in run["gaps"]: at.append(at[-1] + g)
            assert len(at) == run["attempts"]; k = list(range(1, len(at) + 1)); end = max(run["block_s"], at[-1])
            ax.step(at + [end], k + [k[-1]], where="post", color=c, lw=1.5 if z == 3 else 3, zorder=z, label=f"Version {case[side]}"); ax.plot(at, k, m, color=c, ms=4 if z == 3 else 8, zorder=z); ax.plot(end, k[-1], "x", color=INK, ms=6, mew=1.5, zorder=9)
        ax.plot([], [], "x", color=INK, ms=6, mew=1.6, ls="none", label="Error returned to caller")
        axis(ax, "Cumulative attempts", x=False); ax.set_xlabel("Time since the call (s)", fontsize=8, color=INK); ax.set_ylim(0, top); ax.set_xlim(left=-.03 * ax.get_xlim()[1])
        ax.set_title(title, loc="left", fontsize=8, weight="bold"); ax.legend(fontsize=7.5, loc="upper left", handlelength=1.5, labelspacing=.25, borderpad=.2)
    axes[0].set_ylim(0, 8); axes[1].set_ylim(0, 17); fig.tight_layout(h_pad=.8); save(fig, "attempts")


def settings():
    N = {k: float(v) for k, v in re.findall(r"newcommand\{\\(nSet\w+Pct)\}\{([\d.]+)\}", (HERE.parent.parent / "paper/numbers.tex").read_text())}
    series = [("Default configuration", "#bdbdbd", [None, N["nSetDefaultBoundedPct"], None]), ("Timeout 5 s, two retries", OLD, [N["nSetTwoGonePct"], N["nSetTwoBoundedPct"], N["nSetTwoSurvivesPct"]]),
              ("Timeout 5 s, no retries", NEW, [N["nSetNoneGonePct"], N["nSetNoneBoundedPct"], N["nSetNoneSurvivesPct"]])]
    fig, ax = plt.subplots(figsize=(W, 2.5))
    for i, (name, c, values) in enumerate(series):
        for x, v in enumerate(values):
            pos = x + (i - 1) * .27
            if v is None: ax.text(pos, 1.5, "n/a", ha="center", va="bottom", fontsize=7.5, color=SOFT); continue
            ax.bar(pos, v, width=.25, color=c); ax.text(pos, v + 1.5, f"{v:.0f}", ha="center", va="bottom", fontsize=8)
        ax.bar(0, 0, color=c, label=name)
    axis(ax, "Proportion of calls (%)", x=False); ax.set_xticks(range(3), ["Version difference\nremoved", "Call bounded in\nboth versions", "Success after\nlost reply"], fontsize=8); ax.tick_params(axis="x", length=0)
    ax.set_ylim(0, 135); ax.set_yticks(range(0, 101, 20)); ax.legend(fontsize=7.5, loc="upper left", ncols=1, labelspacing=.2, handlelength=1.2, borderpad=.1); fig.tight_layout(); save(fig, "settings")


def reveal():
    tested = [r for r in csv.DictReader(open(DATA / "check_test.csv")) if r["measured"] == "1"]
    mine, others = ([r for r in tested if r["counted"] == c] for c in "10")
    calls = [r for r in csv.DictReader(open(DATA / "project_check.csv")) if r["RQ3"] == "changed"]
    described = [r for r in csv.DictReader(open(DATA / "described_result.csv")) if r["result"] != "could not be run"]
    rows = [("Changed updates,\nmeasured again", sum(r["known change found"] == "1" for r in mine), len(mine), OLD), ("Changed calls\nof real projects", sum(r["comparison"] == "differs" for r in calls), len(calls), OLD),
            ("Changes described\nby maintainers", sum(r["result"] == "shown" and not r["reason"].startswith("429") for r in described), len(described), OLD), ("Other updates\nthat it flags", sum(bool(r["alarms"]) for r in others), len(others), NEW)]
    fig, ax = plt.subplots(figsize=(W, 2.1))
    for y, (_, k, n, c) in enumerate(rows):
        lo, hi = mf.wilson(k, n); ax.barh(y, 100 * k / n, height=.55, color=c); ax.plot([100 * lo, 100 * hi], [y, y], color=INK, lw=1.2)
        ax.text(104, y, f"{100 * k / n:.0f}%", va="center", fontsize=8.5, weight="bold"); ax.text(128, y, f"{k} of {n}", va="center", fontsize=8, color=SOFT)
    ax.set_yticks(range(4), [r[0] for r in rows], fontsize=8); ax.set_ylim(3.5, -.5); ax.set_xlim(0, 165); axis(ax, "Proportion of updates or calls (%)"); ax.set_xticks(range(0, 101, 20)); ax.xaxis.set_label_coords(50 / 165, -.17)
    fig.tight_layout(); save(fig, "reveal")


def levels():
    names = [("major", "Major"), ("0.x", "Below 1.0"), ("minor", "Minor")]; every, changed = {}, set()
    for language in mf.LANGUAGES:
        lv, rows = mf.load(language); every |= {(language, u): l for u, l in lv.items()}; changed |= {(language, mf.update(r)) for r in rows}
    fig, axes = plt.subplots(2, 1, figsize=(W, 3.0))
    for y, (code, _) in enumerate(names):
        g = {u for u, l in every.items() if l == code}; k, n = len(g & changed), len(g)
        lo, hi = mf.by_library(((u[0], u[1][0]), u in changed) for u in sorted(g))
        axes[0].barh(y, 100 * k / n, height=.55, color=OLD); axes[0].plot([100 * lo, 100 * hi], [y, y], color=INK, lw=1.1)
        axes[0].text(100 * hi + .8, y, f"{100 * k / n:.1f}%", va="center", fontsize=8.5, weight="bold"); axes[0].text(100 * hi + 5.6, y, f"{k} of {n:,}", va="center", fontsize=8, color=SOFT)
        axes[1].barh(y, k, height=.55, color=NEW); axes[1].text(k + 6, y, f"{100 * k / len(changed):.0f}%", va="center", fontsize=8.5, weight="bold")
    axes[0].set_xlim(0, 31); axes[1].set_xlim(0, 380)
    for ax, title in zip(axes, ("(a)", "(b)")):
        ax.set_title(title, loc="left", fontsize=8, weight="bold", x=-.2); ax.set_yticks(range(3), [n for _, n in names], fontsize=8); ax.set_ylim(2.5, -.5)
    axis(axes[0], "Proportion of updates (%)"); axis(axes[1], "Number of changed updates"); fig.tight_layout(h_pad=.8); save(fig, "levels")


def detection():
    cases = [a for _, a in mf.read_by_author()]
    tested = len({r["now"] for r in csv.DictReader(open(DATA / "pairs.csv")) if r["status"] == "tested"}); causes = [r["cause"] for r in csv.DictReader(open(DATA / "noticed_causes.csv"))]
    api = causes.count("interface"); hit = len(causes) - api
    a = [("Named with direction", cases.count("clear"), OLD), ("Hint only", cases.count("hint"), "#9dbfe8"), ("Not mentioned", cases.count("none"), "#bdbdbd"), ("No release notes", cases.count("no notes"), "#bdbdbd")]
    b = [("Tests pass", tested - len(causes), "#bdbdbd"), ("Fail: API change", api, "#bdbdbd"), ("Fail: communication", hit, NEW)]
    fig, axes = plt.subplots(2, 1, figsize=(W, 3.3), height_ratios=(4, 3))
    for ax, rows, title in ((axes[0], a, "(a)"), (axes[1], b, "(b)")):
        total = sum(r[1] for r in rows); assert total in (len(cases), tested)
        for y, (_, k, c) in enumerate(rows):
            ax.barh(y, 100 * k / total, height=.58, color=c); ax.text(100 * k / total + 2, y, f"{100 * k / total:.0f}%", va="center", fontsize=8.5, weight="bold"); ax.text(100 * k / total + 19, y, f"({k})", va="center", fontsize=8, color=SOFT)
        ax.set_yticks(range(len(rows)), [r[0] for r in rows], fontsize=8); ax.set_ylim(len(rows) - .5, -.5); ax.set_xlim(0, 132); axis(ax, "Proportion of cases (%)" if ax is axes[0] else "Proportion of projects (%)"); ax.set_xticks(range(0, 101, 20)); ax.set_title(title, loc="left", fontsize=8, weight="bold", x=-.45)
    fig.tight_layout(h_pad=.8); save(fig, "detection")


for f in (lost_reply, model, attempts, reveal, levels, detection, settings): f()
