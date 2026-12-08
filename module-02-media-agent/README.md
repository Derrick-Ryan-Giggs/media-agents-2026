# Module 2: Media Agent (Homework 2)

An agent that makes title-card artwork for Safaricom explainer videos, with a Sana GPU
Endpoint as its tool and a separate judge agent that checks every image. It is the Homework 1
idea (title cards for the Safaricom Report Explainer Studio) turned into an agent.

Course: [Production AI Agents for Generative Media](https://github.com/DataTalksClub/production-ai-agents-for-media-generation)
(DataTalks.Club x Nebius), Module 2.

## What it does

For three topics (`mobile-payments`, `network-growth`, `dividends`) the agent:

1. starts a Sana Endpoint on Nebius Serverless AI (spot H100), once;
2. writes an image prompt from each topic's idea and generates it;
3. sends the image to the judge, which returns a typed `Review`: `PASS`, or `RETRY` with the
   problems and a fix for the prompt;
4. on `RETRY`, writes a new prompt that applies the fix and generates again, at most 3 times per
   topic;
5. stops the Endpoint when every topic is finished.

Every tool call is printed with `NamedCallback`, and the full run is saved in `out/hw2/`
(`trace.json`, `summary.json` and the images).

## Architecture: hybrid

The agent decides what to write and when to start and stop the GPU. Plain code decides
everything that costs money or has to hold every time:

| Rule | Where it is enforced |
| --- | --- |
| Image, GPU, spot pricing, disk, Endpoint token | `start_endpoint` (the agent never sees the token) |
| Style suffix on every prompt (flat vector, no text, no logos) | `generate_image` |
| At most 3 generations per topic, no more after a `PASS` | `generate_image` |
| One review per image, and only for an image the tool made | `review_image` |
| The Endpoint is stopped and deleted even if the run breaks | `cleanup()` in a `finally` |

I chose a hybrid, and not a fixed workflow, because the prompt-rewrite step after a `RETRY`
needs a model's judgment, but the cost rules must not depend on a prompt being obeyed.

## The judge's criteria

The judge sees the brief and one image. A `PASS` needs all of "must show" and none of "must not
show":

- the topic's main subject, for example phones and light trails over a city skyline for
  `mobile-payments`; cell towers, signal rings and green hills for `network-growth`; a baobab
  tree with coins growing like fruit for `dividends`;
- a flat vector illustration style;
- no readable text, letters, numbers, logos or watermark;
- no real person's face and no recognizable real person.

The judge is `zai-org/GLM-5.3-Flash` on Nebius Token Factory, one pinned model with no
fallback. I have not tested it against labeled good and bad images yet, so its verdicts are
not validated.

## Result of the run (2026-12-08)

| Topic | Attempts | Verdict | What the judge caught in attempt 1 |
| --- | --- | --- | --- |
| mobile-payments | 2 | PASS | Painterly style, and the phones and light trails did not link |
| network-growth | 2 | PASS | Photoreal style, and the towers read as generic pylons |
| dividends | 2 | PASS | Painterly render, not flat vector |

- Images generated: 6, passed: 3 of 3.
- Median generation time as the client saw it: 9.78 s (includes network time).
- Endpoint time, create to stop: 338 s, of which about 277 s were start and model load and
  about 61 s were generation.
- Estimated GPU cost: **$0.194**, which is $0.065 per passed image. That is 338 s at an assumed
  $2.07 per hour (the course's H100 spot price, not the price I was billed). The start and the
  model load are 82% of the cost, so one Endpoint for many images is much cheaper per image.
- Nothing was left running: `nebius ai endpoint list` and `nebius ai job list` were empty
  afterwards.

One image the judge passed, `network-growth-attempt2.png`, shows the "signal rings" as a halo
around the sun, not as rings coming from the towers. That is a point where the judge was
generous.

## Run it

```bash
cd module-02-media-agent
echo "NEBIUS_API_KEY=<your Token Factory key>" > .env   # .env is git-ignored
uv run python hw2_agent.py run --dry      # no GPU: placeholder images, real LLM and judge
uv run python hw2_agent.py judge FILE.png # only the judge, no GPU
uv run python hw2_agent.py run            # real run: starts a Sana Endpoint, costs money
```

You also need the [Nebius CLI](https://docs.nebius.com/cli/install) with a profile
(`nebius profile create`). Check `nebius ai endpoint list` afterwards.

## Files

| File | What it is |
| --- | --- |
| `hw2_agent.py` | The agent, the tools, the judge and the cleanup (my code) |
| `agent_utils.py`, `gen.py`, `gpu_utils.py` | Course helpers, unchanged |
| `out/hw2/` | The run's images, `trace.json` and `summary.json` |

Never commit `.env`, tokens or bucket keys.