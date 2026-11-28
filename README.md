# Media Agents 2026

Coursework and capstone for [Production AI Agents for Generative Media](https://github.com/DataTalksClub/production-ai-agents-for-media-generation) (Nebius x DataTalks.Club, 2026 cohort).

![Mobile payments](module-01-gpu-media-worker/homework1/asset-000.png)

## Status (28 November 2026)

| Folder | Content | Status |
|---|---|---|
| [`module-01-gpu-media-worker/`](module-01-gpu-media-worker/README.md) | Homework 1: 10 images on a Nebius L40S, median 1.38 s, $0.00096 per image projected at 1,000 | run complete |
| [`module-02-media-agent/`](module-02-media-agent/README.md) | Homework 2: media agent | not started, due 7 December 2026 |
| [`module-03-batch-at-scale/`](module-03-batch-at-scale/README.md) | Homework 3: batch generation | not started |
| [`module-04-evals-observability/`](module-04-evals-observability/README.md) | Evaluation and observability | not started |
| [`capstone/`](capstone/README.md) | Safaricom Report Explainer Studio | proposal drafted, core checks tested, due 15 January 2027 |

## Setup and tests

```
cp .env.example .env   # fill in values; never commit .env
uv sync
uv run pytest
```
