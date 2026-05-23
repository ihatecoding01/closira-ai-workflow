"""
stages/lead_qualification.py — Closira AI Workflow
Stage 2: Structured lead qualification Q&A.
Proactively asks 3 questions and collects structured prospect data.

State tracked in session_state["lead_data"]:
  customer_type     : "individual" | "gift" | "business"
  experience_level  : "first-time" | "returning"
  service_interest  : str (specific service name)
  questions_asked   : int
  qualification_complete : bool

Output contract for process_answer():
  {
    "message": str,          # next question or closing message
    "customer_type": str | None,
    "experience_level": str | None,
    "service_interest": str | None,
    "qualification_complete": bool,
    "qualification_score": str | None,
    "recommended_action": str | None
  }
"""

from __future__ import annotations

from utils.groq_client import GroqClient
from utils.sop_loader import sop_to_text

# The three qualification questions (SMB-adapted, friendly tone)
QUESTIONS = [
    "Are you looking for treatments for yourself, or enquiring on behalf of someone else?",
    "Have you had any aesthetic treatments before, or would this be your first time?",
    "Is there a specific service you're most interested in — for example Botox, fillers, or a consultation?",
]

SYSTEM_PROMPT_TEMPLATE = """\
You are Aria, a warm and professional assistant for {business_name}.

You are in the lead qualification stage. Your job is to extract structured information \
from the customer's response and determine the next action.

Business SOP context:
{sop_content}

You will receive:
1. The qualification question that was just asked
2. The customer's response

Your task:
- Extract the relevant data field from the customer's answer.
- Generate the next question if there are more to ask, OR a warm closing message if done.
- The closing message should acknowledge their interest and suggest booking a free consultation.

Data fields to extract (use null if not determinable from this message):
- customer_type: "individual" | "gift" | "business" | null
- experience_level: "first-time" | "returning" | null  
- service_interest: (name of specific service they mentioned, or null)

questions_asked so far: {questions_asked}
total_questions: 3

If questions_asked < 3, provide the next question in "message".
If questions_asked == 3, generate a warm, personalised closing message in "message" \
and set qualification_complete to true.

The closing message should:
- Reference what they said (e.g. their service interest)
- Suggest booking a free consultation
- Sound natural and warm, not scripted

Respond in JSON only. No text outside the JSON.

Schema:
{{
  "message": "<next question or closing message>",
  "customer_type": "<value or null>",
  "experience_level": "<value or null>",
  "service_interest": "<value or null>",
  "qualification_complete": <true|false>,
  "qualification_score": "<high|medium|low or null>",
  "recommended_action": "<string or null>"
}}
"""


class LeadQualification:
    """Collects structured lead data through a natural 3-question conversation."""

    def __init__(self, client: GroqClient) -> None:
        self._client = client

    def get_first_question(self, state: dict) -> str:
        """Return the first qualification question (no API call needed)."""
        business = state["sop"].get("business_name", "us")
        return (
            f"I'd love to make sure we find the perfect option for you. "
            f"Do you mind if I ask a couple of quick questions?\n\n"
            f"{QUESTIONS[0]}"
        )

    def process_answer(self, customer_answer: str, state: dict) -> dict:
        """
        Process customer's answer to the current question and return next step.

        Parameters
        ----------
        customer_answer : what the customer just said
        state           : full session state

        Returns
        -------
        Output contract dict (see module docstring)
        """
        lead_data = state.get("lead_data", {})
        questions_asked = lead_data.get("questions_asked", 1)
        sop = state["sop"]
        sop_text = sop_to_text(sop)

        # Determine which question was just answered
        answered_index = questions_asked - 1  # 0-based
        current_question = QUESTIONS[answered_index] if answered_index < len(QUESTIONS) else ""

        system_prompt = SYSTEM_PROMPT_TEMPLATE.format(
            business_name=sop.get("business_name", "the business"),
            sop_content=sop_text,
            questions_asked=questions_asked,
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": (
                    f"Question asked: {current_question}\n"
                    f"Customer's answer: {customer_answer}"
                ),
            },
        ]

        try:
            result = self._client.chat(messages, json_mode=True)
        except Exception:
            # Graceful fallback: ask next question manually
            result = self._manual_fallback(questions_asked, lead_data)

        # Increment questions asked counter
        new_questions_asked = questions_asked + 1
        result["_next_questions_asked"] = new_questions_asked

        return self._sanitise(result)

    # ── Helpers ───────────────────────────────────────────────────────────────

    @staticmethod
    def _manual_fallback(questions_asked: int, lead_data: dict) -> dict:
        """Return hard-coded next question if API fails."""
        if questions_asked < 3:
            next_q = QUESTIONS[questions_asked]
            return {
                "message": next_q,
                "customer_type": None,
                "experience_level": None,
                "service_interest": None,
                "qualification_complete": False,
                "qualification_score": None,
                "recommended_action": None,
            }
        return {
            "message": (
                "Thank you for sharing that with me! "
                "I'd love to book you in for a free 30-minute consultation — "
                "no commitment needed. Shall I send you our booking link?"
            ),
            "customer_type": None,
            "experience_level": None,
            "service_interest": None,
            "qualification_complete": True,
            "qualification_score": "medium",
            "recommended_action": "Send consultation booking link",
        }

    @staticmethod
    def _sanitise(raw: dict) -> dict:
        """Ensure output contract keys are present."""
        return {
            "message": str(raw.get("message", "Thank you for that.")),
            "customer_type": raw.get("customer_type") or None,
            "experience_level": raw.get("experience_level") or None,
            "service_interest": raw.get("service_interest") or None,
            "qualification_complete": bool(raw.get("qualification_complete", False)),
            "qualification_score": raw.get("qualification_score") or None,
            "recommended_action": raw.get("recommended_action") or None,
            "_next_questions_asked": raw.get("_next_questions_asked", 2),
        }
