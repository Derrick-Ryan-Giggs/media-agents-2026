# Module 3: Batch Media Generation at Scale

Homework 3, the Factory Scale Challenge, for
[Production AI Agents for Generative Media](https://github.com/DataTalksClub/production-ai-agents-for-media-generation).
Run on 19 December 2026. Status: run complete.

I drew one birthday storybook illustration for each of 200 orders on Spot H100 Jobs, cancelled one Job
partway through, and let a replacement Job draw only the missing orders. A separate judge reviewed every picture.

## Result

| Measure | Value |
|---|---|
| Orders | 200 |
| Orders with a complete picture | 200 |
| Jobs submitted | 9 (one per group of 25, plus the replacement for the interrupted group) |
| Peak Spot Jobs at the same time | 1 |
| Elapsed, first submission to end of run | 84.1 min |
| Estimated cost, GPU plus reviews | $2.1673 (GPU $2.1522, judge $0.015115) |
| Pictures the judge passed | 70 of 200 reviewed (35%) |
| Saved before the interruption | 5 (k01, k02, k03, k04, k05) |
| Drawn by the replacement Job | 20 |
| Saved pictures drawn again | 0 |

Outcome: All 200 orders drawn in 9 Jobs; no limit was breached (70 of 200 reviewed pictures passed).

![All reviewed pictures, green border = PASS, red border = RETRY](docs/contact-sheet.jpg)

## The orders

`data/orders-200.csv` has the 200 rows of the course's `kids.csv` with the three text fields the worker needs.
`hw3.py prepare` writes them from templates, with no model involved: `wish`, `greeting` and `prompt`.
Each prompt asks for a happy child or teenager using the first item of the wishlist in one of eight settings.
The worker's text step only copies these fields into `card.json`, and Sana draws the prompt (`--step text --step illustration`).

## Limits chosen before launch

| Limit | Value | Why |
|---|---|---|
| Budget | $6.00 | About 2.5 times the expected spend, so a stuck run stops early |
| Deadline | 240 min | Three times the expected run time of about 75 minutes |
| Minimum pass rate | 30%, checked after 50 reviews | See below |

The limits are checked before every new Job and after every group review. A breach stops the run and `summary.json`
reports how far it got. I tested each stop against simulated Jobs before the paid run. None of them triggered in the real run.

**Why a 30% floor.** In lesson 3.3 the same judge passed 12 of 25 pictures (48%) against a different checklist. The lesson's 70%
floor stops its recorded run after five pictures, and it would have stopped mine too. My checklist requires a visible child using
the gift, a harder target than the lesson's, so I expected a pass rate below the lesson's 48%. A floor of 30% is low enough not to
stop a healthy but picky run, and high enough to catch a broken prompt, where nearly every picture fails. It is ignored until 50 pictures are
reviewed so that one noisy group cannot end the run. The real pass rate was 35%, only a few points above the
floor, so the floor guards against a collapse and says little about quality.

## Interrupt and resume

1. A pausing worker drew 5 pictures of group 1, then waited.
2. I cancelled that Job with `nebius ai job cancel` and waited for it to stop (final state CANCELLED).
3. The script saved the IDs and SHA-256 fingerprints of the complete PNGs (k01, k02, k03, k04, k05).
4. A replacement Job received only the other 20 orders.
5. The IDs the replacement drew were read from its own illustration timings in `metrics_batch.json`, not from the list I gave it.

| Check | Result |
|---|---|
| Replacement drew exactly the orders it was given | True |
| Original pictures unchanged after recovery | True |
| Saved pictures drawn again | 0 |

The interruption was a deliberate cancel, as in lesson 3.2, and not a real Spot reclaim. The zero-redraw check is by construction,
because the controller removes finished orders before the replacement is submitted. The timing and fingerprint checks verify that
the worker followed that plan.

## The judge

Model: `google/gemma-3-27b-it` on Nebius Token Factory, one review per picture, checked against this brief:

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
| g01-first | CANCELLED | 8.1 | 5 | 3 | 2 |
| g01-resume | COMPLETED | 6.7 | 20 | 10 | 10 |
| g02 | COMPLETED | 6.8 | 25 | 8 | 17 |
| g03 | COMPLETED | 6.8 | 25 | 7 | 18 |
| g04 | COMPLETED | 6.8 | 25 | 7 | 18 |
| g05 | COMPLETED | 6.8 | 25 | 8 | 17 |
| g06 | COMPLETED | 6.8 | 25 | 11 | 14 |
| g07 | COMPLETED | 6.9 | 25 | 5 | 20 |
| g08 | COMPLETED | 6.8 | 25 | 11 | 14 |

70 PASS, 130 RETRY and 0 other verdicts. Examples of what the judge wrote for RETRY (line breaks and pipe characters removed, nothing else changed):

- `k02`: There is a signature visible in the bottom right corner, which constitutes lettering and therefore violates the 'Must not show' rule.
- `k38`: There is lettering visible on the computer screen.
- `k70`: The child is present, but is not using a star chart. The prompt specifically states the child should be *using* a star chart.; While the scene is beautiful and matches the style request, it fails to meet the core requ...
- `k99`: The age of the child appears to be around 8-10 years old, not 15.; The tree is large, but doesn't appear to be an acacia tree.
- `k132`: There is a signature/logo in the bottom right corner of the image.; The child is not actively *using* the art supplies, they are just surrounded by them.
- `k162`: There is a signature visible in the bottom right corner of the image. This is a logo and violates the 'Must not show' rule.; The age of the child appears to be younger than 12 years old.

All verdicts and reasons are in [`results/hw3-state.json`](results/hw3-state.json) and the summary in
[`results/judge-findings.md`](results/judge-findings.md). A verdict is one model's opinion and has not been checked against human labels,
so treat the pass rate as a measure of how often this judge agreed with this checklist.

| Saved before the interruption | Judge RETRY | Judge PASS |
|---|---|---|
| ![k01](docs/samples/k01-saved-before-interruption.png) | ![RETRY example](docs/samples/k02-judge-RETRY.png) | ![PASS example](docs/samples/k198-judge-PASS.png) |

## Cost

GPU cost is the creation-to-finish time of every Job, including the interrupted one and its startup, times
$2.07 per GPU hour, the fixed rate I used in Module 2. Spot prices move, so my real bill can differ.
Review cost is the tokens the judge used at $0.10 per million input and $0.30 per million output tokens. In the course's own recording
a 25-picture Job spent about 397 of its 424 seconds starting and loading. My Jobs took 6.9 minutes each on average,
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
