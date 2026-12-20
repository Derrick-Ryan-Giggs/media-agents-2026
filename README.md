# Media Agents 2026

Coursework and capstone for [Production AI Agents for Generative Media](https://github.com/DataTalksClub/production-ai-agents-for-media-generation) (Nebius x DataTalks.Club, 2026 cohort).

![Mobile payments](module-01-gpu-media-worker/homework1/asset-000.png)

## Status (20 December 2026)

| Folder | Content | Status |
|---|---|---|
| [`module-01-gpu-media-worker/`](module-01-gpu-media-worker/README.md) | Homework 1: 10 images on a Nebius L40S, median 1.38 s, $0.00096 per image projected at 1,000 | submitted |
| [`module-02-media-agent/`](module-02-media-agent/README.md) | Homework 2: a media agent with a Sana GPU Endpoint as its tool and a separate judge agent. 3 topics, all passed on attempt 2, about $0.19 of GPU time | run complete |
| [`module-03-batch-at-scale/`](module-03-batch-at-scale/README.md) | Homework 3: 200 illustrations on Spot H100 Jobs, one Job cancelled partway and resumed with 0 pictures redrawn, 84.1 min, about $2.17, a judge review of every picture | run complete |
| [`module-04-evals-observability/`](module-04-evals-observability/README.md) | Evaluation and observability | not started |
| [`capstone/`](capstone/README.md) | Safaricom Report Explainer Studio | proposal drafted, core checks tested, due 15 January 2027 |

## Latest result: batch generation in Module 3

200 birthday storybook illustrations, one per order, drawn by Sana on Spot H100 Jobs, one Job at a time. Group 1 was cancelled after
5 pictures; a replacement Job drew only the other 20, and the 5 originals kept their fingerprints. The run stayed inside limits
set before launch ($6, 4 hours, a 30% judge pass rate). A separate judge (Gemma 3 27B) passed 70 of the 200 pictures, 35%, so the
pass-rate floor guarded against a collapse but says little about quality.

![All 200 pictures, green border = judge PASS, red border = RETRY](module-03-batch-at-scale/docs/contact-sheet.jpg)

The numbers, the reasoning behind the limits, the resume proof and the judge's own reasons are in the
[Module 3 README](module-03-batch-at-scale/README.md).

## Earlier result: the judge in Module 2

The agent generates a title card for each Safaricom topic, and a judge reviews it before the agent keeps it. In the run, the judge
rejected every first attempt for style (painterly or photoreal instead of flat vector) and the agent fixed the prompt. All three
topics passed on attempt 2.

![Network growth, attempt 2, passed by the judge](module-02-media-agent/out/hw2/network-growth-attempt2.png)

Details, the judge's criteria, the cost breakdown and where the judge was generous are in the [Module 2 README](module-02-media-agent/README.md).

## Setup and tests

```
cp .env.example .env   # fill in values; never commit .env
uv sync --all-packages # the root project and the Module 2 project
uv run pytest
```

GPU runs also need the [Nebius CLI](https://docs.nebius.com/cli/install) with a profile. After every GPU run, check that nothing is left running:

```
nebius ai endpoint list
nebius ai job list
```

Module 3 has its own offline tests and run commands in its [README](module-03-batch-at-scale/README.md).
