"""
main.py — Closira AI Workflow
Orchestrator: business selector → conversation loop → session teardown.
Supports --demo (auto-play) and --replay (session log playback) flags.
"""

from __future__ import annotations

import os
import sys

# ── Ensure UTF-8 output on Windows before any Rich imports ────────────────────
# Re-exec with PYTHONUTF8=1 if the env var is not already set.
if os.environ.get("PYTHONUTF8") != "1":
    import subprocess
    env = {**os.environ, "PYTHONUTF8": "1"}
    result = subprocess.run([sys.executable] + sys.argv, env=env)
    sys.exit(result.returncode)

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone

# ── Make sure project root is on the path ────────────────────────────────────
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import config
from utils.sop_loader import list_sops, load_sop
from utils.session_logger import SessionLogger
from utils.groq_client import GroqClient
from stages.intent_router import IntentRouter
from stages.faq_answering import FAQAnswering
from stages.lead_qualification import LeadQualification
from stages.escalation_handler import EscalationHandler
from stages.conversation_summary import ConversationSummary
from ui.display import Display
from ui.typing_effect import type_response
from ui.timeline import Timeline
from ui.confidence_meter import ConfidenceMeter

# ── Demo message sequences ────────────────────────────────────────────────────
# Happy-path: covers FAQ → Lead Qual → Summary
DEMO_MESSAGES = [
    "Hi! I'm interested in your aesthetic treatments. What does Botox cost?",
    "Great — and what about dermal fillers?",
    # After 2 FAQ exchanges, system transitions to lead qual
    "Just for myself, yes.",
    "I've never had any treatments before — this would be my first time.",
    "I'm most interested in Botox to start with.",
    "bye",
]

# ── Helpers ───────────────────────────────────────────────────────────────────

EXIT_COMMANDS = {"exit", "bye", "quit", "done", "goodbye", "q"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="closira",
        description="Closira AI — Customer Support Workflow",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Auto-play a scripted demo (happy path through all stages)",
    )
    parser.add_argument(
        "--replay",
        metavar="LOG_FILE",
        help="Replay a past session from a JSON log file",
    )
    return parser.parse_args()


def get_next_session_id() -> str:
    """Auto-increment session ID from existing log files."""
    os.makedirs(config.LOG_DIR, exist_ok=True)
    existing_nums: list[int] = []
    for fname in os.listdir(config.LOG_DIR):
        if fname.startswith("session_") and fname.endswith(".json"):
            try:
                existing_nums.append(int(fname[8:-5]))
            except ValueError:
                pass
    n = max(existing_nums) + 1 if existing_nums else 1
    return f"session_{n:03d}"


def build_initial_state(session_id: str, sop: dict) -> dict:
    return {
        "session_id": session_id,
        "business": sop.get("business_name", "Unknown Business"),
        "sop": sop,
        "current_stage": "faq",
        "stages_completed": ["intent_routing"],
        "conversation_history": [],
        "intent": None,
        "intent_confidence": None,
        "faq_count": 0,
        "lead_data": {
            "customer_type": None,
            "experience_level": None,
            "service_interest": None,
            "qualification_complete": False,
            "questions_asked": 1,       # will be set to 1 when first Q is asked
            "qualification_score": None,
        },
        "escalation_triggered": False,
        "escalation_reason": None,
        "escalation_triggers": [],
        "sop_gaps": [],
        "unanswered_count": 0,
        "sentiment_arc": [],
        "timestamp_start": datetime.now(timezone.utc).isoformat(),
        "timestamp_end": None,
        "session_summary": None,
    }


def select_business(display: Display, demo_mode: bool = False) -> dict:
    """Prompt the user to choose a business SOP, return the loaded SOP dict."""
    sop_files = list_sops()

    if demo_mode:
        sop = load_sop(sop_files[0])   # Default: first SOP (bloom_aesthetics)
        display.show_system(f"[dim][Demo mode][/dim] Loading: [cyan]{sop['business_name']}[/cyan]")
        return sop

    display.show_business_selector(sop_files)

    while True:
        try:
            raw = input(f"\n  → Enter choice (1–{len(sop_files)}): ").strip()
            idx = int(raw) - 1
            if 0 <= idx < len(sop_files):
                return load_sop(sop_files[idx])
            display.show_system("[yellow]Invalid choice — try again.[/yellow]")
        except (ValueError, KeyboardInterrupt):
            display.show_system("[yellow]Please enter a number.[/yellow]")


