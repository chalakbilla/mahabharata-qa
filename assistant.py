"""Question answering over one document (the Mahabharata, Ganguli translation).

Search is keyword search (BM25) in plain Python. Answers come from a fine-tuned
Qwen3-4B served by a llama.cpp server (any OpenAI-compatible server works).

    python assistant.py "Who was the charioteer of Arjuna?"
    python assistant.py --search-only "..."     # no model needed, shows passages
    python assistant.py                          # interactive
"""

from __future__ import annotations

import argparse
import gzip
import json
import math
import os
import re
import sys
import time
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# The instruction and passage layout the fine-tuned model was trained with.
SYSTEM_PROMPT = (
    "Answer only from the CONTEXT. Cite sources as [Work, Section, Chapter] with a short verbatim quoted span. "
    'If the answer is not in the context, say "Not found in the provided texts." For medical or Ayurvedic topics, '
    "present traditional textual knowledge only and never give personal medical advice or dosage prescriptions. "
    "Reply in the same language as the question."
)
GENERAL_PROMPT = (
    "You are a scholar of Ayurveda, Hindu scriptures and Vedic mantras. No reference text was found for this question, "
    "so answer briefly from general knowledge in the same language as the question. "
    "If you are not sure, or the question assumes something that never happened, say so plainly instead of guessing. "
    "Never give personal medical advice or dosages."
)
NOT_FOUND = "not found in the provided texts"
NOTE = "Note: this was not found in the document. It is the model's general knowledge and may be wrong."

STOP = set(
    "a an the of in on to for and or is are was were be what who whom which how why when where did do does with "
    "about from by his her their its it that this these those as at into me tell give explain describe please".split()
)


def load_env() -> None:
    path = ROOT / ".env"
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        key, sep, value = line.strip().partition("=")
        if sep and not key.startswith("#"):
            os.environ.setdefault(key.strip(), value.strip().strip('"'))


def tokenize(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in STOP]


class Index:
    def __init__(self, path: Path = ROOT / "data" / "passages.jsonl.gz") -> None:
        with gzip.open(path, "rt", encoding="utf-8") as fh:
            self.passages = [json.loads(line) for line in fh]
        self.postings: dict[str, list[tuple[int, int]]] = defaultdict(list)
        self.lengths = []
        for i, p in enumerate(self.passages):
            counts = Counter(tokenize(p["text"]))
            self.lengths.append(sum(counts.values()))
            for term, tf in counts.items():
                self.postings[term].append((i, tf))
        self.average = sum(self.lengths) / len(self.lengths)

    def search(self, query: str, top_k: int) -> list[dict]:
        n = len(self.passages)
        scores: dict[int, float] = defaultdict(float)
        for term in set(tokenize(query)):
            docs = self.postings.get(term, [])
            if not docs or len(docs) > 0.25 * n:  # too common to tell passages apart
                continue
            idf = math.log(1 + (n - len(docs) + 0.5) / (len(docs) + 0.5))
            for i, tf in docs:
                scores[i] += idf * tf * 2.2 / (tf + 1.2 * (0.25 + 0.75 * self.lengths[i] / self.average))
        best = sorted(scores, key=lambda i: (-scores[i], i))[:top_k]
        return [self.passages[i] for i in best]


def window(text: str, query: str, size: int) -> str:
    """The stretch of a passage that mentions the most question words."""
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= size:
        return text
    low, terms = text.lower(), set(tokenize(query))
    starts = [0] + [m.end() for m in re.finditer(r"[.!?][\"')]?\s", text)]
    usable = [s for s in starts if s <= len(text) - size // 2]
    start = max(usable, key=lambda s: (sum(t in low[s : s + size] for t in terms), -s))
    return text[start : start + size]


def generate(system: str, user: str) -> str:
    url = os.environ.get("LLM_URL", "http://localhost:8080").rstrip("/") + "/v1/chat/completions"
    payload = {
        "model": os.environ.get("LLM_MODEL_NAME", "vedic-ayurveda-qwen3-4b"),
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "max_tokens": 300,
        "temperature": 0.05,
        "repeat_penalty": 1.08,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    headers = {"Content-Type": "application/json"}
    if os.environ.get("LLM_API_KEY"):
        headers["Authorization"] = f"Bearer {os.environ['LLM_API_KEY']}"
    request = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=headers)
    with urllib.request.urlopen(request, timeout=300) as response:
        reply = json.loads(response.read())["choices"][0]["message"]["content"]
    return re.sub(r"<think>.*?</think>", "", reply, flags=re.S).strip()


def answer(index: Index, question: str, passages: int = 4, chars: int = 900) -> dict:
    started = time.perf_counter()
    found = index.search(question, passages)
    blocks, sources = [], []
    for n, p in enumerate(found, start=1):
        text = window(p["text"], question, chars)
        blocks.append(f"[{n}] (Mahabharata, {p['section']}, ch. {p['chapter']}, p. {p['page']}): {text}")
        sources.append({"section": p["section"], "chapter": p["chapter"], "page": p["page"], "passage": text})
    from_memory = not blocks
    if blocks:
        reply = generate(SYSTEM_PROMPT, "CONTEXT:\n" + "\n\n".join(blocks) + f"\n\nQUESTION: {question}")
        from_memory = NOT_FOUND in reply.lower()
    if from_memory:
        reply = f"{NOTE}\n\n{generate(GENERAL_PROMPT, question)}"
        sources = []
    return {"answer": reply, "sources": sources, "from_memory": from_memory,
            "seconds": round(time.perf_counter() - started, 1)}


def show_sources(sources: list[dict]) -> None:
    for n, s in enumerate(sources, start=1):
        print(f"\n[{n}] {s['section']}, chapter {s['chapter']}, page {s['page']}\n    {s['passage'][:400]}...")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("question", nargs="?")
    parser.add_argument("--search-only", action="store_true")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    load_env()
    index = Index()
    while True:
        question = args.question or input("\nQuestion (blank to quit): ").strip()
        if not question:
            return
        if args.search_only:
            found = index.search(question, 4)
            show_sources([{**p, "passage": window(p["text"], question, 900)} for p in found])
        else:
            result = answer(index, question)
            print(f"\n{result['answer']}\n\n({result['seconds']} s)")
            show_sources(result["sources"])
        if args.question:
            return


if __name__ == "__main__":
    main()
