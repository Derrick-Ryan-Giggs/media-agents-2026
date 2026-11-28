# Capstone Proposal: Safaricom Report Explainer Studio

Author: Ryan Giggs (Derrick Ryan Giggs), GitHub: Derrick-Ryan-Giggs
Course: Production AI Agents for Generative Media (Nebius x DataTalks.Club), 2026 cohort

## 1. Problem and User

- **Audience:** retail investors, business students and journalists in Kenya who want to understand Safaricom's performance but find 100+ page annual report PDFs hard to read.
- **Output per record (fiscal year, topic, audience):** a 1024x1024 title card, a spoken 60-second script and a chart drawn from the data, assembled into a 16:9 explainer video. A sample of records also gets a 5-second motion clip.
- **Why it matters:** the numbers in each script are checked against figures retrieved from the company's reports before any GPU time is spent.

## 2. Input Records

- **Source:** `data/records_100.jsonl`, to be generated from combinations of fiscal year, topic and audience covered by public Safaricom annual report data in my BigQuery mart tables. No personal data.
- **Schema:** `id` (derived from fiscal year, topic and audience), `fiscal_year` (for example `FY2023`), `topic` (for example `M-PESA revenue growth`), `audience` (`general` or `investor`), `language` (`en`), `budget_cap_usd`. Records hold no figures: the agent fetches them at run time with `sql_query` and `rag_query`.
- **Batch size:** 100 records for image and speech, with a deterministic 10-record sample (`seed=42`) also animated.

## 3. GPU Media Models

| Role | Model ID and revision | Output | GPU and preset | Licence |
|---|---|---|---|---|
| `image` | `Efficient-Large-Model/Sana_1600M_1024px_diffusers`<br>`ac0da2ff55fbe434795be0dce883042e4d49e2fc` | 1024x1024 PNG | `gpu-l40s-a`, `1gpu-8vcpu-32gb` | [Apache-2.0](https://huggingface.co/Efficient-Large-Model/Sana_1600M_1024px_diffusers), see note |
| `speech` | `hexgrad/Kokoro-82M`<br>`f3ff3571791e39611d31c381e3a41a3af07b4987` | MP3 narration | `gpu-l40s-a`, `1gpu-8vcpu-32gb` | [Apache-2.0](https://huggingface.co/hexgrad/Kokoro-82M) |
| `video` (optional) | `Wan-AI/Wan2.2-TI2V-5B-Diffusers`<br>`b8fff7315c768468a5333511427288870b2e9635` | 832x480 MP4, 5 s | `gpu-l40s-a`, `1gpu-8vcpu-32gb` | [Apache-2.0](https://huggingface.co/Wan-AI/Wan2.2-TI2V-5B-Diffusers) |

**Licence note for Sana:** the model card tags the weights Apache-2.0, also says the model is "intended for research purposes only", and applies Google's Gemma terms to its text encoder. This capstone is coursework. Any other use needs those terms reviewed first.

Charts are drawn on CPU with matplotlib from the SQL results, never by an image model.

## 4. Pipeline and Quality Checks

Brief, then planner (LLM), research, script and checks, GPU generation, assembly, object storage.

1. **Plan** (LLM on Nebius Token Factory): decide which figures the brief needs.
2. **Research** (CPU): `sql_query` (BigQuery marts) and `rag_query` (annual report passages) return the evidence.
3. **Script and fact check** (before any GPU spend): the LLM returns JSON with `script`, `image_prompt` and `motion_prompt`, citing the tool call behind each number. A deterministic check rejects unsupported figures, with up to 2 rewrites.
4. **Image and judge:** render the title card.
5. **Narration:** synthesize the approved script.
6. **Animation:** only the 10 sampled records whose image passed the judge.
7. **Assemble and store:** draw the chart, combine the assets with ffmpeg, and write them to object storage with a manifest and cost record.

**Asynchronous steps:** image, speech and video run as GPU Jobs (image and video in 2 shards, speech in 1). A per-record manifest checkpoints each step so a killed run can resume.

**Acceptance criteria:**

1. **Numeric faithfulness:** every number written in digits in the script appears in the retrieved evidence, with the same unit where the script states one. The check does not confirm that a number belongs to the right year or metric, so sampled scripts are also reviewed.
2. **Clean title card:** a multimodal judge finds no readable text or watermark. Failed images are retried up to 2 times.

## 5. Budget Estimate

Rate: `$1.57/h` (`$0.0004361/s`), the regular `gpu-l40s-a` price I used in Module 1. Marginal cost `c = rate x t_gen`; fixed cost per worker run `F = rate x (t_start + t_ready)`.

| Model | t_gen (s) | t_start + t_ready (s) | c | F | Source of timings |
|---|---|---|---|---|---|
| image | 1.3815 | 825.9 | $0.00060 | $0.3602 | [my Module 1 run](../../module-01-gpu-media-worker/README.md): generation and 165.9 s load measured, 660 s startup estimated on a DevLab |
| speech | 1.88 | 242.3 | $0.00082 | $0.1057 | course filled example, not yet measured by me |
| video | 157.49 | 722.2 | $0.06868 | $0.3150 | course filled example, not yet measured by me |

| Batch | Calculation | Cost |
|---|---|---|
| Images: 100 plus 20% retries, 2 Jobs | 2 x F + 120 x c | $0.79 |
| Narration: 100 clips, 1 Job | F + 100 x c | $0.19 |
| Video: 10 clips, 2 Jobs | 2 x F + 10 x c | $1.32 |
| **Total GPU** | | **$2.30** |

The run budget is `$5.00`. Retries are budgeted for images only. LLM calls and storage are not in this total; LLM calls will be recorded in the cost ledger.
