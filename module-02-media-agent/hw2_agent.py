"""Homework 2: a media agent with a GPU tool and a judge.

The agent makes title-card artwork for Safaricom explainer videos (the idea from Homework 1).
  * GPU tool: a Sana Endpoint on Nebius Serverless AI. The agent decides WHEN to start and stop
    it. Our code decides everything that costs money: image, GPU, disk, token, attempt caps.
  * Judge: a separate agent with its own instructions. It looks at each image and returns a typed
    Review: PASS, or RETRY with the problems and a fix for the prompt. On RETRY the agent
    generates again, up to MAX_ATTEMPTS per topic (enforced in code, not in the prompt).
  * Trace: every tool call is printed by NamedCallback, and the whole run goes to out/hw2/.

Run it from this folder:

    uv run python hw2_agent.py run --dry     # NO GPU: placeholder images, real LLM + judge (cents)
    uv run python hw2_agent.py judge FILE.png # just the judge on one image (no GPU)
    uv run python hw2_agent.py run           # the real run: starts a Sana Endpoint (costs money)

Whatever happens, `finally` stops and deletes the Endpoint at the end of a real run.
"""

import argparse
import asyncio
import json
import statistics
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Literal

import dotenv

HERE = Path(__file__).resolve().parent
dotenv.load_dotenv(HERE / ".env", override=True)  # before gpu_utils: it reads env when imported

from pydantic import BaseModel, model_validator  # noqa: E402
from pydantic_ai import Agent, BinaryContent, ModelRetry, RunContext  # noqa: E402

from agent_utils import NamedCallback, lesson_model, token_factory_model  # noqa: E402

# ---------------------------------------------------------------------------------------------
# Settings. Everything that costs money or limits the run lives here, not in a prompt.
# ---------------------------------------------------------------------------------------------
SANA_MODEL = "Efficient-Large-Model/Sana_1600M_1024px_diffusers"
SANA_IMAGE = "cr.eu-north1.nebius.cloud/e00gw2b7v3pxetvpy7/sana-serve:d315ae1"  # from lesson 2.3
JUDGE_MODEL = "zai-org/GLM-5.3-Flash"  # ONE pinned model, no fallback (lesson 2.4)
IMAGE_SIZE = "1024x1024"
MAX_ATTEMPTS = 3  # image generations per topic
DEFAULT_USD_PER_HOUR = 2.07  # the course's H100 spot price (lesson 2.3). Confirm in your console
OUT = HERE / "out" / "hw2"

SUFFIX = (
    "flat vector illustration, soft gradients, square composition, "
    "no text, no logos, no watermark"
)


@dataclass(frozen=True)
class Topic:
    idea: str
    must_show: tuple[str, ...]


TOPICS: dict[str, Topic] = {
    "mobile-payments": Topic(
        idea="Glowing green light trails linking phone silhouettes across a stylized "
        "East African city skyline at dusk",
        must_show=("several phones or phone silhouettes", "light trails linking them",
                   "a city skyline"),
    ),
    "network-growth": Topic(
        idea="Cell towers on rolling green hills with concentric signal rings spreading "
        "over a savanna sunrise",
        must_show=("at least one cell tower", "concentric signal rings", "green hills"),
    ),
    "dividends": Topic(
        idea="A baobab tree whose coins grow like fruit, warm golden light",
        must_show=("a baobab-style tree", "coins growing on the tree like fruit",
                   "warm golden light"),
    ),
}
TopicName = Literal["mobile-payments", "network-growth", "dividends"]


def brief(topic: str) -> str:
    t = TOPICS[topic]
    show = "\n".join(f"- {s}" for s in (*t.must_show, "flat vector illustration style"))
    return (
        f"Topic: {topic}\nIdea: {t.idea}\n\nMust show:\n{show}\n\n"
        "Must not show:\n"
        "- any readable text, letters, numbers, logos or watermark\n"
        "- a real person's face, or a recognizable real person"
    )


# ---------------------------------------------------------------------------------------------
# The judge: a separate agent whose answer is a typed Review
# ---------------------------------------------------------------------------------------------
class Review(BaseModel):
    verdict: Literal["PASS", "RETRY"]
    problems: list[str]
    fix: str

    @model_validator(mode="after")
    def retry_says_what_to_change(self):
        if self.verdict == "RETRY" and not (self.problems and self.fix.strip()):
            raise ValueError("A RETRY needs at least one problem and a fix for the prompt.")
        return self


