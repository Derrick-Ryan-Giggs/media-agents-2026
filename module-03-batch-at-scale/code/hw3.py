"""Homework 3 driver: 200 birthday storybook illustrations on Spot H100 Jobs.

Stages (each one can be re-run safely, finished Jobs and reviews are reused):

    python hw3.py prepare   write data/orders-200.csv and check it
    python hw3.py pilot     group 1: draw 5 pictures, cancel the Job, save what survived
    python hw3.py go        replacement Job for group 1, groups 2 to 8, reviews, summary.json
    python hw3.py status    show Jobs, reviews and the spend so far
    python hw3.py report    rebuild summary.json and print the four homework answers
"""

import argparse
import asyncio
import csv
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from batch_costs import review_picture, split_kids
from batch_jobs import TERMINAL, SpotBatch, read_rows, wait_for_jobs
from pydantic_ai import Agent, NativeOutput

from module2 import INSTRUCTIONS, LLMPrice, Review, check_judge_account, judge_model
from spot_resume import (
    cancel_and_wait,
    drawn_order_ids,
    fingerprints,
    finished_time,
    first_snapshot,
    job_info,
    picture_keys,
    submit_pausing_worker,
    wait_for_pictures,
)

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"
SOURCE_CSV = DATA / "kids-200.csv"
ORDERS_CSV = DATA / "orders-200.csv"

RUN_ID = "hw3-run1"
BUCKET = os.getenv("BUCKET", "giggs-media-agents-2026")
GROUP_SIZE = 25
PAUSE_AFTER = 5
NOT_COMPLETE = {"MISSING", "INVALID"}

# Limits chosen before launch. They are written into summary.json.
CONFIG = {
    "budget_usd": 6.00,  # stop before a new Job if the projected spend passes this
    "deadline_min": 240,  # stop before a new Job this long after the first submission
    "min_pass_rate": 0.30,  # judge floor on illustrations
    "floor_after_reviews": 50,  # ignore the floor until this many pictures are reviewed
    "review_per_group": GROUP_SIZE,  # pictures reviewed per Job (25 = all of them)
    "spot_usd_per_hour": 2.07,  # fixed example rate, the same one used in Module 2
    "judge_usd_per_million_in": 0.10,  # google/gemma-3-27b-it on Token Factory
    "judge_usd_per_million_out": 0.30,
    "estimated_job_min": 8.0,  # startup dominates: about 7 minutes per Job in the recording
}

SETTINGS = [
    "in a sunny green garden full of tall flowers",
    "on the wide veranda of a small house with paper lanterns",
    "under a big acacia tree on a golden afternoon",
    "in a cosy room with a big window and soft morning light",
    "on a grassy hill above a little village at sunrise",
    "beside a calm lake with a wooden jetty",
    "in a lively market square with striped awnings",
    "in a backyard with a wooden fence and balloons",
]


# --- 1. the orders -----------------------------------------------------------------------------


def first_gift(wishlist: str) -> str:
    """The first item of the wishlist, as it reads in a sentence."""
    gift = wishlist.split(",")[0].strip()
    if gift[:1].isupper() and not gift[:2].isupper():
        gift = gift[0].lower() + gift[1:]
    return gift


def who(age: int) -> str:
    if age <= 4:
        return "toddler"
    if age <= 12:
        return "child"
    return "teenager"


def make_order(index: int, row: dict[str, str]) -> dict[str, str]:
    """Add the three text fields the worker needs: wish, greeting and prompt."""
    name, age, wishlist = row["name"], int(row["age"]), row["wishlist"]
    gift = first_gift(wishlist)
    setting = SETTINGS[index % len(SETTINGS)]
    return {
        **row,
        "wish": f"Dear {name}, at {age} you light up every room. I hope you get {wishlist}. Happy birthday!",
        "greeting": f"Happy birthday, {name}! Here is your storybook picture with {gift}.",
        "prompt": (
            f"A whimsical children's-book storybook illustration: a happy {who(age)}, about {age} years old, "
            f"joyfully using {gift}, {setting}. Warm sunny colors, soft painterly style, centered composition. "
            "No lettering, no logos, no brand names, no text."
        ),
    }


