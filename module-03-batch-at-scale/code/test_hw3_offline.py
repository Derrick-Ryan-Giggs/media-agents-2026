"""Offline simulation of hw3.py: fake Jobs, bucket, clock and judge. No network, no cost."""

import asyncio
import json
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hw3  # noqa: E402

REAL_MAKE_JUDGE = hw3.make_judge
REAL_JUDGE_MODEL = hw3.judge_model

T0 = datetime(2026, 12, 19, 15, 0, tzinfo=timezone.utc)


class World:
    def __init__(self, verdict=lambda oid: "PASS", fail_label=None, overrides=None):
        self.clock = T0
        self.jobs: dict[str, dict] = {}
        self.pics: dict[str, list[str]] = {}
        self.folder = Path(tempfile.mkdtemp())
        self.verdict = verdict
        self.fail_label = fail_label
        self.snapshot = None
        self.overrides = overrides or {}
        self.reviews_called = 0


def install(w: World):
    class S3:
        def put_object(self, **kw):
            (w.folder / "bucket-summary.json").write_bytes(kw["Body"])

    class FakeBatch:
        def __init__(self, bucket, run_id):
            self.bucket, self.run_id = bucket, run_id
            self.prefix = f"runs/03/{run_id}"
            self.folder = w.folder
            self.s3 = S3()

        def _make(self, label, children, pictures, state):
            (self.folder / f"{label}-job.json").write_text(json.dumps({"job_id": f"job-{label}"}))
            created = w.clock
            w.jobs[f"job-{label}"] = {"label": label, "created": created, "state": state, "finished": None}
            w.pics[label] = [c["id"] for c in children][:pictures]
            return f"job-{label}"

        def submit(self, label, children):
            fails = w.fail_label == label and not any(l.endswith("-retry") for l in w.pics)
            n = 10 if fails else len(children)
            job = self._make(label, children, n, "FAILED" if fails else "COMPLETED")
            j = w.jobs[job]
            j["finished"] = j["created"] + timedelta(seconds=420)
            w.clock += timedelta(seconds=450)
            return job

    def submit_pausing(batch, label, children, pause_after):
        job = batch._make(label, children, pause_after, "RUNNING")
        w.clock += timedelta(seconds=500)
        return job

    def cancel(job_id, label):
        j = w.jobs[job_id]
        j["state"], j["finished"] = "CANCELLED", j["created"] + timedelta(seconds=450)
        return "CANCELLED"

    def first_snapshot(batch, label="first"):
        if w.snapshot is None:
            w.snapshot = {i: {"sha256": f"sha-{i}", "key": i, "last_modified": "x"} for i in w.pics[label]}
        return w.snapshot

    def fingerprints(batch, label):
        return {i: {"sha256": f"sha-{i}", "key": i, "last_modified": "x"} for i in w.pics.get(label, [])}

    def drawn(batch, label):
        if w.overrides.get("redraw") and label == "g01-resume":
            return set(w.pics[label]) | {"k01"}
        return set(w.pics[label])

    def picture_keys(batch, label):
        for i in w.pics.get(label, []):
            yield f"{batch.prefix}/{label}/cards/{i}/illustration.png"

    def job_info(job_id):
        j = w.jobs[job_id]
        status = {"state": j["state"]}
        if j["finished"]:
            status["finished_at"] = j["finished"].isoformat()
        return {"metadata": {"id": job_id, "created_at": j["created"].isoformat()}, "status": status}

    def wait_for_jobs(jobs, interval=15):
        return {label: w.jobs[job]["state"] for label, job in jobs.items()}

    async def review(batch, label, job_id, order, judge, *, brief=None):
        w.reviews_called += 1
        assert "Must show: a child or teenager using this gift" in brief
        return {"id": order["id"], "name": order["name"], "verdict": w.verdict(order["id"]),
                "tokens_in": 1000, "tokens_out": 200}

    async def ok():
        return None

    hw3.SpotBatch = FakeBatch
    hw3.submit_pausing_worker = submit_pausing
    hw3.cancel_and_wait = cancel
    hw3.wait_for_pictures = lambda *a, **k: None
    hw3.first_snapshot = first_snapshot
    hw3.fingerprints = fingerprints
    hw3.drawn_order_ids = drawn
    hw3.picture_keys = picture_keys
    hw3.job_info = job_info
    hw3.wait_for_jobs = wait_for_jobs
    hw3.review_picture = review
    hw3.make_judge = lambda: object()
    hw3.check_judge_account = ok
    hw3.now = lambda: w.clock


class A:
    spot_rate = None
    review_per_group = None


def run(w, **cfg):
    install(w)
    a = A()
    hw3.cmd_pilot(a)
    batch, st, orders = hw3.setup(a)
    st["config"].update(cfg)
    hw3.save_state(batch, st)
    hw3.cmd_go(a)
    return json.loads((w.folder / "summary.json").read_text()), w