def run_replay(log_path: str, display: Display) -> None:
    """Replay a saved session log file."""
    display.show_header("CLOSIRA AI — Session Replay")

    try:
        with open(log_path, encoding="utf-8") as f:
            session = json.load(f)
    except FileNotFoundError:
        display.show_system(f"[red]File not found: {log_path}[/red]")
        return
    except json.JSONDecodeError as exc:
        display.show_system(f"[red]Invalid JSON log: {exc}[/red]")
        return

    display.show_system(
        f"Session: [cyan]{session.get('session_id')}[/cyan]  |  "
        f"Business: [cyan]{session.get('business')}[/cyan]"
    )
    display.show_divider()

    for msg in session.get("chat_history", []):
        role = msg.get("role", "")
        content = msg.get("content", "")
        if role == "user":
            display.show_customer_message(content)
        elif role == "assistant":
            display.show_aria_message(content)

    display.show_divider()

    if session.get("escalation_triggered"):
        display.show_escalation_notice(session.get("escalation_reason", "Escalation triggered"))

    # Re-render summary panel from log data
    state_stub = {
        "session_id": session.get("session_id", ""),
        "business": session.get("business", ""),
        "intent": session.get("intent_detected"),
        "intent_confidence": 0.9,
        "faq_count": 0,
        "lead_data": session.get("lead_data", {}),
        "sop_gaps": session.get("sop_gaps", []),
        "stages_completed": session.get("stages_completed", []),
        "escalation_triggered": session.get("escalation_triggered", False),
        "escalation_reason": session.get("escalation_reason"),
        "sentiment_arc": [],
        "session_summary": session.get("conversation_summary", {}),
    }
    display.show_session_summary(state_stub, log_path)


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    args = parse_args()
    display = Display()

    # ── Replay mode ───────────────────────────────────────────────────────────
    if args.replay:
        run_replay(args.replay, display)
        return

    # ── Banner ────────────────────────────────────────────────────────────────
    display.show_header()

    # ── API key check ─────────────────────────────────────────────────────────
    if not config.GROQ_API_KEY:
        display.show_system(
            "[bold red]Error:[/bold red] GROQ_API_KEY is not set.\n"
            "  1. Copy [bold].env.example[/bold] → [bold].env[/bold]\n"
            "  2. Add your key: [dim]GROQ_API_KEY=gsk_...[/dim]\n"
            "  Get a free key at [link=https://console.groq.com]console.groq.com[/link]"
        )
        sys.exit(1)

    # ── Business selection ────────────────────────────────────────────────────
    sop = select_business(display, demo_mode=args.demo)

    # ── Session init ──────────────────────────────────────────────────────────
    session_id = get_next_session_id()
    state = build_initial_state(session_id, sop)
    logger = SessionLogger(state)

    # ── Component init ────────────────────────────────────────────────────────
    groq_client  = GroqClient()
    intent_router = IntentRouter(groq_client)
    faq          = FAQAnswering(groq_client)
    lead_qual    = LeadQualification(groq_client)
    escalation   = EscalationHandler()
    summarizer   = ConversationSummary(groq_client)
    meter        = ConfidenceMeter()
    timeline     = Timeline()

    # ── Session header ────────────────────────────────────────────────────────
    display.show_session_info(sop, session_id)
    display.show_divider()
    display.show_system(
        "Type your message and press [bold]Enter[/bold].  "
        "Type [bold]exit[/bold] or [bold]bye[/bold] to end the session."
    )
    display.show_divider()

    demo_queue = list(DEMO_MESSAGES) if args.demo else []

    # ═══════════════════════════════════════════════════════════════════════════
    # Conversation loop
    # ═══════════════════════════════════════════════════════════════════════════
    while state["current_stage"] not in {"escalated", "done"}:

        # ── Get input ─────────────────────────────────────────────────────────
        if demo_queue:
            user_input = demo_queue.pop(0)
            display.show_customer_message(user_input, demo=True)
            time.sleep(0.4)
        else:
            try:
                user_input = input("\n  [YOU]  ").strip()
            except (KeyboardInterrupt, EOFError):
                user_input = "bye"

        if not user_input:
            continue

        if user_input.lower() in EXIT_COMMANDS:
            display.show_system("Ending session…")
            break

        # Add to history
        state["conversation_history"].append({"role": "user", "content": user_input})

        # ── Check explicit human request ──────────────────────────────────────
        if escalation.check_explicit_request(user_input):
            handoff = escalation.handle(
                state=state,
                trigger="explicit_human_request",
                customer_message=user_input,
                confidence=1.0,
                reason="Customer explicitly requested a human agent",
            )
            display.show_escalation_message(handoff)
            state["conversation_history"].append({"role": "assistant", "content": handoff})
            state["current_stage"] = "escalated"
            if "escalation" not in state["stages_completed"]:
                state["stages_completed"].append("escalation")
            break

        # ── Step 1: Intent classification ─────────────────────────────────────
        try:
            intent_result = intent_router.classify(user_input, sop)
        except Exception:
            intent_result = {"intent": "general_question", "confidence": 0.5}

        state["intent"] = intent_result["intent"]
        state["intent_confidence"] = intent_result["confidence"]
        display.show_intent_badge(state["intent"], state["intent_confidence"])

        # ── Check for complaint intent → immediate escalation ─────────────────
        if state["intent"] in {"complaint", "medical_question"}:
            reason_map = {
                "complaint": "Customer expressed a complaint or negative sentiment",
                "medical_question": "Medical or clinical question — requires qualified practitioner",
            }
            handoff = escalation.handle(
                state=state,
                trigger=state["intent"],
                customer_message=user_input,
                confidence=state["intent_confidence"],
                reason=reason_map[state["intent"]],
            )
            display.show_escalation_message(handoff)
            state["conversation_history"].append({"role": "assistant", "content": handoff})
            state["current_stage"] = "escalated"
            if "escalation" not in state["stages_completed"]:
                state["stages_completed"].append("escalation")
            break

        # ══════════════════════════════════════════════════════════════════════
        # Stage routing
        # ══════════════════════════════════════════════════════════════════════

        if state["current_stage"] == "faq":
            # ── Stage 1: FAQ Answering ─────────────────────────────────────
            try:
                faq_result = faq.answer(user_input, state)
            except Exception as exc:
                display.show_system(f"[red]FAQ error: {exc}[/red]")
                continue

            answer      = faq_result["answer"]
            confidence  = faq_result["confidence"]
            should_esc  = faq_result["escalate"]
            sop_gap     = faq_result.get("sop_gap")
            esc_reason  = faq_result.get("escalation_reason", "")

            # Track SOP gaps
            if sop_gap:
                state["sop_gaps"].append(sop_gap)
                state["unanswered_count"] += 1

            # Display response with typing effect
            type_response(answer)
            meter.display(confidence)

            state["conversation_history"].append({"role": "assistant", "content": answer})
            state["faq_count"] += 1
            if "faq_answering" not in state["stages_completed"]:
                state["stages_completed"].append("faq_answering")

            # Escalation check: explicit flag, low confidence, or too many gaps
            if (
                should_esc
                or confidence < config.ESCALATION_CONFIDENCE_THRESHOLD
                or state["unanswered_count"] >= config.MAX_UNANSWERED_BEFORE_ESCALATION
            ):
                reason = esc_reason or (
                    f"Low confidence ({int(confidence * 100)}%)"
                    if confidence < config.ESCALATION_CONFIDENCE_THRESHOLD
                    else "Repeated unanswered questions"
                )
                handoff = escalation.handle(
                    state=state,
                    trigger="low_confidence" if confidence < config.ESCALATION_CONFIDENCE_THRESHOLD else "unanswered_x2",
                    customer_message=user_input,
                    confidence=confidence,
                    reason=reason,
                )
                display.show_escalation_message(handoff)
                state["conversation_history"].append({"role": "assistant", "content": handoff})
                state["current_stage"] = "escalated"
                if "escalation" not in state["stages_completed"]:
                    state["stages_completed"].append("escalation")
                break

            # Transition to lead qualification after N FAQ exchanges
            if state["faq_count"] >= config.FAQ_EXCHANGES_BEFORE_LEAD_QUAL:
                state["current_stage"] = "lead_qual"
                if "lead_qualification" not in state["stages_completed"]:
                    state["stages_completed"].append("lead_qualification")
                display.show_divider()
                # Ask first lead qual question (no API call needed)
                first_q = lead_qual.get_first_question(state)
                type_response(first_q)
                state["conversation_history"].append({"role": "assistant", "content": first_q})

        elif state["current_stage"] == "lead_qual":
            # ── Stage 2: Lead Qualification ────────────────────────────────
            try:
                qual_result = lead_qual.process_answer(user_input, state)
            except Exception as exc:
                display.show_system(f"[red]Lead qual error: {exc}[/red]")
                continue

            # Update lead data fields
            for field in ("customer_type", "experience_level", "service_interest",
                          "qualification_score"):
                if qual_result.get(field) is not None:
                    state["lead_data"][field] = qual_result[field]

            # Increment questions answered counter
            state["lead_data"]["questions_asked"] = qual_result.get(
                "_next_questions_asked", state["lead_data"]["questions_asked"] + 1
            )

            next_msg = qual_result["message"]
            type_response(next_msg)
            meter.display(0.93)

            state["conversation_history"].append({"role": "assistant", "content": next_msg})

            if qual_result["qualification_complete"]:
                state["lead_data"]["qualification_complete"] = True
                state["current_stage"] = "done"
                display.show_system("[dim]Lead qualification complete.[/dim]")

    # ═══════════════════════════════════════════════════════════════════════════
    # Session teardown
    # ═══════════════════════════════════════════════════════════════════════════
    state["timestamp_end"] = datetime.now(timezone.utc).isoformat()

    # Stage 4: Conversation Summary
    display.show_divider()
    display.show_system("Generating session summary…")

    try:
        summary = summarizer.generate(state)
        state["session_summary"] = summary
        if "summary" not in state["stages_completed"]:
            state["stages_completed"].append("summary")
    except Exception as exc:
        display.show_system(f"[yellow]Summary generation failed: {exc}[/yellow]")
        state["session_summary"] = {
            "customer_intent": state.get("intent", "unknown"),
            "recommended_next_action": "Follow up with customer",
            "sentiment_arc": "unknown",
            "notes": "Summary generation failed — review transcript manually.",
        }

    # Save session log
    log_path = logger.save(state)

    # Render timeline and summary panel
    timeline.render(state)
    display.show_session_summary(state, log_path)


if __name__ == "__main__":
    main()