def check_orders(orders: list[dict[str, str]]) -> None:
    """The same rules as the worker's KidProfile, plus 200 unique IDs."""
    ids = [o["id"] for o in orders]
    if len(orders) != 200 or len(set(ids)) != 200:
        raise ValueError(f"Expected 200 unique orders, found {len(orders)} rows and {len(set(ids))} IDs.")
    for o in orders:
        if not 1 <= int(o["age"]) <= 18:
            raise ValueError(f"{o['id']}: age {o['age']} is outside 1 to 18")
        for field in ("name", "wishlist", "wish", "greeting", "prompt"):
            if not o[field].strip():
                raise ValueError(f"{o['id']}: empty {field}")


def make_judge() -> Agent:
    """The lesson's picture judge (Gemma 3 27B, same Review type), with one change.

    The lesson's live_judge() sends two system messages and Gemma's chat template on Token
    Factory answers 400 "Conversation roles must alternate". Here the review instructions travel
    inside the user message (see brief) and the typed Review comes back through a JSON schema.
    No system message is sent.
    """
    return Agent(judge_model(), output_type=NativeOutput(Review), model_settings={"temperature": 0})


def brief(order: dict[str, str]) -> str:
    """The judge instructions and checklist for one order (replaces the Christmas checklist)."""
    return (
        f"{INSTRUCTIONS}\n\n"
        f"Storybook scene: {order['prompt']}\n"
        f"Must show: a child or teenager using this gift: {first_gift(order['wishlist'])}.\n"
        "Must not show: lettering or logos."
    )


def cmd_prepare(_: argparse.Namespace) -> None:
    source = read_rows(SOURCE_CSV)
    orders = [make_order(i, row) for i, row in enumerate(source)]
    check_orders(orders)
    with ORDERS_CSV.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(orders[0]))
        writer.writeheader()
        writer.writerows(orders)
    print(f"Wrote {len(orders)} orders to {ORDERS_CSV}")
    groups = split_kids(orders, GROUP_SIZE)
    print(f"{len(groups)} groups of {GROUP_SIZE}: {groups[0][0]['id']}..{groups[0][-1]['id']}, ..., "
          f"{groups[-1][0]['id']}..{groups[-1][-1]['id']}")
    for o in (orders[0], orders[1], orders[199]):
        print(f"\n{o['id']} {o['name']} ({o['age']}), wishlist: {o['wishlist']}")
        print("  greeting:", o["greeting"])
        print("  prompt:  ", o["prompt"])
    print("\nJudge checklist for the first order:\n" + brief(orders[0]))


# --- 2. state, limits and costs -----------------------------------------------------------------


def now() -> datetime:
    return datetime.now(timezone.utc)


def state_file(batch: SpotBatch) -> Path:
    return batch.folder / "hw3-state.json"


def load_state(batch: SpotBatch) -> dict:
    path = state_file(batch)
    if path.exists():
        return json.loads(path.read_text())
    return {"config": dict(CONFIG), "jobs": {}, "groups": {}, "states": {}, "reviews": {}}


def save_state(batch: SpotBatch, st: dict) -> None:
    path = state_file(batch)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(st, indent=2, sort_keys=True))
    temporary.replace(path)


def setup(args: argparse.Namespace | None = None) -> tuple[SpotBatch, dict, list[dict[str, str]]]:
    if not ORDERS_CSV.exists():
        raise SystemExit("Run `python hw3.py prepare` first.")
    orders = read_rows(ORDERS_CSV)
    check_orders(orders)
    batch = SpotBatch(BUCKET, run_id=RUN_ID)
    st = load_state(batch)
    for name in ("spot_rate", "review_per_group"):
        value = getattr(args, name, None) if args else None
        if value is not None:
            st["config"]["spot_usd_per_hour" if name == "spot_rate" else name] = value
    save_state(batch, st)
    return batch, st, orders


def job_window(batch: SpotBatch, label: str, job_id: str) -> tuple[datetime, datetime, str]:
    """Created time, finished time (or now) and state of one Job."""
    job = job_info(job_id)
    created = datetime.fromisoformat(job["metadata"]["created_at"])
    state = job["status"]["state"]
    if state in TERMINAL:
        fallback = "before-resume.json" if label == "g01-first" else None
        try:
            return created, finished_time(batch, label, job, fallback_key=fallback), state
        except ValueError:
            pass
    return created, now(), state


def judge_usd(st: dict) -> float:
    cfg = st["config"]
    price = LLMPrice(input_per_m=cfg["judge_usd_per_million_in"], output_per_m=cfg["judge_usd_per_million_out"])
    reviews = st["reviews"].values()
    return price.cost(sum(r.get("tokens_in", 0) for r in reviews), sum(r.get("tokens_out", 0) for r in reviews))


