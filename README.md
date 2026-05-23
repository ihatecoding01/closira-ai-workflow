# Closira AI — Customer Support Workflow

An AI-powered customer support CLI for SMBs. Implements a 4-stage agentic workflow using the [Groq API](https://console.groq.com) and a Rich terminal UI.

---

## Features

| Feature | Detail |
|---|---|
| **4-stage AI workflow** | Intent Router → FAQ → Lead Qualification → Escalation → Summary |
| **Intent detection** | Classifies every message before routing |
| **Multi-SOP support** | Load any of 3 business SOPs at startup |
| **Rich terminal UI** | Colour-coded, animated, panel-based CLI |
| **Typing effect** | Simulated AI typing for realism |
| **Confidence meter** | Per-response confidence % + escalation risk |
| **Conversation timeline** | Visual end-of-session stage tracker |
| **Auto session logging** | JSON log saved per session in `logs/` |
| **SOP gap tracker** | Recurring unanswered questions tracked across sessions |
| **Escalation logger** | All escalation events logged with timestamps |
| **Demo mode** | Auto-plays a scripted scenario (`--demo`) |
| **Replay mode** | Replay any saved session log (`--replay`) |

---

## Setup

### 1. Clone and enter the project

```bash
git clone https://github.com/YOUR_USERNAME/closira-ai-workflow
cd closira-ai-workflow
```

### 2. Create a virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure your API key

```bash
cp .env.example .env
```

Open `.env` and add your Groq API key:
```
GROQ_API_KEY=gsk_your_key_here
```

Get a **free** Groq API key at [console.groq.com](https://console.groq.com).

---

## Run

```bash
# Interactive mode (choose a business, type freely)
python main.py

# Demo mode — auto-plays a scripted happy-path scenario
python main.py --demo

# Replay a saved session log
python main.py --replay logs/session_001.json
```

---

## Available SOPs

| File | Business |
|---|---|
| `sops/bloom_aesthetics.json` | Bloom Aesthetics Clinic (London) |
| `sops/restaurant.json` | Bella Cucina Restaurant (Manchester) |
| `sops/saas_startup.json` | NovaSuite SaaS Startup |

---

## Project Structure

```
closira-ai-workflow/
├── main.py                    # Orchestrator
├── config.py                  # Settings & thresholds
├── requirements.txt
├── .env.example
├── prompt_design.md           # Prompt engineering documentation
│
├── sops/                      # Business SOP data files
├── stages/                    # One module per workflow stage
├── ui/                        # Rich terminal UI components
├── utils/                     # Shared utilities
├── logs/                      # Auto-created session logs
└── test_transcripts/          # 5 test scenario transcripts
```

---

## Dependencies

- [`groq`](https://pypi.org/project/groq/) — Groq Python SDK
- [`rich`](https://github.com/Textualize/rich) ≥ 13.7.0 — Terminal UI
- [`python-dotenv`](https://pypi.org/project/python-dotenv/) ≥ 1.0.0 — Env file loading

---

## Known Trade-offs

See `prompt_design.md` for full reasoning. Key limitations:

- **No persistent memory** — each session is stateless; no CRM integration
- **Self-reported confidence** — model-provided, not externally validated  
- **SOPs must fit context window** — large SOPs would require RAG
- **No real WhatsApp/email integration** — CLI prototype only
- **Typing effect is cosmetic** — not real token streaming

---

*Built for Closira AI Engineering Internship Assessment*
