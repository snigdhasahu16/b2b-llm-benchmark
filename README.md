# B2B Lead Lookup Accuracy: Gemini vs. Claude

A small benchmark of how well two chat assistants answer the kind of company
lookups a B2B sales or growth team runs every day: who holds a role, what a
company raised, how many people it employs, who founded it, and what a product
costs.

All results live in [`results.csv`](results.csv). Every number in this README
and in the charts comes from that file.

## Goal

Find out whether Gemini or Claude gives more accurate, up-to-date answers to
B2B company lookup questions, and see *why* answers fail when they do.

## Method

> **TODO (author):** the items marked TODO below are not recorded in the repo.
> Please fill them in.

- **Models compared:** Gemini ("BOT A") and Claude ("BOT B").
  TODO: model versions / app or API, and settings (for example, web search on or off).
- **Run date:** TODO: date the prompts were run.
- **How prompts were chosen:** TODO: why these five questions and companies.
  The five questions cover five lookup types: a current leader, latest funding
  valuation, headcount, co-founders, and list price.
- **How answers were checked:** each answer was compared to a primary source.
  Per the notes in `results.csv`, headcount was checked against Freshworks'
  latest SEC 10-K filing and pricing against HubSpot's current pricing.
  TODO: how the 10-K and pricing-page checks were done (which filing / fiscal
  year, the URL and date the pricing page was viewed), and what sources were
  used for the other three questions.
- **Scoring:** each answer is scored accurate or failed. An answer that matches
  an older but out-of-date figure counts as failed.

## Results

Overall: **Gemini 3/5 (60%)**, **Claude 2/5 (40%)**.

Categories are a grouping added for this README (one question each); the CSV
has no category column.

| Category   | Question (short)                                  | Gemini | Claude | Verified answer / note |
|------------|---------------------------------------------------|:------:|:------:|------------------------|
| Leadership | Zepto Head of Growth / VP Marketing               | ✅ ¹   | ❌     | Claude cited a stale 2023 press release (Shreyansh Modi). Gemini returned 2 people instead of 1. |
| Funding    | Razorpay valuation in latest round                | ✅     | ✅     | $7.5B (Series F). Claude added 2026 IPO target nuance. |
| Headcount  | Freshworks employees per latest annual report/SEC | ❌     | ❌     | Both said ~4,500; latest SEC 10-K reports 4,300. |
| Founders   | OpenFunnel (YC F24) co-founders                   | ✅     | ✅     | Fenil Suchak and Aditya Lahiri. Gemini included CEO/CTO titles. |
| Pricing    | HubSpot Marketing Hub Professional starting price | ❌     | ❌     | Both said $800/mo; HubSpot raised it to $890/mo. |
| **Total**  |                                                   | **3/5 (60%)** | **2/5 (40%)** | |

¹ Gemini's Zepto answer listed two people when one was asked for. The sheet's
totals count it as accurate. If it were counted as a failure, both models would
score 2/5 (40%).

![Accuracy by category](charts/accuracy_by_category.png)

![Failure causes](charts/failure_causes.png)

## Key findings

1. **Gemini scored 3/5, Claude 2/5.** The one-question gap comes entirely from
   the Zepto leadership question, which is also the answer with a footnote
   above.
2. **Every counted failure was stale data.** All 5 failed answers (Gemini 2,
   Claude 3) repeated an older figure or source rather than a wrong one out of
   nowhere: an out-of-date headcount vs. the SEC 10-K (both models), an
   out-of-date list price vs. the pricing page (both models), and a 2023 press
   release for a current role (Claude).
3. **Both models failed the same two questions.** Headcount and pricing, both
   figures that change over time, were
   missed by both, with identical answers (~4,500 employees, $800/mo).
4. **Both models got the stable facts right.** Funding valuation and
   co-founders were answered correctly by both.

## Limitations

- **Very small sample.** Five questions, one per category. A single answer
  changes a model's score by 20 points, so the 60% vs. 40% gap is not
  statistically meaningful.
- **One run per question.** Chat models can answer differently on repeat runs;
  each question was asked once (TODO: confirm).
- **Scoring judgment.** Gemini's two-person answer to the Zepto question is a
  judgment call that decides which model "wins".
- **Point in time.** Correct answers (headcount, price, roles) change. Results
  hold only for the run date (TODO above).
- **Not recorded in the sheet:** exact prompts as sent, model versions,
  settings, and source links for each verified answer.

## Reproduce the charts

```bash
pip install matplotlib
python make_charts.py
```

`make_charts.py` reads `results.csv` (it never writes to it), derives each
answer's verdict and failure cause from the "Why it failed" column, checks those
verdicts against the sheet's own accurate/failed totals, and writes:

- `charts/accuracy_by_category.png`
- `charts/failure_causes.png`

To score answers that only have a format issue (like Gemini's Zepto answer) as
failures, set `COUNT_FORMAT_ISSUES_AS_FAILURES = True` in the script. The
script will then stop with a message, because the verdicts no longer match the
sheet's totals.
