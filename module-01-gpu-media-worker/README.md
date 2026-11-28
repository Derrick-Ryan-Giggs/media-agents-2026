# Module 1, Homework 1: GPU Media Worker

## Idea

Title-card artwork for short explainer videos about Safaricom's annual reports. Each card matches one topic, the set shares one colour palette, and the same setup can be reused in Homework 3 and the capstone. Figures in the final videos will come from deterministic charts, not from the image model.

## Results

| Mobile payments | Network growth | Dividends | Capital spending | Customer growth |
|---|---|---|---|---|
| ![Mobile payments](homework1/asset-000.png) | ![Network growth](homework1/asset-001.png) | ![Dividends](homework1/asset-002.png) | ![Capital spending](homework1/asset-003.png) | ![Customer growth](homework1/asset-004.png) |

| Data usage | Regional expansion | Profit and margins | Digital finance | Annual report |
|---|---|---|---|---|
| ![Data usage](homework1/asset-005.png) | ![Regional expansion](homework1/asset-006.png) | ![Profit and margins](homework1/asset-007.png) | ![Digital finance](homework1/asset-008.png) | ![Annual report](homework1/asset-009.png) |

## Run

| Item | Value |
|---|---|
| Date | 28 November 2026 |
| Platform | Nebius Serverless AI DevLab, `eu-north1` |
| GPU and preset | L40S (`gpu-l40s-a`), 1 GPU, 8 vCPU, 32 GiB |
| Price | $1.57 per hour (regular) |
| Model | `Efficient-Large-Model/Sana_1600M_1024px_diffusers` |
| Revision | `ac0da2ff55fbe434795be0dce883042e4d49e2fc` |
| Output | 10 images, 1024x1024 |
| Model load time | 165.9 s |
| Median generation time | 1.38 s |
| Peak VRAM | 10.91 GB |

Files: [executed notebook](homework1/nb-first-generation-devlab.ipynb), [summary.json](homework1/summary.json), [hw1_cost.py](homework1/hw1_cost.py).

The notebook is the course's first-generation lesson notebook. My ten images come from its last code cell.

## Prompts

Suffix added to every prompt: `flat vector illustration, soft gradients, deep teal and emerald palette with warm amber highlights, centered composition, full bleed`

Each image uses its row number as the seed.

| Seed | Theme | Prompt | Time (s) |
|---|---|---|---|
| 0 | Mobile payments | Two large smartphones facing each other, a thick glowing arc of coins flowing between them, city skyline at dusk behind | 1.362 |
| 1 | Network growth | A tall cell tower on a green hill, bright circular signal rings around its top, savanna sunrise | 1.373 |
| 2 | Dividends | A large baobab tree with golden coins hanging from its branches like fruit, warm evening light | 1.384 |
| 3 | Capital spending | A yellow construction crane lowering a giant spool of glowing fiber cable onto green hills | 1.374 |
| 4 | Customer growth | A cheerful crowd of people walking up a rising hillside path toward a bright sunrise | 1.372 |
| 5 | Data usage | Village homes at night with luminous streams of light rising into soft clouds | 1.39 |
| 6 | Regional expansion | Aerial view of a glowing road crossing a river bridge between two green regions at dawn | 1.383 |
| 7 | Profit and margins | Three glowing amber bars increasing in height beside a small stack of coins | 1.394 |
| 8 | Digital finance | Close view of a hand holding a smartphone, a ribbon of light flowing from it to a market fruit stall | 1.389 |
| 9 | Annual report | An open book with city buildings rising from its pages | 1.38 |

## Cost

Startup time is **estimated at 660 s** from the console times of an earlier DevLab creation the same day. It was not measured for this run.

- Fixed cost per run: F = price per second x (startup + load) = $0.3602
- Marginal cost per asset: c = price per second x median generation time = $0.00060
- Cost per asset at N assets: c + F / N
- **Cost per asset at N = 1000: $0.00096**

Reproduce from the repo root (standard library only):

```
python3 module-01-gpu-media-worker/homework1/hw1_cost.py --rate-per-hour 1.57 \
  --t-start 660 --t-ready 165.9 --api-price 0.001048576 \
  --gen 1.362 1.373 1.384 1.374 1.372 1.39 1.383 1.394 1.389 1.38
```

## Self-hosting breakeven

Closest hosted equivalent: [fal.ai Sana](https://fal.ai/models/fal-ai/sana), listed at $0.001 per megapixel (checked 28 November 2026). The listing does not name the exact Sana variant or say how megapixels are rounded. Billing in proportion to size gives p = $0.00105 per 1024x1024 image.

Breakeven: N* = F / (p - c) = **about 808 images per run**.

The result is sensitive to the assumptions:

| Assumption | Breakeven (images) |
|---|---|
| p = $0.00105, startup 660 s (main case) | 808 |
| p = $0.001 flat per image, startup 660 s | 907 |
| p = $0.002 (rounded up to 2 MP), startup 660 s | 258 |
| p = $0.00105, startup 240 s | 397 |

## Limits

A hosted API has no startup cost and no idle billing. The GPU price is a single point in time, only one run is reported, and engineering time is not counted.