JUDGE_INSTRUCTIONS = """
You review title-card images for explainer videos about Safaricom's annual reports.
You get a brief and one image. Compare the image with the brief.

PASS only if everything in "Must show" is clearly visible and nothing from "Must not show"
is in the image. Look at the corners and edges too: a small signature, letters or a logo
there is a RETRY. Otherwise answer RETRY: list the problems and say how to change the
image prompt to fix them.
""".strip()


def make_judge(model) -> Agent:
    return Agent(model=model, name="image_judge", output_type=Review,
                 instructions=JUDGE_INSTRUCTIONS)


def image_content(path: Path) -> BinaryContent:
    suffix = path.suffix.lower().lstrip(".")
    media = "image/jpeg" if suffix in ("jpg", "jpeg") else f"image/{suffix}"
    return BinaryContent(data=path.read_bytes(), media_type=media)


# ---------------------------------------------------------------------------------------------
# State: what the tools share. In memory: a new State() resets the caps.
# ---------------------------------------------------------------------------------------------
@dataclass
class State:
    judge: Agent
    dry: bool = False
    usd_per_hour: float = DEFAULT_USD_PER_HOUR
    max_attempts: int = MAX_ATTEMPTS
    attempts: dict[str, int] = field(default_factory=dict)  # topic -> generations so far
    images: dict[str, str] = field(default_factory=dict)  # image path -> topic
    reviews: dict[str, Review] = field(default_factory=dict)  # image path -> its saved Review
    passed: dict[str, str] = field(default_factory=dict)  # topic -> the image that got PASS
    gen_times: list[float] = field(default_factory=list)  # seconds per image, as the client saw
    endpoint_s: float = 0.0  # seconds the Endpoint existed running, create -> stop
    events: list[dict] = field(default_factory=list)  # the trace, saved as trace.json


# Endpoints the run created. An Endpoint goes in as soon as Nebius accepts it, so cleanup
# can always find and delete it, even when the run breaks while the model is still loading.
endpoints: dict = {}
running_since: dict[str, float] = {}


def note(state: State, kind: str, **data) -> None:
    state.events.append({"t": datetime.now().isoformat(timespec="seconds"), "kind": kind, **data})


# ---------------------------------------------------------------------------------------------
# GPU tools (the agent decides when; our code decides how)
# ---------------------------------------------------------------------------------------------
def start_endpoint(ctx: RunContext[State], model: Literal["sana"]) -> str:
    """
    Start the GPU endpoint for the model and wait until it's ready.
    sana generates images. It takes several minutes. A running endpoint is reused.
    """
    state = ctx.deps
    if state.dry:
        running_since.setdefault(model, time.monotonic())
        note(state, "start_endpoint", dry=True)
        return f"The {model} endpoint is ready (dry run: no GPU)"

    import nebius_serverless as ns

    endpoint = endpoints.get(model)
    if endpoint is None:
        name = f"agent-sana-{datetime.now():%Y%m%d-%H%M%S}"
        endpoint = ns.Endpoint(
            name=name,
            image=SANA_IMAGE,
            port=8000,
            gpu="h100",
            pricing="spot",  # cheaper, but Nebius can take the GPU back
            disk="500Gi",
            shm="16Gi",
        ).create()  # token auth: the library makes the token, the agent never sees it
        endpoints[model] = endpoint
        running_since[model] = time.monotonic()
        print(f"Created {name}: {endpoint.id}")
        note(state, "endpoint_created", name=name)
    elif model not in running_since:
        endpoint.start()
        running_since[model] = time.monotonic()

    endpoint.wait("30m", probe="/v1/models")  # RUNNING is not ready: wait until it answers
    if endpoint.status != "RUNNING":
        raise RuntimeError(f"The {model} endpoint is {endpoint.status}: check its logs")
    note(state, "endpoint_ready", seconds=round(time.monotonic() - running_since[model], 1))
    return f"The {model} endpoint is ready"


def _stop(state: State, model: str) -> str:
    if model not in running_since:
        return f"The {model} endpoint isn't running"
    if not state.dry:
        endpoints[model].stop()
        endpoints[model].wait("10m", until="stopped")
    state.endpoint_s += time.monotonic() - running_since.pop(model)
    note(state, "endpoint_stopped", total_s=round(state.endpoint_s, 1))
    return f"The {model} endpoint is stopped"


