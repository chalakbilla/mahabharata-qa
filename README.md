# Mahabharata Q&A with cited passages

Ask a question about one document, get an answer, and see the passage and page it came from.

- **Document:** *The Mahabharata*, Kisari Mohan Ganguli's English translation (1883–1896, public domain), 2,328 pages, split into 9,508 passages.
- **Search:** keyword search (BM25), written in plain Python.
- **Model:** my own LoRA fine-tune of Qwen3-4B, served by llama.cpp.
- **Dependencies:** Python 3.10 or newer. Nothing to `pip install`.

## Where this differs from the brief

| Brief | This project |
|---|---|
| Model under 4 billion parameters | Qwen3-4B is about 4 billion, so it does not meet this |
| Runs locally, no cloud model | My model runs on my own AWS EC2 instance |

I chose to use the model I fine-tuned myself. The code talks to any llama.cpp server, so it can also run against a local one.

## Run it

**1. Search only (no model, under a minute)**

    python assistant.py --search-only "Who narrated the Mahabharata to King Janamejaya?"

**2. With answers**

Copy `.env.example` to `.env` and set `LLM_URL` to a llama.cpp server. To use my instance, ask me for the address and key. To use your own:

    llama-server -m your-model.gguf --port 8080

Then:

    python assistant.py "How was Dronacharya misled into laying down his weapons?"

A different model will give different answers from mine.

**3. The 25-question test**

    python run_eval.py --server-memory-mb <MB>

It runs every question twice, with 4 and then 6 passages, and writes `eval/summary.md`. To get the server's memory on Linux: `ps -o rss= -C llama-server` (result is in KB).

Check each row in `eval/results_*.csv`, fill `your_correct` and `your_made_up` with Y or N, then run `python run_eval.py --summarize`.

## If the document does not have the answer

The assistant then answers from the model's general knowledge and says so at the top of the reply. The test counts these as "answered from memory".

## What is here

| Path | Contents |
|---|---|
| `assistant.py` | Search, prompt and model call |
| `run_eval.py` | Test runner and scoring |
| `eval/questions.csv` | 25 questions: 10 easy, 10 hard, 5 not in the document |
| `eval/failures.md` | Three worst failures and fixes |
| `eval/earlier_results.md` | Before and after from my earlier fine-tuning work |
| `universities/` | 25 private universities, scored, with method |
| `pitch/script.md` | 3-minute pitch |
| `docs/one_page_note.md` | Tools, time and week-one plan |
