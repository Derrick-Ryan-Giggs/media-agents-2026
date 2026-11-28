# Capstone Proposal: Safaricom Report Explainer Studio

Author: Ryan Giggs (Derrick Ryan Giggs), GitHub: Derrick-Ryan-Giggs
Course: Production AI Agents for Generative Media (Nebius x DataTalks.Club), 2026 cohort

## 1. Problem and User

- **Who is the user or audience?** Retail investors, business students and journalists in Kenya who want to understand Safaricom's performance but find 100+ page annual report PDFs hard to read.
- **What personalized media asset set does each run produce, and why does it matter?** For each (fiscal year, topic, audience) record the factory produces: a 1024x1024 title card image, a spoken narration of a 60-second script, and a deterministic chart drawn from the data. For a sampled subset it also produces a 5-second motion clip. Every number in the script is checked against the company's own figures before any GPU time is spent, so the explainers are fast to produce and safe to trust.

## 2. Input Records (`CSV` or `JSONL`)

- **Dataset source (synthetic or your own records):** `data/records_100.jsonl`, generated from combinations of fiscal year, topic and audience over public Safaricom annual report data that already sits in my BigQuery mart tables. No personal data.
- **Schema (`id` column + required fields):** `id`, `fiscal_year` (for example `FY2023`), `topic` (for example `M-PESA revenue growth`), `audience` (`general` or `investor`), `language` (`en`), `budget_cap_usd`. The evidence figures are not stored in the record: the agent fetches them at run time with `sql_query` and `rag_query` tools.
- **Target batch size for the capstone:** 100 records for image and speech, with a deterministic 10-record sample (`seed=42`) escalated to video.

## 3. GPU Media Models (At Least Two Modalities)

| Role | Exact Model ID & Revision | Modality | Target GPU & Preset | Licence Link |
|---|---|---|---|---|
| `image` | `Efficient-Large-Model/Sana_1600M_1024px_diffusers` (revision: pin the commit hash from the model page before submission) | Text-to-image (`1024x1024` PNG title card) | `gpu-l40s-a` (`1gpu-8vcpu-32gb`) | [Apache-2.0](https://huggingface.co/Efficient-Large-Model/Sana_1600M_1024px_diffusers/blob/main/LICENSE) |
| `speech` | `hexgrad/Kokoro-82M` (revision: pin the commit hash) | Text-to-speech (`MP3` narration) | `gpu-l40s-a` (`1gpu-8vcpu-32gb`) | [Apache-2.0](https://huggingface.co/hexgrad/Kokoro-82M) |
| `video` (optional) | `Wan-AI/Wan2.2-TI2V-5B-Diffusers` (revision: pin the commit hash) | Image/text-to-video (`832x480` MP4, 5 s) | `gpu-l40s-a` (`1gpu-8vcpu-32gb`) | [Apache-2.0](https://huggingface.co/Wan-AI/Wan2.2-TI2V-5B-Diffusers) |

Charts are drawn on CPU with matplotlib from the SQL results, never by an image model, because diffusion models garble numbers.

## 4. Pipeline & Quality Checks

- **Brief → Planner (LLM) → GPU Tools → Judge/Checks → Object Storage:**
  1. **Plan (`llm`, Nebius Token Factory):** reads the brief and decides which figures it needs.
  2. **Research (CPU tools):** `sql_query` (BigQuery marts) and `rag_query` (annual report passages) return the evidence.
  3. **Script and fact check (gate before any GPU spend):** the LLM writes a 60-second script as structured JSON (`script`, `image_prompt`, `motion_prompt`), citing which tool call supplied each number. A deterministic check then confirms every number in the script appears in the evidence. Failures go back to the writer, up to 2 retries.
  4. **Image (`image`) + judge:** renders the title card.
  5. **Narration (`speech`):** synthesizes the script once the fact check passes.
  6. **Animation (`video`):** runs only for the 10 sampled records whose image passed the judge.
  7. **Assemble and store:** title card, chart and narration are assembled into a video with ffmpeg and written to object storage with a manifest and cost record.
- **Which step runs asynchronously (Job or ticketed video generation)?** Image, speech and video all run as sharded GPU Jobs, with video as its own Job on the 10 sampled records. Each step is checkpointed per record in the manifest, so a killed run resumes without redoing finished work.
- **Two observable acceptance criteria the judge/check will enforce before accepting an asset:**
  1. **Numeric faithfulness:** 100% of the numbers in the script appear in the evidence returned by the tools (deterministic check, run before any GPU call).
  2. **Clean title card:** the image contains no readable text or watermark (multimodal judge). The image model is only used for artwork, because text and numbers come from the deterministic chart and the narration. Failed images retry up to 2 times.

## 5. Initial Budget Estimate (Using the Lesson 1.5 Cost Model)

These figures reuse the course's Module 1 `gpu-l40s-a` baseline from the filled example, because the same three models and the same batch sizes apply. They are a placeholder and will be replaced with my own Module 1 measurements.

- **GPU hourly rate (`$/h`) and source link:** `$1.5484/h` (`rate = $0.0004301/s`), `gpu-l40s-a`, taken from the course's filled example. I will replace it with the rate shown in the Nebius AI Cloud console for my account.
- **Marginal cost per asset (`c = rate × t_gen`) for each model:**
  - `image`: `$0.0004301 × 4.42 s = $0.0019`
  - `speech`: `$0.0004301 × 1.88 s = $0.0008`
  - `video`: `$0.0004301 × 157.49 s = $0.0677`
- **Fixed startup + load overhead (`F = rate × (t_start + t_ready)`) per worker run:**
  - `image`: `$0.1140`
  - `speech`: `$0.1042`
  - `video`: `$0.0004301 × 722.20 s = $0.3106`
- **Estimated total GPU cost for the capstone batch (100 image/speech records + 10 video records + ~20% retry allowance):**
  - 100 images (+20% retries = 120 generations) across 2 shard Jobs: `2 × $0.1140 + 120 × $0.0019 = $0.2280 + $0.2281 = $0.4561`
  - 100 voice clips across 1 shard Job: `$0.1042 + 100 × $0.0008 = $0.1042 + $0.0809 = $0.1851`
  - 10 videos across 2 shard Jobs: `2 × $0.3106 + 10 × $0.0677 = $0.6212 + $0.6774 = $1.2986`
  - **Total: about $1.94**, within a `$5.00` capstone run budget.
- **LLM cost:** planner and script-writer calls run on Nebius Token Factory and are tracked per record in the cost ledger. They are small next to the GPU line and not included in the total above.

## Open items before submission

- Pin the exact model revisions (commit hashes).
- Replace the placeholder rate and timings with my own Module 1 measurements.
- Confirm the GPU preset names in my Nebius account.