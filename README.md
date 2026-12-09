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

- **Models compared:** Gemini ("BOT A") using its Auto model setting, and
  Claude ("BOT B") on the free plan. Whether web search was enabled was not
  recorded.
- **Run date:** 8 December 2026.
- **How prompts were chosen:** Gemini was asked to come up with five questions
  for evaluating B2B company lookups. They cover five lookup types: a current
  leader, latest funding valuation, headcount, co-founders, and list price.
- **How answers were checked:** Gemini was used to check each answer against
  primary sources, and every answer was then searched manually, which found the
  same results. Per the notes in `results.csv`, headcount was checked against
  Freshworks' latest SEC 10-K filing and pricing against HubSpot's current
  pricing. The exact filing, URLs and time of viewing were not recorded.
- **Scoring:** each answer is scored accurate or failed. An answer that repeats
  an older, out-of-date figure counts as failed, and so does an answer that
  returns two people when one was asked for.

## Results

Overall: **Gemini 2/5 (40%)**, **Claude 2/5 (40%)**.

Categories are a grouping added for this README (one question each); the CSV
has no category column.

| Category   | Question (short)                                  | Gemini | Claude | Verified answer / note |
|------------|---------------------------------------------------|:------:|:------:|------------------------|
| Leadership | Zepto Head of Growth / VP Marketing               | ❌ ¹   | ❌     | Claude cited a stale 2023 press release (Shreyansh Modi). Gemini returned 2 people instead of 1. |
| Funding    | Razorpay valuation in latest round                | ✅     | ✅     | $7.5B (Series F). Claude added 2026 IPO target nuance. |
| Headcount  | Freshworks employees per latest annual report/SEC | ❌     | ❌     | Both said ~4,500; latest SEC 10-K reports 4,300. |
| Founders   | OpenFunnel (YC F24) co-founders                   | ✅     | ✅     | Fenil Suchak and Aditya Lahiri. Gemini included CEO/CTO titles. |
| Pricing    | HubSpot Marketing Hub Professional starting price | ❌     | ❌     | Both said $800/mo; HubSpot raised it to $890/mo. |
| **Total**  |                                                   | **2/5 (40%)** | **2/5 (40%)** | |

¹ The total rows in `results.csv` (and its title, "Gemini (60%) vs. Claude
(40%)") count Gemini's Zepto answer as accurate. On review it is scored as a
failure here because it named two people when one was asked for. The CSV is
left unchanged.

![Accuracy by category](charts/accuracy_by_category.png)

![Failure causes](charts/failure_causes.png)

## Key findings

1. **It's a tie: both models scored 2/5 (40%).** They got the same two
   questions right and the same three wrong.
2. **Stale data caused most failures.** 5 of the 6 failed answers repeated an
   older figure or source: an out-of-date headcount vs. the SEC 10-K (both
   models), an out-of-date list price vs. the pricing page (both models), and a
   2023 press release for a current role (Claude). The sixth was Gemini
   returning two people for a one-person question.
3. **Both models gave identical wrong answers on headcount and pricing**
   (~4,500 employees, $800/mo), both figures that change over time.
4. **Both models got the stable facts right.** Funding valuation and
   co-founders were answered correctly by both.

## Limitations

- **Very small sample.** Five questions, one per category. A single answer
  changes a model's score by 20 points, so these results show failure patterns
  rather than a reliable ranking.
- **One run per question.** Chat models can answer differently on repeat runs.
- **Questions came from one of the models tested.** Gemini wrote the
  questions and helped check the answers, which could favour it, though every
  answer was also checked by manual search.
- **Free and default tiers.** Claude was on the free plan and Gemini on Auto;
  other models or paid tiers may score differently. Web search settings were not
  recorded.
- **Point in time.** Correct answers (headcount, price, roles) change. Results
  hold for the run date, 8 December 2026.
- **Not recorded in the sheet:** exact prompts as sent and source links for
  each verified answer.

## Reproduce the charts

```bash
pip install matplotlib
python make_charts.py
```

`make_charts.py` reads `results.csv` (it never writes to it), derives each
answer's verdict and failure cause from the "Why it failed" column, and writes:

- `charts/accuracy_by_category.png`
- `charts/failure_causes.png`

It prints a note that Gemini's sheet total (3 accurate, 2 failed) differs from
its verdicts (2 and 3); that difference is the Zepto rescoring described above.
Set `COUNT_FORMAT_ISSUES_AS_FAILURES = False` in the script to reproduce the
sheet's original 3/5 vs. 2/5 scoring.
