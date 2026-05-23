"""
stages/faq_answering.py — Closira AI Workflow
Stage 1: SOP-grounded FAQ responses.
The SOP is injected verbatim. The model may ONLY answer from it.

Output contract:
  {
    "answer": str,
    "confidence": float (0.0–1.0),
    "escalate": bool,
    "escalation_reason": str | null,
    "sop_gap": str | null
  }
"""

from __future__ import annotations

from utils.groq_client import GroqClient
from utils.sop_loader import sop_to_text

SYSTEM_PROMPT_TEMPLATE = """\
You are Aria, a friendly and professional customer support assistant for {business_name}.

You communicate on behalf of this business and must follow its Standard Operating Procedure (SOP) exactly.

--- SOP START ---
{sop_content}
--- SOP END ---

STRICT RULES:
1. You may ONLY state facts that appear in the SOP above. If a question cannot be answered \
from the SOP, say so explicitly — do NOT guess, infer, or estimate.
2. If you are uncertain whether your answer is correct, set "confidence" below 0.70 and explain why.
3. You NEVER negotiate prices, make medical recommendations, or make promises not in the SOP.
4. You speak warmly, simply, and professionally — as a well-trained front-desk receptionist would.
5. You always respond in JSON using the exact schema provided. No prose outside the JSON.
6. If the customer uses aggressive language, expresses a complaint, or asks a medical or clinical \
question, set "escalate": true immediately and explain in "escalation_reason".
7. Keep answers concise — 2–3 sentences. SMB customers often message via WhatsApp.

Your goal is to help customers quickly, accurately, and safely. When in doubt, escalate.

Response schema (JSON only, no extra keys):
{{
  "answer": "<your response to the customer>",
  "confidence": <float 0.0–1.0>,
  "escalate": <true|false>,
  "escalation_reason": "<reason string or null>",
  "sop_gap": "<what the SOP doesn't cover, or null>"
}}
"""

# Fallback response when the API call fails entirely
_FALLBACK = {
    "answer": (
        "I'm sorry, I'm having a little trouble right now. "
        "Let me connect you with a member of our team who can help directly."
    ),
    "confidence": 0.0,
    "escalate": True,
    "escalation_reason": "API failure — cannot generate a grounded answer",
    "sop_gap": None,
}


class FAQAnswering:
    """Answers customer questions strictly from the loaded SOP."""

    def __init__(self, client: GroqClient) -> None:
        self._client = client

    def answer(self, message: str, state: dict) -> dict:
        """
        Generate an SOP-grounded FAQ answer.

        Parameters
        ----------
        message : current customer message
        state   : full session state dict

        Returns
        -------
        Output contract dict (see module docstring)
        """
        sop = state["sop"]
        sop_text = sop_to_text(sop)
        system_prompt = SYSTEM_PROMPT_TEMPLATE.format(
            business_name=sop.get("business_name", "the business"),
            sop_content=sop_text,
        )

        # Build message list including conversation history for context
        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(state.get("conversation_history", []))

        # Append current user message (avoid duplicating if already in history)
        if not messages or messages[-1].get("content") != message:
            messages.append({"role": "user", "content": message})

        try:
            result = self._client.chat(messages, json_mode=True)
        except Exception as exc:
            fallback = dict(_FALLBACK)
            fallback["escalation_reason"] = str(exc)
            return fallback

        return self._sanitise(result)

    # ── Helpers ───────────────────────────────────────────────────────────────

    @staticmethod
    def _sanitise(raw: dict) -> dict:
        """Ensure all required keys exist with sensible defaults."""
        answer = str(raw.get("answer", "I'm not sure — let me check with the team."))
        confidence = float(raw.get("confidence", 0.8))
        confidence = max(0.0, min(1.0, confidence))
        escalate = bool(raw.get("escalate", False))
        escalation_reason = raw.get("escalation_reason") or None
        sop_gap = raw.get("sop_gap") or None

        return {
            "answer": answer,
            "confidence": confidence,
            "escalate": escalate,
            "escalation_reason": escalation_reason,
            "sop_gap": sop_gap,
        }
