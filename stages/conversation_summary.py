"""
stages/conversation_summary.py — Closira AI Workflow
Stage 4: Generates a structured end-of-session summary.
Called after the conversation loop exits, regardless of how it ended.

Output contract:
  {
    "session_id": str,
    "customer_intent": str,
    "stages_completed": list[str],
    "lead_data": dict,
    "sop_gaps_identified": list[str],
    "escalation_triggered": bool,
    "recommended_next_action": str,
    "sentiment_arc": str,
    "notes": str
  }
"""

from __future__ import annotations

from utils.groq_client import GroqClient
from utils.sop_loader import sop_to_text

SYSTEM_PROMPT = """\
You are a business analytics assistant. Your job is to generate a concise, structured \
session summary for a customer support conversation.

You will receive:
- Session metadata (session ID, business, stages completed, escalation status)
- Lead qualification data collected
- SOP gaps identified
- The full conversation history

Generate a JSON summary following the exact schema below. Be specific and actionable.

Schema:
{
  "customer_intent": "<one-sentence description of what the customer wanted>",
  "sentiment_arc": "<e.g. neutral → positive, or nervous → reassured>",
  "recommended_next_action": "<specific next step for the business team>",
  "qualification_score": "<high|medium|low — based on lead data>",
  "notes": "<2-3 sentences of key observations for the team>"
}

JSON only. No text outside the JSON.
"""


class ConversationSummary:
    """Generates structured end-of-session summaries from conversation state."""

    def __init__(self, client: GroqClient) -> None:
        self._client = client

    def generate(self, state: dict) -> dict:
        """
        Generate a structured session summary.

        Parameters
        ----------
        state : full session state dict

        Returns
        -------
        Summary dict merged with session metadata
        """
        context = self._build_context(state)

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": context},
        ]

        try:
            ai_summary = self._client.chat(messages, max_tokens=600, json_mode=True)
        except Exception:
            ai_summary = {
                "customer_intent": state.get("intent", "unknown"),
                "sentiment_arc": "unknown",
                "recommended_next_action": "Follow up with customer",
                "qualification_score": "unknown",
                "notes": "Summary generation failed — review conversation log manually.",
            }

        # Merge AI output with session metadata
        return {
            "session_id": state["session_id"],
            "customer_intent": ai_summary.get("customer_intent", "unknown"),
            "stages_completed": state.get("stages_completed", []),
            "lead_data": state.get("lead_data", {}),
            "sop_gaps_identified": state.get("sop_gaps", []),
            "escalation_triggered": state.get("escalation_triggered", False),
            "recommended_next_action": ai_summary.get("recommended_next_action", ""),
            "sentiment_arc": ai_summary.get("sentiment_arc", "unknown"),
            "qualification_score": ai_summary.get("qualification_score", "unknown"),
            "notes": ai_summary.get("notes", ""),
        }

    # ── Helpers ───────────────────────────────────────────────────────────────

    @staticmethod
    def _build_context(state: dict) -> str:
        """Build a text block summarising the session for the AI."""
        lines = [
            f"Session ID: {state['session_id']}",
            f"Business: {state['business']}",
            f"Stages completed: {', '.join(state.get('stages_completed', []))}",
            f"Escalation triggered: {state.get('escalation_triggered', False)}",
        ]

        if state.get("escalation_reason"):
            lines.append(f"Escalation reason: {state['escalation_reason']}")

        lead = state.get("lead_data", {})
        if any(v for v in lead.values() if v not in (None, False, 0)):
            lines.append(f"Lead data: {lead}")

        sop_gaps = state.get("sop_gaps", [])
        if sop_gaps:
            lines.append(f"SOP gaps identified: {sop_gaps}")

        lines.append("\n--- Conversation History ---")
        for msg in state.get("conversation_history", []):
            role = "Customer" if msg["role"] == "user" else "Aria"
            lines.append(f"{role}: {msg['content']}")

        return "\n".join(lines)
