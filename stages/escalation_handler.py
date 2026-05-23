"""
stages/escalation_handler.py — Closira AI Workflow
Stage 3: Multi-signal escalation detection, logging, and human handoff.

Escalation triggers (6 signals):
  1. complaint / anger  — detected via intent router
  2. medical_question   — flagged by intent router or FAQ stage
  3. pricing_negotiation — detected by intent router
  4. unanswered x2      — session state counter
  5. low confidence     — confidence < ESCALATION_CONFIDENCE_THRESHOLD
  6. explicit request   — keyword match ("speak to human", "agent", etc.)

The handler:
  - Updates session state with escalation details
  - Writes a timestamped escalation log entry to logs/escalations.json
  - Returns the customer-facing handoff message
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

import config

# Customer-facing handoff message — written carefully to sound human, not robotic
HANDOFF_MESSAGE = (
    "I completely understand, and I want to make sure you get the right support. "
    "I'm going to connect you with one of our team members who can help you directly. "
    "You'll hear from us very shortly — thank you for your patience."
)

# Keywords that trigger explicit escalation request detection
HUMAN_REQUEST_KEYWORDS = {
    "speak to human", "talk to human", "real person", "agent please",
    "human agent", "speak to someone", "talk to someone", "manager",
    "supervisor", "escalate", "not a bot", "speak to a person",
    "human support", "live agent", "actual person",
}


class EscalationHandler:
    """
    Detects escalation triggers, logs them, and produces the handoff message.
    Does NOT make any API calls — purely rule-based for speed and reliability.
    """

    def __init__(self) -> None:
        os.makedirs(config.LOG_DIR, exist_ok=True)

    # ── Public ────────────────────────────────────────────────────────────────

    def handle(
        self,
        state: dict,
        trigger: str,
        customer_message: str,
        confidence: float,
        reason: str,
    ) -> str:
        """
        Mark the session as escalated, log it, and return the handoff message.

        Parameters
        ----------
        state            : full session state dict (mutated in place)
        trigger          : escalation trigger name (e.g. "complaint")
        customer_message : the message that triggered escalation
        confidence       : AI confidence at the moment of escalation
        reason           : human-readable explanation of why we escalated

        Returns
        -------
        Customer-facing handoff message string
        """
        state["escalation_triggered"] = True
        state["escalation_reason"] = reason

        trigger_entry = {
            "trigger": trigger,
            "reason": reason,
            "customer_message": customer_message,
            "confidence": confidence,
            "stage": state.get("current_stage", "unknown"),
        }
        state.setdefault("escalation_triggers", []).append(trigger_entry)

        # Write to shared escalation log
        self._write_escalation_log(state, trigger_entry)

        return HANDOFF_MESSAGE

    def check_explicit_request(self, message: str) -> bool:
        """Return True if the message contains an explicit human agent request."""
        lower = message.lower()
        return any(kw in lower for kw in HUMAN_REQUEST_KEYWORDS)

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _write_escalation_log(self, state: dict, trigger_entry: dict) -> None:
        """Append this escalation to logs/escalations.json."""
        log_path = Path(config.LOG_DIR) / "escalations.json"

        # Load existing log
        if log_path.exists():
            try:
                with open(log_path, encoding="utf-8") as f:
                    log: list = json.load(f)
            except (json.JSONDecodeError, OSError):
                log = []
        else:
            log = []

        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "session_id": state["session_id"],
            "business": state["business"],
            "trigger": trigger_entry["trigger"],
            "reason": trigger_entry["reason"],
            "customer_message": trigger_entry["customer_message"],
            "ai_confidence": trigger_entry["confidence"],
            "stage_at_escalation": trigger_entry["stage"],
            "lead_data_collected": state.get("lead_data", {}),
        }
        log.append(entry)

        with open(log_path, "w", encoding="utf-8") as f:
            json.dump(log, f, indent=2, ensure_ascii=False)
