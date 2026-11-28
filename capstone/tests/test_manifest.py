import pytest
from studio.manifest import Manifest
from studio.steps import STEPS


def test_killed_run_resumes_without_redoing_finished_steps(tmp_path):
    path = tmp_path / "manifest.json"
    calls: dict[str, int] = {}

    def make_step(name, fail=False):
        def fn():
            calls[name] = calls.get(name, 0) + 1
            if fail:
                raise KeyboardInterrupt("simulated kill")
            return {"key": f"{name}.out"}

        return fn

    # First run dies at the fourth step.
    first = Manifest(path, "rec-1")
    with pytest.raises(KeyboardInterrupt):
        for i, step in enumerate(STEPS):
            first.run_step(step, make_step(step, fail=(i == 3)))

    # Second run, fresh process: reload from disk and run everything.
    second = Manifest(path, "rec-1")
    for step in STEPS:
        second.run_step(step, make_step(step))

    report = second.resume_report()
    assert report["skipped"] == list(STEPS[:3])
    assert report["ran"] == list(STEPS[3:])
    # Finished steps ran exactly once across both runs.
    assert all(calls[s] == 1 for s in STEPS[:3])
    # The step that was killed ran twice (once failing, once succeeding).
    assert calls[STEPS[3]] == 2


def test_failed_step_is_not_checkpointed(tmp_path):
    manifest = Manifest(tmp_path / "m.json", "rec-2")

    def boom():
        raise RuntimeError("gpu job failed")

    with pytest.raises(RuntimeError):
        manifest.run_step("narrate", boom)
    assert not manifest.is_done("narrate")


def test_outputs_roundtrip(tmp_path):
    path = tmp_path / "m.json"
    Manifest(path, "rec-3").run_step("script", lambda: {"key": "a/script.txt"})
    reloaded = Manifest(path, "rec-3")
    assert reloaded.outputs("script") == {"key": "a/script.txt"}


def test_manifest_of_another_record_is_refused(tmp_path):
    path = tmp_path / "m.json"
    Manifest(path, "rec-4").run_step("script", dict)
    with pytest.raises(ValueError):
        Manifest(path, "rec-5")
