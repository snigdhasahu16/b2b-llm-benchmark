"""Read results.csv and save two charts to charts/.

    python make_charts.py

Outputs:
    charts/scorecard.png       one row per question, a pass/miss mark per model,
                               and a short reason for each miss
    charts/failure_causes.png  count of missed answers by cause, per model

results.csv is only read, never written. Every number in the charts, including
the figures in the miss reasons, is pulled from the CSV text. The script checks
its per-question verdicts against the sheet's "Model, Accurate, Failed" rows and
stops with an error if they disagree.
"""

import csv
import re
import sys
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
matplotlib.rcParams["text.parse_math"] = False  # keep "$800" literal
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parent
CSV_PATH = ROOT / "results.csv"
OUT_DIR = ROOT / "charts"

MODELS = ["Gemini", "Claude"]
COLORS = {"Gemini": "#257de0", "Claude": "#f47230"}
PASS = "#008a17"
MISS = "#d03b3b"
PASS_BG = "#e8f5ea"
MISS_BG = "#fbeaea"
TEXT = "#191919"
TEXT_2 = "#666666"
GRID = "#e5e5e5"

# Short label per question, matched by a phrase in the question text. These
# labels are an editorial grouping; the CSV has no category column.
QUESTIONS = [
    ("Head of Growth", "Leadership", "Zepto growth/marketing head"),
    ("valuation", "Funding", "Razorpay latest valuation"),
    ("employees", "Headcount", "Freshworks employee count"),
    ("co-founders", "Founders", "OpenFunnel co-founders"),
    ("price", "Pricing", "HubSpot Marketing Pro price"),
]

STALE_CAUSES = {"press_release", "10k", "pricing", "stale_other"}
CAUSE_LABELS = {
    "press_release": "Stale press release",
    "10k": "Stale headcount (vs. SEC 10-K)",
    "pricing": "Stale price (vs. pricing page)",
    "stale_other": "Stale data (other)",
    "extra_people": "Wrong number of names",
}


def labels_for(question):
    for phrase, category, short in QUESTIONS:
        if phrase.lower() in question.lower():
            return category, short
    return "Other", question[:40]


def cause_of(note):
    n = note.lower()
    if "press release" in n:
        return "press_release"
    if "10-k" in n:
        return "10k"
    if "price" in n:
        return "pricing"
    if "stale" in n:
        return "stale_other"
    return "extra_people"


def short_reason(cause, note):
    """A few words for the scorecard, with figures taken from the note itself."""
    if cause == "press_release":
        year = re.search(r"\b(19|20)\d{2}\b", note)
        return f"stale {year.group(0)} source" if year else "stale source"
    if cause == "10k":
        nums = re.findall(r"\d{1,3}(?:,\d{3})+", note)
        return f"{nums[0]} vs {nums[-1]} in 10-K" if len(nums) >= 2 else "stale vs 10-K"
    if cause == "pricing":
        prices = re.findall(r"\$[\d,]+", note)
        return f"{prices[0]} vs {prices[-1]}" if len(prices) >= 2 else "stale price"
    if cause == "extra_people":
        m = re.search(r"(\d+) people instead of (\d+)", note)
        return f"{m.group(1)} names for {m.group(2)} role" if m else "wrong number of names"
    return "stale data"


def model_notes(why):
    """Split the 'Why it failed' text into a per-model note (None = accurate)."""
    text = why.strip()
    if text.lower().startswith("n/a") and "both accurate" in text.lower():
        return {m: None for m in MODELS}
    if text.lower().startswith("both"):
        return {m: text for m in MODELS}
    notes = {m: None for m in MODELS}
    for part in text.split(";"):
        if ":" in part:
            name, note = part.split(":", 1)
            if name.strip() in notes:
                notes[name.strip()] = note.strip()
    return notes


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
        q["category"], q["short"] = labels_for(q["question"])
        notes = model_notes(q["why"])
        q["failed"], q["cause"], q["reason"] = {}, {}, {}
        for m in MODELS:
            q["failed"][m] = notes[m] is not None
            q["cause"][m] = cause_of(notes[m]) if notes[m] else None
            q["reason"][m] = short_reason(q["cause"][m], notes[m]) if notes[m] else None
    return questions, summary


def check_against_sheet(questions, summary):
    ok = True
    for m in MODELS:
        failed = sum(q["failed"][m] for q in questions)
        mine = (len(questions) - failed, failed)
        if summary.get(m) != mine:
            print(f"Mismatch for {m}: sheet says accurate/failed = {summary.get(m)}, "
                  f"verdicts here give {mine}", file=sys.stderr)
            ok = False
    return ok


def headline(questions):
    n = len(questions)
    score = {m: sum(not q["failed"][m] for q in questions) for m in MODELS}
    misses = [q["cause"][m] for q in questions for m in MODELS if q["failed"][m]]
    stale = sum(c in STALE_CAUSES for c in misses)
    return (f"Gemini {score['Gemini']}/{n} vs Claude {score['Claude']}/{n}: "
            f"stale data caused {stale} of {len(misses)} misses")


