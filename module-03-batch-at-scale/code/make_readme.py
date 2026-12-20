"""Write module-03-batch-at-scale/README.md from the run's own results. No network, no cost.

Every number comes from results/summary.json and results/hw3-state.json, so the README
cannot drift from what the run produced. Run it again after any change to those files.
"""

import json
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODULE = HERE.parent
RESULTS = MODULE / "results"


def order_key(oid: str) -> int:
    return int("".join(ch for ch in oid if ch.isdigit()) or 0)


def clean(text: object, limit: int = 220) -> str:
    text = " ".join(str(text).split()).replace("|", "/")
    return text if len(text) <= limit else text[: limit - 3] + "..."


def main() -> None:
    summary = json.loads((RESULTS / "summary.json").read_text())
    state = json.loads((RESULTS / "hw3-state.json").read_text())
    d = summary["details"]
    reviews = state["reviews"]
    limits = d["limits_chosen_before_launch"]

    by_job: dict[str, Counter] = defaultdict(Counter)
    for r in reviews.values():
        by_job[r["label"]][r["verdict"]] += 1
    minutes = {row["label"]: row["seconds"] / 60 for row in d["jobs"]}
    states = {row["label"]: row["state"] for row in d["jobs"]}
    job_rows = []
    for row in d["jobs"]:
        label = row["label"]
        c = by_job.get(label, Counter())
        job_rows.append(f"| {label} | {row['state']} | {minutes[label]:.1f} | {sum(c.values())} | {c['PASS']} | {c['RETRY']} |")

    retry_ids = [i for i in sorted(reviews, key=order_key) if reviews[i]["verdict"] == "RETRY" and reviews[i].get("reasons")]
    step = max(1, len(retry_ids) // 6)
    quotes = []
    for oid in retry_ids[::step][:6]:
        quotes.append(f"- `{oid}`: {clean('; '.join(str(x) for x in reviews[oid]['reasons'][:2]))}")
    verdicts = d["verdicts"]
    other = sum(v for k, v in verdicts.items() if k not in ("PASS", "RETRY"))
    n_jobs = len(summary["job_ids"])
    saved = ", ".join(summary["completed_before_interruption"])
    interrupted_state = states.get("g01-first", "CANCELLED")
    jobs_note = " (one per group of 25, plus the replacement for the interrupted group)" if n_jobs == 9 else " (listed in `results/summary.json`)"
    average = sum(minutes.values()) / len(minutes)

    text = f"""# Module 3: Batch Media Generation at Scale

Homework 3, the Factory Scale Challenge, for
[Production AI Agents for Generative Media](https://github.com/DataTalksClub/production-ai-agents-for-media-generation).
Run on 19 December 2026. Status: run complete.

I drew one birthday storybook illustration for each of 200 orders on Spot H100 Jobs, cancelled one Job
partway through, and let a replacement Job draw only the missing orders. A separate judge reviewed every picture.

## Result

| Measure | Value |
|---|---|
| Orders | {summary['records']} |
| Orders with a complete picture | {summary['completed_records']} |
| Jobs submitted | {n_jobs}{jobs_note} |
| Peak Spot Jobs at the same time | {summary['peak_parallel_jobs']} |
| Elapsed, first submission to end of run | {summary['actual_wall_min']} min |
| Estimated cost, GPU plus reviews | ${summary['total_cost_usd']} (GPU ${d['gpu_usd']}, judge ${d['judge_usd']}) |
| Pictures the judge passed | {summary['accepted_illustrations']} of {summary['reviewed_illustrations']} reviewed ({d['pass_rate']:.0%}) |
| Saved before the interruption | {len(summary['completed_before_interruption'])} ({saved}) |
| Drawn by the replacement Job | {len(summary['generated_on_resume'])} |
| Saved pictures drawn again | {summary['regenerated_count']} |

Outcome: {summary['outcome']}

![All reviewed pictures, green border = PASS, red border = RETRY](docs/contact-sheet.jpg)

## The orders

`data/orders-200.csv` has the 200 rows of the course's `kids.csv` with the three text fields the worker needs.
`hw3.py prepare` writes them from templates, with no model involved: `wish`, `greeting` and `prompt`.
Each prompt asks for a happy child or teenager using the first item of the wishlist in one of eight settings.
The worker's text step only copies these fields into `card.json`, and Sana draws the prompt (`--step text --step illustration`).

## Limits chosen before launch

| Limit | Value | Why |
|---|---|---|
| Budget | ${limits['budget_usd']:.2f} | About 2.5 times the expected spend, so a stuck run stops early |
| Deadline | {limits['deadline_min']} min | Three times the expected run time of about 75 minutes |
| Minimum pass rate | {limits['min_pass_rate']:.0%}, checked after {limits['floor_after_reviews']} reviews | See below |

The limits are checked before every new Job and after every group review. A breach stops the run and `summary.json`
reports how far it got. I tested each stop against simulated Jobs before the paid run. None of them triggered in the real run.

**Why a 30% floor.** In lesson 3.3 the same judge passed 12 of 25 pictures (48%) against a different checklist. The lesson's 70%
floor stops its recorded run after five pictures, and it would have stopped mine too. My checklist requires a visible child using
the gift, a harder target than the lesson's, so I expected a pass rate below the lesson's 48%. A floor of 30% is low enough not to
stop a healthy but picky run, and high enough to catch a broken prompt, where nearly every picture fails. It is ignored until {limits['floor_after_reviews']} pictures are
reviewed so that one noisy group cannot end the run. The real pass rate was {d['pass_rate']:.0%}, only a few points above the
floor, so the floor guards against a collapse and says little about quality.

## Interrupt and resume

1. A pausing worker drew {len(summary['completed_before_interruption'])} pictures of group 1, then waited.
2. I cancelled that Job with `nebius ai job cancel` and waited for it to stop (final state {interrupted_state}).
3. The script saved the IDs and SHA-256 fingerprints of the complete PNGs ({saved}).
4. A replacement Job received only the other {len(summary['generated_on_resume'])} orders.
5. The IDs the replacement drew were read from its own illustration timings in `metrics_batch.json`, not from the list I gave it.

| Check | Result |
|---|---|
| Replacement drew exactly the orders it was given | {d['resume_checks']['resume_drew_only_missing_orders']} |
| Original pictures unchanged after recovery | {d['resume_checks']['originals_unchanged']} |
| Saved pictures drawn again | {summary['regenerated_count']} |

The interruption was a deliberate cancel, as in lesson 3.2, and not a real Spot reclaim. The zero-redraw check is by construction,
because the controller removes finished orders before the replacement is submitted. The timing and fingerprint checks verify that
the worker followed that plan.

## The judge

Model: `{d['judge_model']}` on Nebius Token Factory, one review per picture, checked against this brief:

```
Storybook scene: <the order's prompt>
Must show: a child or teenager using this gift: <first gift on the wishlist>.
Must not show: lettering or logos.
```

The lesson's `live_judge()` failed on my account with `400 Conversation roles must alternate`: it sends two system messages and
Gemma's chat template on Token Factory rejects that. `hw3.py` builds the same agent with the same `Review` type but sends one user
message that holds the instructions, and returns the typed verdict through a JSON schema.

| Job | State | Minutes | Reviewed | PASS | RETRY |
|---|---|---|---|---|---|
""" + "\n".join(job_rows) + f"""

{summary['accepted_illustrations']} PASS, {verdicts.get('RETRY', 0)} RETRY and {other} other verdicts. Examples of what the judge wrote for RETRY (line breaks and pipe characters removed, nothing else changed):

""" + "\n".join(quotes) + f"""

All verdicts and reasons are in [`results/hw3-state.json`](results/hw3-state.json) and the summary in
[`results/judge-findings.md`](results/judge-findings.md). A verdict is one model's opinion and has not been checked against human labels,
so treat the pass rate as a measure of how often this judge agreed with this checklist.

| Saved before the interruption | Judge RETRY | Judge PASS |
|---|---|---|
| ![k01](docs/samples/k01-saved-before-interruption.png) | ![RETRY example](docs/samples/k02-judge-RETRY.png) | ![PASS example](docs/samples/k198-judge-PASS.png) |

## Cost

GPU cost is the creation-to-finish time of every Job, including the interrupted one and its startup, times
${d['spot_usd_per_hour_assumed']} per GPU hour, the fixed rate I used in Module 2. Spot prices move, so my real bill can differ.
Review cost is the tokens the judge used at $0.10 per million input and $0.30 per million output tokens. In the course's own recording
a 25-picture Job spent about 397 of its 424 seconds starting and loading. My Jobs took {average:.1f} minutes each on average,
which is consistent with startup dominating the cost here too.

## Files

| Path | What it is |
|---|---|
| `code/hw3.py` | Driver: `prepare`, `pilot`, `go`, `status`, `report`. Limits, resume proof, reviews, `summary.json` |
| `code/make_evidence.py` | Builds the contact sheet, three sample pictures and the `results/` files from the local run |
| `code/make_readme.py` | Writes this README from `results/` |
| `code/test_hw3_offline.py` | Offline tests of the driver with simulated Jobs: resume, retry, redraw check, budget, deadline and pass-rate stops |
| `code/batch_jobs.py`, `batch_costs.py`, `spot_resume.py`, `module2.py`, `lesson_runs.py` | Course helpers |
| `code/pause_worker.py`, `limited_worker.py`, `limits_models.py`, `run_limits.py` | Course workers and limit helpers |
| `data/orders-200.csv` | The 200 orders with `wish`, `greeting` and `prompt` filled in |
| `results/summary.json` | The homework summary for this run |
| `results/before-resume.json` | Fingerprints of the pictures saved before the interruption |
| `results/hw3-state.json` | Jobs, states, verdicts and the judge's reasons |

## Reproduce

Needs the Nebius CLI with a profile, a bucket with S3 credentials, and `NEBIUS_API_KEY` in `module-02-media-agent/.env`.

```
cd module-03-batch-at-scale/code
export BUCKET=<your bucket>
python hw3.py prepare    # write the 200 orders
python hw3.py pilot      # group 1: 5 pictures, cancel, review them
python hw3.py go         # replacement Job, groups 2 to 8, reviews, summary.json
python make_evidence.py  # contact sheet and results/
python test_hw3_offline.py  # no network, no cost
```

Every command can be run again: finished Jobs and reviews are reused. After the run, check that nothing is left running and
look at Billing, then Usage, the next day:

```
nebius ai endpoint list
nebius ai job list
```

## Credits

The helper scripts under `code/` come from the course repository by Nebius and DataTalks.Club (MIT licence). My change to them:
`module2.py` points at `module-02-media-agent` for the key and the shared agent helpers.
"""
    (MODULE / "README.md").write_text(text)
    print(f"Wrote {MODULE / 'README.md'} ({len(text.splitlines())} lines)")


if __name__ == "__main__":
    main()
