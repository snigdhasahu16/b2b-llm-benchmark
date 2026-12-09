"""Read results.csv and save two charts to charts/.

    python make_charts.py

Outputs:
    charts/accuracy_by_category.png  accuracy per question category, per model
    charts/failure_causes.png        count of failed answers by cause, per model

results.csv is only read, never written. Every number in the charts is derived
from it. The script also compares its per-question verdicts with the "Model, Accurate,
Failed" rows in the sheet. Those rows count Gemini's Zepto answer as accurate;
the author has since ruled it a failure (see COUNT_FORMAT_ISSUES_AS_FAILURES),
so a difference for that reason is reported but not treated as an error.
"""

import csv
import sys
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent
CSV_PATH = ROOT / "results.csv"
OUT_DIR = ROOT / "charts"

MODELS = ["Gemini", "Claude"]
COLORS = {"Gemini": "#257de0", "Claude": "#f47230"}
TEXT = "#191919"
TEXT_2 = "#666666"
GRID = "#e5e5e5"

# Question category, matched by a phrase in the question text. These labels are
# an editorial grouping added for the charts; the CSV has no category column.
CATEGORIES = [
    ("Head of Growth", "Leadership"),
    ("valuation", "Funding"),
    ("employees", "Headcount"),
    ("co-founders", "Founders"),
    ("price", "Pricing"),
]

# Gemini's Zepto answer is noted as "Returned 2 people instead of 1" but is not
# called stale. The sheet's total rows (Gemini 3/5) count it as accurate; the
# author has ruled it a failure, giving 2/5 for each model. Set to False to
# reproduce the sheet's original totals.
COUNT_FORMAT_ISSUES_AS_FAILURES = True


def category_for(question):
    for phrase, label in CATEGORIES:
        if phrase.lower() in question.lower():
            return label
    return "Other"


def failure_cause(note):
    n = note.lower()
    if "press release" in n:
        return "Stale press release"
    if "10-k" in n:
        return "Stale vs. SEC 10-K"
    if "price" in n or "pricing" in n:
        return "Stale vs. pricing page"
    if "stale" in n:
        return "Stale (other)"
    return "Returned extra people"


def model_notes(why):
    """Split the 'Why it failed' text into a per-model note."""
    text = why.strip()
    if text.lower().startswith("n/a") and "both accurate" in text.lower():
        return {m: None for m in MODELS}
    if text.lower().startswith("both"):
        return {m: text for m in MODELS}
    notes = {m: None for m in MODELS}
    for part in text.split(";"):
        if ":" in part:
            name, note = part.split(":", 1)
            name = name.strip()
            if name in notes:
                notes[name] = note.strip()
    return notes


def is_failure(note):
    if note is None:
        return False
    if "stale" in note.lower():
        return True
    return COUNT_FORMAT_ISSUES_AS_FAILURES


def load():
    with CSV_PATH.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))

    start = next(i for i, r in enumerate(rows) if r and r[0].strip() == "Question")
    questions, summary = [], {}
    for r in rows[start + 1:]:
        if r and r[0].strip().upper().startswith("TOTAL ACCURACY"):
            break
        if r and r[0].strip():
            questions.append({"question": r[0].strip(), "why": r[3].strip()})
    for r in rows:
        if len(r) >= 4 and r[1].strip() in MODELS and r[2].strip().isdigit():
            summary[r[1].strip()] = (int(r[2]), int(r[3]))

    for q in questions:
        q["category"] = category_for(q["question"])
        notes = model_notes(q["why"])
        q["failed"] = {m: is_failure(notes[m]) for m in MODELS}
        q["cause"] = {m: failure_cause(notes[m]) if q["failed"][m] else None for m in MODELS}
    return questions, summary


def check_against_sheet(questions, summary):
    ok = True
    for m in MODELS:
        failed = sum(q["failed"][m] for q in questions)
        mine = (len(questions) - failed, failed)
        if m in summary and summary[m] != mine:
            print(f"Note: {m} sheet total is accurate/failed = {summary[m]}, "
                  f"verdicts here give {mine}", file=sys.stderr)
            ok = False
    # A difference is expected only when format-only notes are counted as failures.
    return ok or COUNT_FORMAT_ISSUES_AS_FAILURES