def test_happy_path():
    s, w = run(World(fail_label="g03"))
    assert s["records"] == 200 and s["completed_records"] == 200, s["completed_records"]
    assert s["regenerated_count"] == 0
    assert len(s["completed_before_interruption"]) == 5 and len(s["generated_on_resume"]) == 20
    assert set(s["completed_before_interruption"]).isdisjoint(s["generated_on_resume"])
    assert s["peak_parallel_jobs"] == 1
    labels = [r["label"] for r in s["details"]["jobs"]]
    assert labels == ["g01-first", "g01-resume", "g02", "g03", "g03-retry", "g04", "g05", "g06", "g07", "g08"], labels
    assert s["reviewed_illustrations"] == 200 and s["accepted_illustrations"] == 200
    gpu_s = sum(r["seconds"] for r in s["details"]["jobs"])
    assert abs(s["details"]["gpu_usd"] - gpu_s / 3600 * 2.07) < 1e-3
    assert abs(s["details"]["judge_usd"] - (200 * 1000 * 0.1 + 200 * 200 * 0.3) / 1e6) < 1e-6
    assert s["details"]["resume_checks"] == {"originals_unchanged": True, "resume_drew_only_missing_orders": True}
    assert "no limit was breached" in s["outcome"]
    print("happy path ok:", s["actual_wall_min"], "min, $", s["total_cost_usd"], "jobs", len(labels))


def test_idempotent_rerun():
    s, w = run(World())
    n_jobs, n_reviews = len(w.jobs), w.reviews_called
    hw3.cmd_go(A())
    assert len(w.jobs) == n_jobs and w.reviews_called == n_reviews
    print("rerun ok: no new Jobs, no new reviews")


def test_redraw_detected():
    s, w = run(World(overrides={"redraw": True}))
    assert s["regenerated_count"] == 1, s["regenerated_count"]
    print("redraw detected ok")


def test_floor_stops():
    s, w = run(World(verdict=lambda oid: "RETRY"))
    assert "quality" in s["outcome"] and s["completed_records"] == 50, (s["outcome"], s["completed_records"])
    print("floor ok:", s["outcome"], "| completed", s["completed_records"])


def test_budget_stops():
    s, w = run(World(), budget_usd=0.60)
    assert "budget" in s["outcome"] and s["completed_records"] < 200
    print("budget ok:", s["outcome"], "| completed", s["completed_records"])


def test_deadline_stops():
    s, w = run(World(), deadline_min=20)
    assert "deadline" in s["outcome"] and s["completed_records"] < 200
    print("deadline ok:", s["outcome"], "| completed", s["completed_records"])


def test_sampling():
    s, w = run(World(), review_per_group=10)
    assert s["reviewed_illustrations"] < 200 and s["completed_records"] == 200
    print("sampling ok: reviewed", s["reviewed_illustrations"], "completed", s["completed_records"])


def test_judge_request_is_one_user_message():
    """The real make_judge(), aimed at a fake server: only one user message may be sent."""
    import io

    import httpx
    from openai import AsyncOpenAI
    from PIL import Image
    from pydantic_ai import BinaryContent
    from pydantic_ai.models.openai import OpenAIChatModel
    from pydantic_ai.providers.openai import OpenAIProvider

    seen = []

    def handler(request):
        seen.append(json.loads(request.content))
        reply = {"id": "x", "object": "chat.completion", "created": 0, "model": "m",
                 "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant",
                              "content": json.dumps({"verdict": "PASS", "problems": [], "fix": ""})}}],
                 "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}}
        return httpx.Response(200, json=reply)

    client = AsyncOpenAI(api_key="x", base_url="https://fake/v1/",
                         http_client=httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    hw3.judge_model = lambda: OpenAIChatModel("google/gemma-3-27b-it", provider=OpenAIProvider(openai_client=client))
    try:
        judge = REAL_MAKE_JUDGE()
        buf = io.BytesIO()
        Image.new("RGB", (8, 8), "red").save(buf, "PNG")
        order = hw3.make_order(0, {"id": "k01", "name": "Emma", "age": "7", "wishlist": "a telescope"})
        result = asyncio.run(judge.run([hw3.brief(order), BinaryContent(data=buf.getvalue(), media_type="image/png")]))
    finally:
        hw3.judge_model = REAL_JUDGE_MODEL
    body = seen[0]
    assert [m["role"] for m in body["messages"]] == ["user"], body["messages"]
    text = body["messages"][0]["content"][0]["text"]
    assert hw3.INSTRUCTIONS in text and "Must show: a child or teenager using this gift: a telescope" in text
    assert result.output.verdict == "PASS"
    print("judge request ok: one user message, instructions inside it")


def test_peak():
    a = T0
    assert hw3.peak_parallel([(a, a + timedelta(1)), (a + timedelta(0.5), a + timedelta(2))]) == 2
    assert hw3.peak_parallel([(a, a + timedelta(1)), (a + timedelta(1), a + timedelta(2))]) == 1
    print("peak ok")


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("ALL OFFLINE TESTS PASSED")