def gpu_usd(batch: SpotBatch, st: dict) -> float:
    seconds = sum((end - start).total_seconds() for start, end, _ in
                  (job_window(batch, label, job) for label, job in st["jobs"].items()))
    return seconds / 3600 * st["config"]["spot_usd_per_hour"]


def pass_stats(st: dict) -> tuple[int, int]:
    reviewed = [r for r in st["reviews"].values() if r["verdict"] not in NOT_COMPLETE]
    return sum(r["verdict"] == "PASS" for r in reviewed), len(reviewed)


def limit_reason(batch: SpotBatch, st: dict) -> str | None:
    """Why a new Job must not start, or None. Checked before every new submission."""
    cfg = st["config"]
    if st.get("first_created_at"):
        elapsed = (now() - datetime.fromisoformat(st["first_created_at"])).total_seconds() / 60
        if elapsed > cfg["deadline_min"]:
            return f"deadline: {elapsed:.0f} min since the first submission, limit {cfg['deadline_min']} min"
    projected = gpu_usd(batch, st) + judge_usd(st) + cfg["estimated_job_min"] / 60 * cfg["spot_usd_per_hour"]
    if projected > cfg["budget_usd"]:
        return f"budget: projected ${projected:.2f} with one more Job, limit ${cfg['budget_usd']:.2f}"
    return None


def floor_reason(st: dict) -> str | None:
    cfg = st["config"]
    accepted, reviewed = pass_stats(st)
    if reviewed >= cfg["floor_after_reviews"] and accepted / reviewed < cfg["min_pass_rate"]:
        return (f"quality: {accepted} of {reviewed} reviewed pictures passed "
                f"({accepted / reviewed:.0%}), floor {cfg['min_pass_rate']:.0%}")
    return None


# --- 3. Jobs and reviews -------------------------------------------------------------------------


def submit_job(batch: SpotBatch, st: dict, label: str, orders: list[dict[str, str]], pause: bool = False):
    """Submit one Job once. Returns (job_id, stop_reason)."""
    if label in st["jobs"]:
        return st["jobs"][label], None
    if not (batch.folder / f"{label}-job.json").exists():
        reason = limit_reason(batch, st)
        if reason:
            return None, reason
    if pause:
        job_id = submit_pausing_worker(batch, label, orders, pause_after=PAUSE_AFTER)
    else:
        job_id = batch.submit(label, orders)
    st["jobs"][label] = job_id
    st["groups"][label] = [o["id"] for o in orders]
    if not st.get("first_created_at"):
        st["first_created_at"] = job_info(job_id)["metadata"]["created_at"]
    save_state(batch, st)
    return job_id, None


def present_ids(batch: SpotBatch, label: str) -> set[str]:
    return {key.split("/")[-2] for key in picture_keys(batch, label)}


async def review_many(batch, label, job_id, orders, judge) -> list[dict]:
    gate = asyncio.Semaphore(4)

    async def one(order):
        async with gate:
            return await review_picture(batch, label, job_id, order, judge, brief=brief(order))

    return await asyncio.gather(*(one(o) for o in orders))


def review_group(batch, st, label, orders, judge) -> None:
    """Review up to review_per_group new pictures of one Job and keep the verdicts."""
    todo = [o for o in orders if o["id"] not in st["reviews"]][: st["config"]["review_per_group"]]
    if not todo:
        return
    results = asyncio.run(review_many(batch, label, st["jobs"][label], todo, judge))
    for r in results:
        st["reviews"][r["id"]] = {
            "label": label,
            "verdict": r["verdict"],
            "tokens_in": r.get("tokens_in", 0),
            "tokens_out": r.get("tokens_out", 0),
            "reasons": r.get("reasons"),
        }
    save_state(batch, st)
    accepted, reviewed = pass_stats(st)
    counts = {v: sum(r["verdict"] == v for r in results) for v in sorted({r["verdict"] for r in results})}
    print(f"{label}: reviewed {len(results)} {counts} | all so far {accepted}/{reviewed} passed", flush=True)


