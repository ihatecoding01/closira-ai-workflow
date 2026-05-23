"""
utils/session_logger.py — Closira AI Workflow
Auto-saves session state to logs/session_XXX.json.
Also maintains a shared sop_gaps.json for cross-session gap tracking.
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

import config


class SessionLogger:
    """Handles all persistent session logging."""

    def __init__(self, initial_state: dict) -> None:
        self._session_id = initial_state["session_id"]
        os.makedirs(config.LOG_DIR, exist_ok=True)

    # ── Public ────────────────────────────────────────────────────────────────

    def save(self, state: dict) -> str:
        """
        Serialise session state and write to logs/session_XXX.json.

        Returns the absolute path to the saved file.
        """
        payload = self._build_payload(state)
        path = Path(config.LOG_DIR) / f"{self._session_id}.json"

        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)

        # Update cross-session SOP gap tracker
        if state.get("sop_gaps"):
            self._update_sop_gaps(state["business"], state["sop_gaps"])

        return str(path.resolve())

    # ── Helpers ───────────────────────────────────────────────────────────────

    @staticmethod
    def _build_payload(state: dict) -> dict:
        """Convert raw session state dict into the final log format."""
        start = state.get("timestamp_start", "")
        end = state.get("timestamp_end") or datetime.now(timezone.utc).isoformat()

        duration = 0.0
        try:
            from datetime import datetime as dt
            t0 = dt.fromisoformat(start.replace("Z", "+00:00"))
            t1 = dt.fromisoformat(end.replace("Z", "+00:00"))
            duration = round((t1 - t0).total_seconds() / 60, 2)
        except Exception:
            pass

        summary = state.get("session_summary") or {}

        return {
            "session_id": state["session_id"],
            "business": state["business"],
            "timestamp_start": start,
            "timestamp_end": end,
            "duration_minutes": duration,
            "intent_detected": state.get("intent"),
            "stages_completed": state.get("stages_completed", []),
            "escalation_triggered": state.get("escalation_triggered", False),
            "escalation_reason": state.get("escalation_reason"),
            "escalation_triggers": state.get("escalation_triggers", []),
            "lead_data": state.get("lead_data", {}),
            "sop_gaps": state.get("sop_gaps", []),
            "sentiment_arc": " → ".join(state.get("sentiment_arc", [])) or "unknown",
            "conversation_summary": {
                "customer_intent": summary.get("customer_intent", state.get("intent", "unknown")),
                "recommended_next_action": summary.get("recommended_next_action", ""),
                "notes": summary.get("notes", ""),
            },
            "chat_history": state.get("conversation_history", []),
        }

    def _update_sop_gaps(self, business: str, gaps: list[str]) -> None:
        """Merge new SOP gaps into the shared sop_gaps.json tracker."""
        gap_file = Path(config.LOG_DIR) / "sop_gaps.json"

        # Load existing data
        if gap_file.exists():
            try:
                with open(gap_file, encoding="utf-8") as f:
                    data: dict = json.load(f)
            except (json.JSONDecodeError, OSError):
                data = {}
        else:
            data = {}

        # Normalise business key
        key = business.lower().replace(" ", "_")
        if key not in data:
            data[key] = []

        # Merge gaps (increment frequency if already present)
        existing = {g["gap"]: i for i, g in enumerate(data[key])}
        for gap in gaps:
            if gap in existing:
                data[key][existing[gap]]["frequency"] += 1
            else:
                data[key].append({"gap": gap, "frequency": 1})

        with open(gap_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