def chart_scorecard(questions):
    n = len(questions)
    fig = plt.figure(figsize=(6, 1.7 + 1.05 * n), dpi=200)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 6)
    ax.set_ylim(0, 1.7 + 1.05 * n)
    ax.axis("off")
    top = 1.7 + 1.05 * n

    title = headline(questions)
    head, _, tail = title.partition(": ")
    ax.text(0.25, top - 0.42, head + ":", fontsize=15, fontweight="bold", color=TEXT, va="center")
    ax.text(0.25, top - 0.78, tail, fontsize=15, fontweight="bold", color=TEXT, va="center")

    col_x = {"Gemini": 3.3, "Claude": 4.75}
    cell_w, cell_h = 1.3, 0.85
    header_y = top - 1.3
    ax.text(0.25, header_y, "Question", fontsize=9, color=TEXT_2, va="center")
    for m in MODELS:
        ax.text(col_x[m], header_y, m, fontsize=10, fontweight="bold",
                color=COLORS[m], ha="center", va="center")

    for i, q in enumerate(questions):
        y = header_y - 0.62 - i * 1.05
        ax.text(0.25, y + 0.14, q["category"], fontsize=11, fontweight="bold",
                color=TEXT, va="center")
        ax.text(0.25, y - 0.18, q["short"], fontsize=8.5, color=TEXT_2, va="center")
        for m in MODELS:
            failed = q["failed"][m]
            ax.add_patch(FancyBboxPatch(
                (col_x[m] - cell_w / 2, y - cell_h / 2), cell_w, cell_h,
                boxstyle="round,pad=0,rounding_size=0.08", linewidth=0,
                facecolor=MISS_BG if failed else PASS_BG))
            mark = "✗" if failed else "✓"
            if failed:
                ax.text(col_x[m], y + 0.17, mark, fontsize=15, fontweight="bold",
                        color=MISS, ha="center", va="center")
                ax.text(col_x[m], y - 0.2, q["reason"][m], fontsize=7.5,
                        color=TEXT, ha="center", va="center")
            else:
                ax.text(col_x[m], y, mark, fontsize=17, fontweight="bold",
                        color=PASS, ha="center", va="center")
        if i < n - 1:
            ax.plot([0.25, 5.65], [y - 0.525, y - 0.525], color=GRID, linewidth=0.8)

    path = OUT_DIR / "scorecard.png"
    fig.savefig(path)
    plt.close(fig)
    return path


def chart_failures(questions):
    counts = {m: Counter(q["cause"][m] for q in questions if q["failed"][m]) for m in MODELS}
    causes = sorted({c for m in MODELS for c in counts[m]},
                    key=lambda c: (c not in STALE_CAUSES, -sum(counts[m][c] for m in MODELS)))

    fig, ax = plt.subplots(figsize=(7, 4.2), dpi=200)
    height = 0.36
    y = list(range(len(causes)))
    for i, m in enumerate(MODELS):
        ys = [yi + (i - 0.5) * (height + 0.02) for yi in y]
        vals = [counts[m][c] for c in causes]
        total = sum(counts[m].values())
        ax.barh(ys, vals, height, color=COLORS[m], label=f"{m} ({total} misses)")
        for yy, v in zip(ys, vals):
            ax.text(v + 0.04, yy, str(v), va="center", fontsize=9, color=TEXT)
    ax.set_yticks(y)
    ax.set_yticklabels([CAUSE_LABELS[c] for c in causes], fontsize=10)
    ax.invert_yaxis()
    top = max(counts[m][c] for m in MODELS for c in causes)
    ax.set_xlim(0, top + 0.4)
    ax.set_xticks(range(0, top + 1))
    ax.set_xlabel("Missed answers", color=TEXT_2)
    ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(TEXT_2)
    ax.tick_params(colors=TEXT_2, labelcolor=TEXT, length=0)

    misses = sum(sum(counts[m].values()) for m in MODELS)
    stale = sum(counts[m][c] for m in MODELS for c in counts[m] if c in STALE_CAUSES)
    fig.suptitle("Why answers missed", x=0.02, ha="left", y=0.97,
                 fontsize=13, fontweight="bold", color=TEXT)
    fig.text(0.02, 0.885, f"{stale} of {misses} misses were stale data",
             fontsize=10, color=TEXT_2)
    fig.legend(*ax.get_legend_handles_labels(), loc="upper right",
               bbox_to_anchor=(0.98, 0.94), ncol=2, frameon=False, fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.86))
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
        verdict = ", ".join(
            f"{m} {'miss (' + q['reason'][m] + ')' if q['failed'][m] else 'ok'}" for m in MODELS)
        print(f"[{q['category']}] {verdict}")
    print(headline(questions))
    print("Wrote", chart_scorecard(questions))
    print("Wrote", chart_failures(questions))


if __name__ == "__main__":
    main()
