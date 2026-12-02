"""The latest full test run, read straight from results/, so the numbers on the
website always match a real results file (never typed in by hand).

Only full runs count: a run is "full" when it answered every question in
test_set.csv (runs made with --limit, like quick 2-question checks, are skipped).
"""

import csv
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).parent
RESULTS = ROOT / "results"
TEST_SET = ROOT / "test_set.csv"


def latest_result():
    """{"correct", "total", "made_up", "declined", "date", "file"} for the newest full run, or None."""
    with TEST_SET.open(newline="") as f:
        full = sum(1 for _ in csv.DictReader(f))
    for path in sorted(RESULTS.glob("eval_*.txt"), reverse=True):
        text = path.read_text()
        accuracy = re.search(r"Accuracy:\s+(\d+)/(\d+)", text)
        if not accuracy or int(accuracy.group(2)) != full:
            continue
        made_up = re.search(r"Hallucination rate:\s+(\d+)/", text)
        declined = re.search(r"not_covered\s+(\d+)/(\d+) correct", text)
        day = date.fromisoformat(re.search(r"eval_(\d{4}-\d{2}-\d{2})", path.name).group(1))
        return {
            "correct": int(accuracy.group(1)), "total": int(accuracy.group(2)),
            "made_up": int(made_up.group(1)) if made_up else None,
            "declined": f"{declined.group(1)} / {declined.group(2)}" if declined else None,
            "date": day.strftime("%b %-d, %Y"), "file": path.stem,
        }
    return None


if __name__ == "__main__":
    print(latest_result())
