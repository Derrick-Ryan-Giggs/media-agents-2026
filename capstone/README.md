# Safaricom Report Explainer Studio

A planned media agent that turns Safaricom financial data into short narrated explainer videos. Research will come from an existing SQL and RAG system, and the numbers in each script are checked against that evidence before any GPU time is spent.

[Proposal](docs/capstone-proposal.md). Due 15 January 2027.

## Pipeline

`plan` -> `research` -> `script` -> `factcheck` -> `images` -> `narrate` -> `animate` -> `charts` -> `assemble` -> `media_check`

The code that runs these steps is not written yet.

## Code

| Path | Purpose | Status |
|---|---|---|
| `src/studio/brief.py` | Input record | tested |
| `src/studio/factcheck.py` | Number and unit check of a script against evidence | tested |
| `src/studio/manifest.py` | Per-step checkpoints and resume | tested |
| `src/studio/cost.py` | Cost ledger and budget cap | tested |
| `src/studio/config.py` | Settings from the environment | tested |
| `src/studio/steps.py` | Step names, in order | used by the manifest tests |
| `src/studio/storage.py` | S3-compatible object storage | written, not tested |
| `src/studio/tools/research.py` | `sql_query`, `rag_query` | not implemented |
| `src/studio/tools/media.py` | GPU media tools | not implemented |

## Known limits

- The fact check does not convert units: "1.2 trillion" does not match "1,200 billion".
- A unit in the script must appear after the number in the evidence, so research tools must return units with figures.
- It ignores signs, direction words and number words, and does not check that a figure belongs to the right year or metric.
- The cost ledger is held in memory, so a resumed run starts again from zero spend.

## Tests

From the repo root: `uv run pytest`
