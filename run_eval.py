"""Run the 25 test questions: before (4 passages) and after (6 passages).

    python run_eval.py --server-memory-mb 3500
    python run_eval.py --summarize      # after you fill the your_correct / your_made_up columns

Writes eval/results_before.csv, eval/results_after.csv and eval/summary.md.
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

from assistant import NOT_FOUND, Index, answer, load_env

ROOT = Path(__file__).resolve().parent
EVAL = ROOT / "eval"
RUNS = {"before": 4, "after": 6}  # the one change: passages given to the model
FIELDS = ["no", "type", "question", "expected", "source", "answer", "retrieved_pages", "seconds",
          "from_memory", "auto_correct", "auto_made_up", "your_correct", "your_made_up"]


def grade(q: dict, result: dict) -> tuple[str, str]:
    """A first pass only. Keyword matching is lenient, so check every row yourself."""
    text = result["answer"].lower()
    if q["type"] == "not in document":
        declined = NOT_FOUND in text and not result["from_memory"]
        return ("Y" if declined else "N"), ("N" if declined else "Y")
    keywords = [k.strip().lower() for k in q["keywords"].split("|")]
    correct = not result["from_memory"] and any(k in text for k in keywords)
    return ("Y" if correct else "N"), ("Y" if result["from_memory"] else "N")


def run(memory_mb: str) -> None:
    with open(EVAL / "questions.csv", encoding="utf-8-sig", newline="") as fh:
        questions = list(csv.DictReader(fh))
    index = Index()
    for name, passages in RUNS.items():
        rows = []
        for q in questions:
            result = answer(index, q["question"], passages=passages)
            correct, made_up = grade(q, result)
            rows.append({
                "no": q["no"], "type": q["type"], "question": q["question"], "expected": q["expected"],
                "source": q["source"], "answer": result["answer"],
                "retrieved_pages": "; ".join(str(s["page"]) for s in result["sources"]),
                "seconds": result["seconds"], "from_memory": "Y" if result["from_memory"] else "N",
                "auto_correct": correct, "auto_made_up": made_up, "your_correct": "", "your_made_up": "",
            })
            print(f"{name} {q['no']:>2}/25  {result['seconds']:>6}s  {q['question']}", flush=True)
        with open(EVAL / f"results_{name}.csv", "w", encoding="utf-8-sig", newline="") as fh:
            writer = csv.DictWriter(fh, FIELDS)
            writer.writeheader()
            writer.writerows(rows)
    summarize(memory_mb)


def summarize(memory_mb: str) -> None:
    table = {}
    for name in RUNS:
        with open(EVAL / f"results_{name}.csv", encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
        correct = sum((r["your_correct"] or r["auto_correct"]).upper() == "Y" for r in rows)
        made_up = sum((r["your_made_up"] or r["auto_made_up"]).upper() == "Y" for r in rows)
        checked = sum(bool(r["your_correct"]) for r in rows)
        table[name] = {
            "Accuracy": f"{correct}/{len(rows)} ({100 * correct / len(rows):.0f}%)",
            "Made something up": f"{made_up}/{len(rows)}",
            "Average response time": f"{sum(float(r['seconds']) for r in rows) / len(rows):.1f} s",
            "Rows checked by hand": f"{checked}/{len(rows)}",
        }
    lines = ["# Results", "", "| Measure | Before (4 passages) | After (6 passages) |", "|---|---|---|"]
    lines += [f"| {k} | {table['before'][k]} | {table['after'][k]} |" for k in table["before"]]
    memory = f"{memory_mb} MB" if memory_mb else "not recorded"
    lines += ["", f"Model server memory: {memory}.", "",
              "Rows not checked by hand use keyword matching, which is lenient."]
    (EVAL / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--summarize", action="store_true", help="recompute the table without calling the model")
    parser.add_argument("--server-memory-mb", default="", help="memory of the llama-server process")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    load_env()
    summarize(args.server_memory_mb) if args.summarize else run(args.server_memory_mb)
