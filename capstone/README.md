# Safaricom Report Explainer Studio

A media agent that turns Safaricom financial data into short narrated explainer videos. Research comes from an existing SQL + RAG system; every number in a script is checked against that evidence before any GPU time is spent. Full plan: `docs/capstone-proposal.md`.

## Pipeline steps

`research` -> `script` -> `factcheck` -> `narrate` -> `images` -> `charts` -> `assemble` -> `media_check`

Each step is checkpointed per record, so a killed run resumes without redoing finished work.

## Layout

| Path | What | Status |
|---|---|---|
| `src/studio/brief.py` | Input record (fiscal year, topic, audience, budget) | done, tested |
| `src/studio/factcheck.py` | Deterministic number check of script vs evidence | done, tested |
| `src/studio/manifest.py` | Per-step checkpoints, resume, skip report | done, tested |
| `src/studio/cost.py` | Cost ledger and budget cap | done, tested |
| `src/studio/config.py` | Settings from environment | done |
| `src/studio/storage.py` | S3-compatible object store wrapper | written, untested until credentials exist |
| `src/studio/tools/research.py` | `sql_query`, `rag_query` | stubs (needs a decision on how to call the existing RAG app) |
| `src/studio/tools/media.py` | Typed GPU media tools | stubs (Modules 1 and 2) |
| `evals/` | Eval suite | empty (Module 4) |
| `docs/` | Proposal, SLO, cost report | proposal goes here |

## Known limits of the fact check

- Compares numbers as written, so the script must quote units the same way as the evidence (for example "1.2 trillion", not "1,200 billion").
- Number words ("two million") are not checked. The writer prompt should require digits.

## Run the tests

From the repo root: `uv run pytest`
