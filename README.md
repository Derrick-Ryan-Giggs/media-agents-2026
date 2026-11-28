# Media Agents 2026

My work for **Production AI Agents for Generative Media** (Nebius x DataTalks.Club, 2026 cohort).
Course repo: https://github.com/DataTalksClub/production-ai-agents-for-media-generation

## Status (28 November 2026)

| Part | Status |
|---|---|
| Module 1 / Homework 1 | run complete: [10 images, timings and cost](module-01-gpu-media-worker/README.md) |
| Module 2 / Homework 2 | not started, due 7 December 2026 |
| Module 3 / Homework 3 | not started |
| Module 4 | not started |
| Capstone | proposal drafted, core checks written and tested, due 15 January 2027 |

![Mobile payments](module-01-gpu-media-worker/homework1/asset-000.png)

## Layout

| Folder | What |
|---|---|
| `module-01-gpu-media-worker/` | Notes and Homework 1 (GPU Media Worker) |
| `module-02-media-agent/` | Notes and Homework 2 (Media Agent) |
| `module-03-batch-at-scale/` | Notes and Homework 3 (Factory Scale Challenge) |
| `module-04-evals-observability/` | Notes (applied in the capstone) |
| `capstone/` | Safaricom Report Explainer Studio |

## Setup

```
cp .env.example .env   # then fill in values; never commit .env
uv sync
```

## Tests

```
uv run pytest
```

## Capstone

See `capstone/README.md` and `capstone/docs/capstone-proposal.md`.

## Progress log

| Date | Done |
|---|---|
| 2026-11-17 | Capstone proposal drafted |
| 2026-11-28 | Homework 1 run: Sana 1024px on an L40S, median 1.38 s per image, $0.00096 per image projected at N = 1000 |
| 2026-11-28 | Repo published on GitHub |