def run_group(batch, st, label, group, judge) -> str | None:
    """Run a group, give missing orders one replacement Job, review. Returns a stop reason or None."""
    todo = group
    for name in (label, f"{label}-retry"):
        job_id, reason = submit_job(batch, st, name, todo)
        if reason:
            return reason
        state = wait_for_jobs({name: job_id})[name]
        st["states"][name] = state
        present = present_ids(batch, name)
        got = [o for o in todo if o["id"] in present]
        st["groups"][name] = [o["id"] for o in got]
        save_state(batch, st)
        review_group(batch, st, name, got, judge)
        reason = floor_reason(st)
        if reason:
            return reason
        todo = [o for o in todo if o["id"] not in present]
        if not todo:
            return None
        print(f"{name} ended {state} with {len(todo)} orders missing: {[o['id'] for o in todo]}", flush=True)
    return f"{len(todo)} orders in {label} are still missing after one replacement Job"


def cmd_pilot(args: argparse.Namespace) -> None:
    batch, st, orders = setup(args)
    judge = make_judge()
    asyncio.run(check_judge_account())
    group = orders[:GROUP_SIZE]
    label = "g01-first"
    job_id, reason = submit_job(batch, st, label, group, pause=True)
    if reason:
        raise SystemExit(f"Not started: {reason}")
    print(f"Job {job_id}. The worker saves {PAUSE_AFTER} pictures, then waits to be cancelled.")
    wait_for_pictures(batch, job_id, label, PAUSE_AFTER)
    cancel_and_wait(job_id, label)
    before = first_snapshot(batch, label)
    st["groups"][label] = sorted(before)
    st["states"][label] = job_info(job_id)["status"]["state"]
    save_state(batch, st)
    print(f"Saved before the interruption: {sorted(before)}")
    saved = [o for o in group if o["id"] in before]
    review_group(batch, st, label, saved, judge)
    for oid in sorted(before):
        r = st["reviews"].get(oid)
        print(f"  {oid}: {r['verdict'] if r else 'not reviewed'}")
    print("\nNext: python hw3.py go")


def cmd_go(args: argparse.Namespace) -> None:
    batch, st, orders = setup(args)
    judge = make_judge()
    asyncio.run(check_judge_account())
    before = first_snapshot(batch, "g01-first")
    if "g01-first" not in st["jobs"]:
        raise SystemExit("Run `python hw3.py pilot` first.")
    groups = split_kids(orders, GROUP_SIZE)
    remaining = [o for o in groups[0] if o["id"] not in before]
    plan = [("g01-resume", remaining)] + [(f"g{i:02d}", g) for i, g in enumerate(groups[1:], start=2)]
    print(f"{len(before)} pictures survived group 1; the replacement Job gets the other {len(remaining)}.")
    for label, group in plan:
        reason = run_group(batch, st, label, group, judge)
        if reason:
            st["outcome"] = f"Stopped by a limit. {reason}"
            save_state(batch, st)
            print(f"\nSTOP: {reason}")
            break
    finalize(batch, st, orders)


# --- 4. summary ----------------------------------------------------------------------------------


def peak_parallel(windows: list[tuple[datetime, datetime]]) -> int:
    events = sorted([(s, 1) for s, _ in windows] + [(e, -1) for _, e in windows], key=lambda x: (x[0], x[1]))
    peak = running = 0
    for _, step in events:
        running += step
        peak = max(peak, running)
    return peak


