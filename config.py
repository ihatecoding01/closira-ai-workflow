"""
config.py — Closira AI Workflow
Centralised configuration. All tunable parameters live here.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ── Groq API ──────────────────────────────────────────────────────────────────
GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
MODEL: str = "llama-3.3-70b-versatile"
MAX_TOKENS: int = 1200
TEMPERATURE: float = 0.3

# ── Escalation ────────────────────────────────────────────────────────────────
ESCALATION_CONFIDENCE_THRESHOLD: float = 0.70
MAX_UNANSWERED_BEFORE_ESCALATION: int = 2

# ── Conversation flow ─────────────────────────────────────────────────────────
FAQ_EXCHANGES_BEFORE_LEAD_QUAL: int = 2   # after N FAQ turns, enter lead qual

# ── Directories ───────────────────────────────────────────────────────────────
LOG_DIR: str = "logs"
SOP_DIR: str = "sops"

# ── UI ────────────────────────────────────────────────────────────────────────
TYPING_DELAY: float = 0.016   # seconds per character in typing effect
TYPING_ENABLED: bool = True   # set False to skip animation in tests
