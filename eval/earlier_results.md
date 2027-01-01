# Before and after: fine-tuning (earlier work)

One change: the old LoRA adapter replaced by a retrained one (v2). Same base model and same test questions.

**This is not the single-document test in this repo.** It used a multi-book library, meaning-based plus keyword search with a re-ranker, and 156 English questions (136 answerable, 20 unanswerable). Scores were computed automatically.

| Measure | Old adapter | New adapter (v2) |
|---|---|---|
| Keyword match | 86.8% | 94.1% |
| Citation verified | 0.7% | 80.2% |
| Correctly declined unanswerable | 65% | 85% |
| Hindi: correctly declined (9 questions) | 33% | 67% |

For reference, the untrained base model scored 5.9% on citation verified and 100% on declining.

Keyword match is lenient: it counts an answer as right if an expected word appears.
