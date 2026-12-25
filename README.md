# FixTrace — A Local-First Maintenance Request Builder

FixTrace turns a renter's rough maintenance note into a reviewable repair
request. A local AI model extracts the reported facts, links each fact to a
quote from the original note, and the user confirms everything before a
fixed template generates an editable message. Nothing unconfirmed enters
the message, and no data leaves the device.

## How it works

1. **Paste a note** — or load one of the synthetic examples.
2. **Local model extraction** — Qwen2.5-1.5B, running locally through
   Ollama, classifies the issue and extracts facts and missing details.
   It only organises what the note says; it never invents facts.
3. **Quote verification** — Python checks every extracted quote against
   the original note as an exact substring. A quote that is not found is
   marked "needs verification" and cannot enter the draft until the user
   fixes and confirms it.
4. **User confirmation** — the user edits the facts, ticks the ones to
   keep, and a deterministic template builds a polite repair message.
5. **Save & export** — the confirmed record is saved as local JSON and
   the message can be downloaded as Markdown.

The model never writes legal conclusions and never decides who is
responsible for a repair.

## Installation

Requires Python 3.11+ and [Ollama](https://ollama.com) 0.5.x.

```bash
# 1. Install Ollama, then pull the local model (about 1 GB)
ollama pull qwen2.5:1.5b

# 2. Start the Ollama server (in a separate terminal)
ollama serve

# 3. Install the app dependencies
pip install -r requirements.txt

# 4. Run the app
streamlit run app.py
```

Then open the URL Streamlit prints (usually http://localhost:8501).

## Project structure

```text
fixtrace/
├── app.py                  # Streamlit single-page app
├── requirements.txt
├── README.md
├── LICENSE
├── .gitignore
├── src/
│   ├── schemas.py          # Pydantic models for structured extraction
│   ├── llm.py              # Local Ollama call + JSON parsing
│   ├── grounding.py        # Quote-vs-note substring verification
│   ├── prompts.py          # Extraction prompt (no invented facts)
│   ├── storage.py          # Local JSON save / load / clear
│   └── export.py           # Fixed-template Markdown message builder
├── data/
│   ├── examples.json       # Synthetic demo notes (no real renter data)
│   └── records.json        # Locally saved records (git-ignored)
└── assets/
    ├── screenshots/
    └── demo.mp4
```

## Demo data

All demo notes in `data/examples.json` are synthetic and labelled as such.
No real renter information is included in this repository.

## Tech stack

- Python 3.11+ / Streamlit 1.41.1 (single-page app)
- Ollama 0.5.x + `qwen2.5:1.5b` (local inference, no cloud, no paid API)
- Pydantic 2.10.6 (structured output validation)
- Requests 2.32.3 (local Ollama HTTP API)
- Python standard library for file storage

## License

MIT — see `LICENSE`.
