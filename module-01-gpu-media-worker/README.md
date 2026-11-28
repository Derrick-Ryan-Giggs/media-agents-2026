# Homework 1: GPU Media Worker (write-up skeleton)

Submit at: https://courses.datatalks.club/production-ai-agents-generative-media/homework/module1
Due: end of Module 1 (Sun 29 Nov 2026). Check the platform for the exact time.

Fill every `<...>`. Items marked TODO need a real run. All answers are about my own run.

## Plan (decided choices, change if needed)

| Choice | Pick | Why |
|---|---|---|
| Idea | Title-card artwork for Safaricom explainer videos | Same idea reused in Homework 3 and the capstone |
| Modality | Image | Easiest path, and the lesson 02 notebook records the times for me |
| Model | Sana (the lesson 02 model) | Same family the capstone proposal uses |
| How to run | DevLab (JupyterLab on an L40S) with `nb-first-generation-devlab.ipynb` | No heavy local install, the GPU stack stays on Nebius. Regular price about $1.55/h (course README, read 2026-11-16, verify on the day), so keep the session short |
| GPU | L40S (what the lesson default uses, confirm in the console) | |
| Assets | 10 prompts, seeds 0 to 9 | Reproducible, one startup, one load, ten generations |

If I use a Job or a cookbook Endpoint on a preemptible GPU instead, the price is lower. Use whichever price my run actually paid.

## The 10 prompts

Common suffix for every prompt: `flat vector illustration, soft gradients, square composition, no text, no logos, no watermark`

| # | Seed | Theme | Prompt (before the suffix) |
|---|---|---|---|
| 1 | 0 | Mobile payments | Glowing green light trails linking phone silhouettes across a stylized East African city skyline at dusk |
| 2 | 1 | Network growth | Cell towers on rolling green hills with concentric signal rings spreading over a savanna sunrise |
| 3 | 2 | Dividends | A baobab tree whose coins grow like fruit, warm golden light |
| 4 | 3 | Capital spending | Cranes and fiber cables laid across a landscape, blueprint lines fading into scenery |
| 5 | 4 | Customer growth | A crowd of abstract figures forming an upward curve, bright and optimistic |
| 6 | 5 | Data usage | Streams of luminous data flowing from a village into the clouds |
| 7 | 6 | Regional expansion | A stylized map-shaped landscape with glowing paths crossing a border at dawn |
| 8 | 7 | Profit and margins | Balanced scales with a rising bar of light on one side, calm teal palette |
| 9 | 8 | Digital finance | A hand holding a phone from which a river of light flows into a small market stall |
| 10 | 9 | Annual report | An open book whose pages fold into a skyline of buildings |

The prompts avoid brand logos and any text, because image models garble text. Figures in the final videos come from deterministic charts.

## Measurements (TODO, from the run)

| Item | Value |
|---|---|
| Date and time of run | TODO |
| Region | TODO |
| GPU and preset | TODO |
| Price per hour paid (USD) | TODO (preemptible price for my GPU and region at run time, or the regular DevLab price; see https://nebius.com/prices) |
| Startup time `t_start` (s) | TODO |
| Model load time `t_ready` (s) | TODO |
| Generation time per asset (s), 10 values | TODO |

Then run:

```bash
python3 hw1_cost.py --rate-per-hour <PRICE> --t-start <S> --t-ready <R> \
    --gen <10 times separated by spaces> --api-price <OPTIONAL_API_PRICE_PER_ASSET>
```

It prints the median generation time (Question 6) and the projected cost per asset at N = 1000 (Question 7). Before submitting, compare its formulas with lesson 05 and adjust if the lesson defines them differently.

## What the submission must include (from the Module 1 README)

- A notebook or `.py` script (my choice): the executed notebook from the run, saved in this folder and linked in the post.
- The model used, generation time, projected cost per asset and the creative idea.
- The per-call API price for the same model, or the closest equivalent if no service offers that model.
- A calculation of the number of assets needed to reach the self-hosting breakeven point.

## Answers

**Question 1. What is the creative idea behind your asset and why did you choose this topic?**
I want to turn my Safaricom annual report Q&A system into short explainer videos, and every video needs an artwork title card that fits its topic (payments, network growth, dividends and so on). I generated ten title cards, one per topic, with no text or logos in the image, because the numbers will come from charts drawn separately. I chose it because I can reuse the same factory in Homework 3 and my capstone.

**Question 2. Which model did you use?**
TODO: exact model ID, for example `Efficient-Large-Model/Sana_1600M_1024px_diffusers` (confirm against the notebook).

**Question 3. Which modality?** Image.

**Question 4. How did you run it?** DevLab (change if I use a Job or an Endpoint).

**Question 5. Which GPU?** TODO (L40S, H100, H200, RTX PRO 6000 or Other).

**Question 6. Median generation time per asset (s):** TODO (from `hw1_cost.py`).

**Question 7. Projected cost per asset at N = 1000 (USD):** TODO (from `hw1_cost.py`).

## Self-host breakeven (required by the Module 1 README)

Break-even compares self-hosting with paying a hosted API `p` dollars per image:

`N* = F / (p - c)` assets per run, where `F` is the fixed cost per run and `c` is the cost per asset. Above `N*`, self-hosting is cheaper. If `p <= c`, the API is always cheaper.

| Item | Value |
|---|---|
| API compared against | fal.ai Sana, https://fal.ai/models/fal-ai/sana (closest hosted equivalent to the Sana I run; re-check the price on the day I submit) |
| API price per image `p` (USD) | about $0.0010 for a 1024x1024 image. The page lists $0.001 per megapixel (checked 2026-11-28) and 1024x1024 is about 1.05 megapixels. The per-image figure is my calculation, confirm how the page bills output size |
| `F` | TODO |
| `c` | TODO |
| `N*` | TODO |

Caveats to state honestly: a hosted API has no startup cost and no idle risk, my GPU price is a spot or regular price at one point in time, and engineering time is not counted.

## Learning in public post (draft)

```
Completed Module 1 of Production AI Agents for Generative Media!

I ran <model> on Nebius Serverless AI and generated these 10 title-card images (attached).
It takes <Z> s to generate one asset (median of 10).
At 1000 assets, one costs about $<X>.

The idea: title-card artwork for explainer videos about Safaricom's annual reports,
the first step of a factory that turns report data into narrated explainers.

My code: <LINK>

@DataTalksClub @Nebius
```

Do not share credentials, Endpoint tokens or bucket keys. Submit the post link with the homework.

## Checklist

- [ ] AI Cloud promo code redeemed
- [ ] Run once, ten assets, one startup, one model load
- [ ] Assets saved (small PNGs)
- [ ] Executed notebook downloaded from JupyterLab and saved in `module-01-gpu-media-worker/homework1/`, pushed to GitHub
- [ ] Times and price recorded
- [ ] `hw1_cost.py` run, Questions 6 and 7 filled
- [ ] Post published and link ready
- [ ] Form submitted
- [ ] **Cleanup:** stop or delete every Endpoint, Job and DevLab, delete bucket data I no longer need, check Billing then Usage the next day. A stopped DevLab still bills its disk until deleted.