def style(ax):
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(TEXT_2)
    ax.tick_params(colors=TEXT_2, labelcolor=TEXT, length=0)
    ax.set_axisbelow(True)


def chart_accuracy(questions):
    cats = list(dict.fromkeys(q["category"] for q in questions))
    acc = {m: [] for m in MODELS}
    n = []
    for c in cats:
        qs = [q for q in questions if q["category"] == c]
        n.append(len(qs))
        for m in MODELS:
            acc[m].append(100 * sum(not q["failed"][m] for q in qs) / len(qs))

    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
    width = 0.36
    x = range(len(cats))
    for i, m in enumerate(MODELS):
        xs = [xi + (i - 0.5) * (width + 0.02) for xi in x]
        bars = ax.bar(xs, acc[m], width, color=COLORS[m], label=m)
        for b, v in zip(bars, acc[m]):
            ax.text(b.get_x() + b.get_width() / 2, v + 2, f"{v:.0f}%",
                    ha="center", va="bottom", fontsize=8, color=TEXT)
    ax.set_xticks(list(x))
    ax.set_xticklabels([f"{c}\n(n={k})" for c, k in zip(cats, n)])
    ax.set_ylim(0, 115)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_yticklabels([f"{t}%" for t in [0, 25, 50, 75, 100]])
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    style(ax)
    total = {m: sum(not q["failed"][m] for q in questions) for m in MODELS}
    ax.set_title("Accuracy by question category", loc="left", color=TEXT, fontsize=12, pad=22)
    ax.text(0, 1.02, "  ".join(f"{m}: {total[m]}/{len(questions)}" for m in MODELS)
            + "   (each category has a single question)",
            transform=ax.transAxes, fontsize=8, color=TEXT_2, va="bottom")
    ax.legend(frameon=False, loc="lower right", bbox_to_anchor=(1, 1.0), ncol=2)
    fig.tight_layout()
    path = OUT_DIR / "accuracy_by_category.png"
    fig.savefig(path)
    plt.close(fig)
    return path


def chart_failures(questions):
    counts = {m: Counter(q["cause"][m] for q in questions if q["failed"][m]) for m in MODELS}
    causes = sorted({c for m in MODELS for c in counts[m]},
                    key=lambda c: -sum(counts[m][c] for m in MODELS))

    fig, ax = plt.subplots(figsize=(8, 3.8), dpi=150)
    height = 0.36
    y = list(range(len(causes)))
    for i, m in enumerate(MODELS):
        ys = [yi + (i - 0.5) * (height + 0.02) for yi in y]
        vals = [counts[m][c] for c in causes]
        bars = ax.barh(ys, vals, height, color=COLORS[m], label=m)
        for b, v in zip(bars, vals):
            ax.text(v + 0.05, b.get_y() + b.get_height() / 2, str(v),
                    va="center", fontsize=8, color=TEXT)
    ax.set_yticks(y)
    ax.set_yticklabels(causes)
    ax.invert_yaxis()
    top = max([counts[m][c] for m in MODELS for c in causes] + [1])
    ax.set_xlim(0, top + 0.6)
    ax.set_xticks(range(0, top + 1))
    ax.set_xlabel("Failed answers", color=TEXT_2)
    ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    style(ax)
    ax.set_title("Failure causes", loc="left", color=TEXT, fontsize=12)
    ax.legend(frameon=False, loc="lower right")
    fig.tight_layout()
    path = OUT_DIR / "failure_causes.png"
    fig.savefig(path)
    plt.close(fig)
    return path


def main():
    questions, summary = load()
    if not check_against_sheet(questions, summary):
        sys.exit(1)
    OUT_DIR.mkdir(exist_ok=True)
    for q in questions:
        verdict = ", ".join(f"{m} {'fail' if q['failed'][m] else 'ok'}" for m in MODELS)
        print(f"[{q['category']}] {verdict}")
    print("Wrote", chart_accuracy(questions))
    print("Wrote", chart_failures(questions))


if __name__ == "__main__":
    main()