def stop_endpoint(ctx: RunContext[State], model: Literal["sana"]) -> str:
    """
    Stop the GPU endpoint for the model. Call it as soon as you don't need that model.
    """
    return _stop(ctx.deps, model)


def generate_image(ctx: RunContext[State], topic: TopicName, prompt: str) -> str:
    """
    Generate one title-card image for the topic with the sana endpoint and return its path.
    The prompt describes the scene. Style, size and seed are set by the system.
    """
    state = ctx.deps
    if "sana" not in running_since:
        raise ModelRetry("The sana endpoint isn't running. Call start_endpoint('sana') first.")
    if topic in state.passed:
        raise ModelRetry(f"{topic} already has an image that got PASS. Move to the next topic.")
    if state.attempts.get(topic, 0) >= state.max_attempts:
        return (f"Stop: no attempts left for {topic}. Do not generate it again; "
                "report that it got no PASS.")
    if SUFFIX not in prompt:  # the style is ours, not the agent's
        prompt = f"{prompt.rstrip(' .,')}, {SUFFIX}"

    n = state.attempts[topic] = state.attempts.get(topic, 0) + 1
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{topic}-attempt{n}.png"

    start = time.monotonic()
    if state.dry:
        from PIL import Image

        Image.new("RGB", (512, 512), (110, 150, 110)).save(path)  # a placeholder, no GPU
    else:
        from gen import ImageGenerator

        endpoint = endpoints["sana"]
        gen = ImageGenerator(endpoint.url, SANA_MODEL, token=endpoint.token, size=IMAGE_SIZE)
        gen.generate_image(prompt).save(path)
    seconds = time.monotonic() - start
    state.gen_times.append(seconds)
    state.images[str(path)] = topic
    note(state, "image", topic=topic, attempt=n, path=str(path), seconds=round(seconds, 2),
         prompt=prompt)
    return str(path)


async def review_image(ctx: RunContext[State], topic: TopicName, image: str) -> Review:
    """
    Check an image against the topic's brief. Pass a path that generate_image returned.
    Returns PASS, or RETRY with the problems and a fix for the prompt.
    """
    state = ctx.deps
    if state.images.get(image) != topic:
        raise ModelRetry(f"Pass a path that generate_image returned for {topic}.")
    if image not in state.reviews:  # one review per image: asking again is no second vote
        run = await state.judge.run(
            [f"Brief:\n{brief(topic)}\n\nReview this image.", image_content(Path(image))],
            usage=ctx.usage,
        )
        state.reviews[image] = run.output
        if run.output.verdict == "PASS":
            state.passed[topic] = image
        note(state, "review", topic=topic, image=image, verdict=run.output.verdict,
             problems=run.output.problems, fix=run.output.fix)
    return state.reviews[image]


# ---------------------------------------------------------------------------------------------
# The media agent
# ---------------------------------------------------------------------------------------------
MEDIA_INSTRUCTIONS = """
You make title-card artwork for explainer videos about Safaricom's annual reports.
You get three topics, each with an idea. For each topic:

1. Write one image prompt from the idea: a scene, with no text and no logos.
2. Generate it with generate_image, then check it with review_image.
3. If the verdict is RETRY, write a new prompt that applies the fix, and generate again.
   The tools limit the attempts.
4. Stop with a topic when it has a PASS, or when the tools say no attempts are left.

The image model runs on a GPU endpoint that costs money while it runs. Start it once,
before the first image, and stop it as soon as every topic is finished.

Answer with one line per topic: topic, attempts, verdict, image path. If a topic got no PASS,
say so. Never call an image good unless review_image said PASS.
""".strip()


def make_media_agent(model) -> Agent:
    return Agent(
        name="media_agent",
        model=model,
        deps_type=State,
        tools=[start_endpoint, stop_endpoint, generate_image, review_image],
        instructions=MEDIA_INSTRUCTIONS,
    )


def task_text() -> str:
    return "Make the title cards for these topics:\n\n" + "\n\n".join(
        f"- {name}: {t.idea}" for name, t in TOPICS.items()
    )


