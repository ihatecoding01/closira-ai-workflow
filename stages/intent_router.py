"""
stages/intent_router.py — Closira AI Workflow
Stage 0: Pre-stage intent classifier.
Runs on every customer message to determine routing and display intent badge.

Output contract:
  {"intent": "<category>", "confidence": 0.0–1.0}
"""

from __future__ import annotations

from utils.groq_client import GroqClient

# All valid intent categories
INTENT_CATEGORIES = [
    "pricing_inquiry",
    "booking_inquiry",
    "complaint",
    "out_of_scope",
    "lead_qualification",
    "general_question",
    "medical_question",
]

SYSTEM_PROMPT = """\
You are an intent classifier for an SMB customer support system.

Classify the customer message into EXACTLY one of these categories:
- pricing_inquiry      : customer asking about prices, costs, fees
- booking_inquiry      : customer wants to book, schedule, or reserve
- complaint            : customer expressing dissatisfaction, anger, or filing a complaint
- out_of_scope         : customer asking about something the business clearly does not offer
- lead_qualification   : customer expressing broad interest in services, wants to learn more
- general_question     : any other question (hours, location, team, policies, etc.)
- medical_question     : customer asking a clinical or medical question

Respond ONLY with a JSON object. No explanation. No preamble. JSON only.

Response format:
{"intent": "<category>", "confidence": <0.0–1.0>}
"""


class IntentRouter:
    """Classifies customer message intent using a tight Groq prompt."""

    def __init__(self, client: GroqClient) -> None:
        self._client = client

    def classify(self, message: str, sop: dict) -> dict:
        """
        Classify intent of a customer message.

        Parameters
        ----------
        message : raw customer message
        sop     : loaded SOP dict (used for business context)

        Returns
        -------
        {"intent": str, "confidence": float}
        """
        business = sop.get("business_name", "a business")

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"Business context: {business}\n\n"
                    f"Customer message: {message}"
                ),
            },
        ]

        try:
            result = self._client.chat(messages, max_tokens=80, json_mode=True)
        except Exception:
            # Fail open — return a safe default
            return {"intent": "general_question", "confidence": 0.5}

        # Validate and sanitise output
        intent = result.get("intent", "general_question")
        if intent not in INTENT_CATEGORIES:
            intent = "general_question"

        confidence = float(result.get("confidence", 0.8))
        confidence = max(0.0, min(1.0, confidence))

        return {"intent": intent, "confidence": confidence}
