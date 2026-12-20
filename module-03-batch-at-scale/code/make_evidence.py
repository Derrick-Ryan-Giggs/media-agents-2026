"""Build the small evidence set for GitHub from the local Homework 3 run. No network, no cost.

Writes (next to code/):
    docs/contact-sheet.jpg        all pictures, green border = PASS, red = RETRY
    docs/samples/*.png            three full-size pictures
    results/summary.json          the homework summary
    results/before-resume.json    fingerprints of the pictures saved before the interruption
    results/hw3-state.json        Jobs, verdicts and the judge's reasons
    results/judge-findings.md     pass rate per Job and sample reasons for RETRY
"""

import json
import shutil
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
MODULE = HERE.parent
DOCS = MODULE / "docs"
RESULTS = MODULE / "results"
COLORS = {"PASS": (46, 139, 87), "RETRY": (192, 57, 43)}
OTHER = (128, 128, 128)
TILE, BORDER, COLUMNS = 96, 4, 12


def run_folder() -> Path:
    found = sorted(HERE.glob("runs/*/*/hw3-run1"))
    if not found:
        raise SystemExit("No hw3-run1 folder under code/runs/. Run this on the laptop that ran the Jobs.")
    return found[0]


def order_key(oid: str) -> int:
    return int("".join(ch for ch in oid if ch.isdigit()) or 0)


def picture(run: Path, review: dict, oid: str) -> Path:
    return run / "reviews" / review["label"] / oid / "illustration.png"


def contact_sheet(run: Path, reviews: dict) -> Path:
    ids = sorted(reviews, key=order_key)
    cell_w, cell_h = TILE + 2 * BORDER, TILE + 2 * BORDER + 12
    rows = -(-len(ids) // COLUMNS)
    top = 24
    sheet = Image.new("RGB", (COLUMNS * cell_w, top + rows * cell_h), "white")
    draw = ImageDraw.Draw(sheet)
    passed = sum(reviews[i]["verdict"] == "PASS" for i in ids)
    draw.text((6, 6), f"Homework 3: {len(ids)} reviewed pictures, {passed} PASS (green), "
                      f"{len(ids) - passed} not PASS (red)", fill="black")
    for n, oid in enumerate(ids):
        x, y = (n % COLUMNS) * cell_w, top + (n // COLUMNS) * cell_h
        color = COLORS.get(reviews[oid]["verdict"], OTHER)
        draw.rectangle([x, y, x + cell_w - 1, y + TILE + 2 * BORDER - 1], fill=color)
        path = picture(run, reviews[oid], oid)
        if path.exists():
            with Image.open(path) as image:
                tile = image.convert("RGB").resize((TILE, TILE))
            sheet.paste(tile, (x + BORDER, y + BORDER))
        draw.text((x + BORDER, y + TILE + 2 * BORDER - 1), oid, fill="black")
    DOCS.mkdir(parents=True, exist_ok=True)
    out = DOCS / "contact-sheet.jpg"
    sheet.save(out, quality=72, optimize=True)
    return out


def samples(run: Path, reviews: dict, before: dict) -> list[Path]:
    ids = sorted(reviews, key=order_key)
    first_saved = next((i for i in sorted(before, key=order_key) if i in reviews), None)
    retry = next((i for i in ids if reviews[i]["verdict"] == "RETRY"), None)
    passed = next((i for i in reversed(ids) if reviews[i]["verdict"] == "PASS"), None)
    folder = DOCS / "samples"
    folder.mkdir(parents=True, exist_ok=True)
    out = []
    for tag, oid in (("saved-before-interruption", first_saved), ("judge-RETRY", retry), ("judge-PASS", passed)):
        source = picture(run, reviews[oid], oid) if oid else None
        if source and source.exists():
            target = folder / f"{oid}-{tag}.png"
            shutil.copyfile(source, target)
            out.append(target)
    return out


def findings(reviews: dict) -> str:
    by_job = defaultdict(Counter)
    for r in reviews.values():
        by_job[r["label"]][r["verdict"]] += 1
    lines = ["# Judge findings, Homework 3", "",
             "| Job | reviewed | PASS | RETRY | other |", "|---|---|---|---|---|"]
    for label in sorted(by_job):
        c = by_job[label]
        total = sum(c.values())
        lines.append(f"| {label} | {total} | {c['PASS']} | {c['RETRY']} | {total - c['PASS'] - c['RETRY']} |")
    total = Counter(r["verdict"] for r in reviews.values())
    n = sum(total.values())
    lines += ["", f"Overall: {total['PASS']} of {n} passed ({total['PASS'] / n:.0%}).", "",
              "## Sample reasons the judge gave for RETRY", ""]
    shown = 0
    for oid in sorted(reviews, key=order_key):
        r = reviews[oid]
        if r["verdict"] == "RETRY" and r.get("reasons"):
            lines.append(f"- {oid}: " + "; ".join(str(x) for x in r["reasons"][:2]))
            shown += 1
        if shown == 12:
            break
    return "\n".join(lines) + "\n"


def main() -> None:
    run = run_folder()
    state = json.loads((run / "hw3-state.json").read_text())
    reviews = state["reviews"]
    before = json.loads((run / "before-resume.json").read_text()) if (run / "before-resume.json").exists() else {}
    RESULTS.mkdir(parents=True, exist_ok=True)
    for name in ("summary.json", "hw3-state.json", "before-resume.json"):
        if (run / name).exists():
            shutil.copyfile(run / name, RESULTS / name)
    (RESULTS / "judge-findings.md").write_text(findings(reviews))
    files = [contact_sheet(run, reviews), *samples(run, reviews, before)]
    files += sorted(RESULTS.glob("*"))
    print("Evidence files:")
    for path in files:
        print(f"  {path.relative_to(MODULE)}  {path.stat().st_size / 1024:.0f} KB")
    print(f"  total {sum(p.stat().st_size for p in files) / 1024 / 1024:.1f} MB")


if __name__ == "__main__":
    main()