# ---------------------------------------------------------------------------------------------
# Cleanup and report
# ---------------------------------------------------------------------------------------------
def cleanup(state: State) -> None:
    """Runs whatever happened: stop, then delete, every Endpoint this run created."""
    for model in list(running_since):
        try:
            _stop(state, model)
        except Exception as e:  # keep going: deleting is what stops the billing for good
            print(f"stop failed for {model}: {e}")
    if state.dry:
        return
    from gpu_utils import delete_agent_endpoints

    for model in list(endpoints):
        try:
            endpoints.pop(model).delete()
        except Exception as e:
            print(f"delete failed for {model}: {e}")
    delete_agent_endpoints()  # also finds an Endpoint a broken run left behind


def report(state: State, output: str) -> None:
    from gpu_utils import add_cost, costs, print_costs

    costs.clear()
    gen_s = sum(state.gen_times)
    add_cost("sana endpoint" + (" (dry)" if state.dry else ""), state.endpoint_s,
             0.0 if state.dry else state.usd_per_hour,
             gen_s=gen_s if not state.dry else None)
    n_pass = len(state.passed)
    median = statistics.median(state.gen_times) if state.gen_times else 0.0
    n_img = len(state.gen_times)

    print("\n=== RESULT ===")
    print(output)
    print("\n=== PER TOPIC ===")
    for topic in TOPICS:
        verdict = "PASS" if topic in state.passed else "no PASS"
        print(f"{topic:<16} attempts={state.attempts.get(topic, 0)}  {verdict}  "
              f"{state.passed.get(topic, '')}")
    print(f"\nimages generated: {n_img}  (passed: {n_pass}/{len(TOPICS)})")
    print(f"median generation time as the client saw it: {median:.2f} s")
    print()
    print_costs()
    if n_pass and not state.dry:
        cost = sum(c["usd"] for c in costs)
        print(f"\ncost per PASSED image: ${cost / n_pass:.4f} "
              f"(Endpoint total / {n_pass}; the start and model load dominate)")

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "trace.json").write_text(json.dumps(state.events, indent=2))
    (OUT / "summary.json").write_text(json.dumps({
        "dry": state.dry,
        "usd_per_hour": state.usd_per_hour,
        "endpoint_seconds": round(state.endpoint_s, 1),
        "gen_times_s": [round(t, 3) for t in state.gen_times],
        "attempts": state.attempts,
        "passed": state.passed,
        "reviews": {k: v.model_dump() for k, v in state.reviews.items()},
        "estimated_usd": round(sum(c["usd"] for c in costs), 4),
    }, indent=2))
    print(f"\nsaved: {OUT / 'summary.json'} and {OUT / 'trace.json'}")


# ---------------------------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------------------------
async def run(dry: bool, usd_per_hour: float, max_attempts: int,
              media_model=None, judge_model=None) -> State:
    state = State(judge=make_judge(judge_model or token_factory_model(JUDGE_MODEL)),
                  dry=dry, usd_per_hour=usd_per_hour, max_attempts=max_attempts)
    agent = make_media_agent(media_model or lesson_model())
    output = "(the run broke before the agent answered)"
    try:
        result = await agent.run(task_text(), deps=state,
                                 event_stream_handler=NamedCallback(agent))
        output = result.output
    finally:
        cleanup(state)  # whatever happens to the agent, our code stops and deletes the Endpoint
        report(state, output)
    return state


async def judge_one(image: Path, topic: str, judge_model=None) -> Review:
    judge = make_judge(judge_model or token_factory_model(JUDGE_MODEL))
    result = await judge.run([f"Brief:\n{brief(topic)}\n\nReview this image.",
                              image_content(image)])
    return result.output


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="run the agent")
    r.add_argument("--dry", action="store_true", help="no GPU: placeholder images")
    r.add_argument("--usd-per-hour", type=float, default=DEFAULT_USD_PER_HOUR)
    r.add_argument("--max-attempts", type=int, default=MAX_ATTEMPTS)

    j = sub.add_parser("judge", help="run only the judge on one image (no GPU)")
    j.add_argument("image", type=Path)
    j.add_argument("--topic", choices=list(TOPICS), default="mobile-payments")

    a = ap.parse_args()
    if a.cmd == "run":
        asyncio.run(run(a.dry, a.usd_per_hour, a.max_attempts))
    else:
        review = asyncio.run(judge_one(a.image, a.topic))
        print(review.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