def finalize(batch: SpotBatch, st: dict, orders: list[dict[str, str]]) -> dict:
    cfg = st["config"]
    windows, rows = [], []
    for label, job_id in st["jobs"].items():
        start, end, state = job_window(batch, label, job_id)
        windows.append((start, end))
        rows.append({"label": label, "job_id": job_id, "state": state, "seconds": round((end - start).total_seconds(), 1)})
    gpu = sum(r["seconds"] for r in rows) / 3600 * cfg["spot_usd_per_hour"]
    judge = judge_usd(st)
    st.setdefault("ended_at", now().isoformat())
    first = min(start for start, _ in windows)
    wall_min = (datetime.fromisoformat(st["ended_at"]) - first).total_seconds() / 60

    # Proof of resume for group 1.
    before = first_snapshot(batch, "g01-first")
    after = fingerprints(batch, "g01-first")
    resume_labels = [lab for lab in st["jobs"] if lab.startswith("g01-resume")]
    drawn: set[str] = set()
    note = None
    for lab in resume_labels:
        try:
            drawn |= drawn_order_ids(batch, lab)
        except RuntimeError:
            drawn |= present_ids(batch, lab)
            note = "a resume Job has no metrics_batch.json, drawn IDs were read from its pictures"
    redrawn = sorted(drawn & set(before))
    expected = set()
    for lab in resume_labels:
        expected |= set(st["groups"].get(lab, []))
    resume_ok = {
        "originals_unchanged": after == before,
        "resume_drew_only_missing_orders": drawn == expected,
    }

    assigned = {oid for ids in st["groups"].values() for oid in ids}
    invalid = {oid for oid, r in st["reviews"].items() if r["verdict"] in NOT_COMPLETE}
    accepted, reviewed = pass_stats(st)
    completed = len(assigned - invalid)
    verdicts: dict[str, int] = {}
    for r in st["reviews"].values():
        verdicts[r["verdict"]] = verdicts.get(r["verdict"], 0) + 1
    outcome = st.get("outcome") or (
        f"All {len(orders)} orders drawn in {len(rows)} Jobs; no limit was breached "
        f"({accepted} of {reviewed} reviewed pictures passed)."
    )
    summary = {
        "records": len(orders),
        "completed_records": completed,
        "outcome": outcome,
        "job_ids": list(st["jobs"].values()),
        "peak_parallel_jobs": peak_parallel(windows),
        "actual_wall_min": round(wall_min, 1),
        "total_cost_usd": round(gpu + judge, 4),
        "accepted_illustrations": accepted,
        "reviewed_illustrations": reviewed,
        "completed_before_interruption": sorted(before),
        "generated_on_resume": sorted(drawn),
        "regenerated_count": len(redrawn),
        "details": {
            "idea": "birthday storybook scene per child, one gift per picture",
            "worker": "Module 1 worker, --step text --step illustration, Sana on gpu-h100-sxm, Spot",
            "judge_model": "google/gemma-3-27b-it",
            "limits_chosen_before_launch": {
                k: cfg[k] for k in ("budget_usd", "deadline_min", "min_pass_rate", "floor_after_reviews")
            },
            "review_per_group": cfg["review_per_group"],
            "spot_usd_per_hour_assumed": cfg["spot_usd_per_hour"],
            "gpu_usd": round(gpu, 4),
            "judge_usd": round(judge, 6),
            "pass_rate": round(accepted / reviewed, 3) if reviewed else None,
            "verdicts": verdicts,
            "jobs": rows,
            "resume_checks": resume_ok,
            "note": note,
        },
    }
    text = json.dumps(summary, indent=2)
    (batch.folder / "summary.json").write_text(text)
    batch.s3.put_object(Bucket=batch.bucket, Key=f"{batch.prefix}/summary.json",
                        Body=text.encode(), ContentType="application/json")
    save_state(batch, st)
    print(f"\nWrote {batch.folder / 'summary.json'}")
    print("\n=== Homework 3 answers ===")
    print(f"Q1 minutes elapsed (first submission to end of run): {summary['actual_wall_min']}")
    print(f"Q2 peak parallel Spot Jobs: {summary['peak_parallel_jobs']}")
    print(f"Q3 estimated cost incl. recovery and reviews (USD): {summary['total_cost_usd']}")
    print(f"Q4 previously saved pictures drawn again: {summary['regenerated_count']}")
    print(f"completed {completed}/{len(orders)}, accepted {accepted} of {reviewed} reviewed")
    print("resume checks:", resume_ok)
    return summary


def cmd_report(args: argparse.Namespace) -> None:
    batch, st, orders = setup(args)
    finalize(batch, st, orders)


def cmd_status(args: argparse.Namespace) -> None:
    batch, st, _ = setup(args)
    for label, job_id in st["jobs"].items():
        start, end, state = job_window(batch, label, job_id)
        print(f"{label:14} {state:10} {(end - start).total_seconds() / 60:5.1f} min  {job_id}")
    accepted, reviewed = pass_stats(st)
    print(f"pictures assigned: {len({o for ids in st['groups'].values() for o in ids})}, "
          f"reviewed {reviewed}, passed {accepted}")
    print(f"spend so far: GPU ${gpu_usd(batch, st):.3f} + judge ${judge_usd(st):.4f}")
    print("limits:", {k: st['config'][k] for k in ('budget_usd', 'deadline_min', 'min_pass_rate')})
    if st.get("outcome"):
        print("outcome:", st["outcome"])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, fn in (("prepare", cmd_prepare), ("pilot", cmd_pilot), ("go", cmd_go),
                     ("status", cmd_status), ("report", cmd_report)):
        p = sub.add_parser(name)
        p.set_defaults(fn=fn)
        if name in {"pilot", "go", "report", "status"}:
            p.add_argument("--spot-rate", type=float, default=None, help="USD per GPU hour for the estimate")
            p.add_argument("--review-per-group", type=int, default=None, help="pictures to review per Job")
    args = parser.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
