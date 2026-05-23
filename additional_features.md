# Additional Features — How Closira Goes Beyond a Basic Chatbot

> This document explains the features that make Closira feel like a real product rather than a raw API wrapper.
> Each section covers: the problem it solves, why it was built that way, where the code lives, and what it produces.

---

## The Story

A working AI chatbot that calls an API and prints text is a starting point, not a product. Real products feel alive — they look polished, they remember things, they handle failure gracefully, and they tell you what happened after every session. 

Five features bridge that gap in Closira: **multi-business SOP support**, a **rich terminal UI**, **typing effects**, a **confidence meter**, **session logging**, and **escalation tracking**. None of them are core to the AI logic — but all of them are core to the experience.

---

## 1. Multi-Business SOP Support

### Problem
A hardcoded chatbot is useless to anyone but the one business it was written for. Closira needed to work for a cosmetics clinic, a restaurant, and a SaaS startup — without changing a single line of orchestration code between them.

### Why this way
Each business is represented as a plain JSON file in the `sops/` directory. That's it. No database, no configuration panel. A business owner (or the developer running a demo) picks their SOP from a numbered list at startup, and the entire AI workflow — prompts, answers, pricing, escalation rules — adapts to that file.

The design is intentionally plug-and-play: adding a fourth business means dropping a new `.json` file into `sops/`. Nothing else changes.

### Where the code lives

**`utils/sop_loader.py`** — handles loading, validation, and conversion.

Three functions do all the work:

```python
# Returns a sorted list of all .json files in sops/
list_sops() -> list[str]

# Loads one SOP file and validates it has the required 'business_name' field
load_sop(filename: str) -> dict

# Converts the SOP dict into a readable text block for prompt injection
sop_to_text(sop: dict) -> str
```

`sop_to_text()` is the key one. It reads the JSON and converts it into a human-readable text block that gets injected into the AI's system prompt as the source of truth. It handles different SOP shapes — services, menus, SaaS plans, booking channels, aftercare instructions — all in one pass:

```python
services = sop.get("services") or sop.get("plans", [])
```

So a restaurant SOP with `"menu"` keys and an aesthetics clinic with `"services"` keys both produce clean, readable text. The AI sees the same format regardless of which business was loaded.

**`sops/bloom_aesthetics.json`** — an example of what a business SOP looks like:

```json
{
  "business_name": "Bloom Aesthetics Clinic",
  "location": "London, UK",
  "services": [
    { "name": "Botox", "price_from": 200, "currency": "GBP", ... }
  ],
  "escalate_if": ["complaint", "medical_question", "explicit_human_request"]
}
```

The `escalate_if` field is especially important — it's the business owner's way of telling the system when to stop answering and hand off to a human. This makes escalation rules configurable per-business, not hardcoded.

### Result
At startup, the terminal shows a numbered list of available businesses. The user picks one. From that moment, every prompt, every price, every escalation rule is drawn from that business's JSON. Switching businesses means restarting and picking a different number.

---

## 2. Rich Terminal UI

### Problem
Plain `print()` output is unreadable in a multi-turn conversation. Customer messages look identical to AI responses. System alerts get lost. A demo that looks like a wall of monochrome text doesn't communicate the product's quality.

### Why this way
The entire UI is built on the **Rich** library, which renders coloured panels, styled text, tables, and rules directly in the terminal — no web browser, no separate frontend needed. All terminal output is centralised in one class:

```python
class Display:
    """All terminal output lives here. No print() calls outside this class."""
```

This is a deliberate constraint. No other file calls `print()`. If the output needs to change, there's exactly one place to change it.

The colour scheme is intentional and consistent:

| Role | Colour | Label |
|---|---|---|
| Customer | Cyan | `[YOU]` |
| Aria | Green | `[ARIA]` |
| Escalation | Bold Red | `[⚠ ESCALATED]` |
| System | Yellow | `[SYSTEM]` |
| Intent badge | Dim white | inline, below customer message |

### Where the code lives

**`ui/display.py`** — every display method in one place.

The most important methods:

**`show_intent_badge()`** — renders a subtle dim label below every customer message showing what Aria classified the message as and at what confidence:

```python
console.print(
    f"  [dim]  ↳ Intent: [italic]{intent_display}[/italic]  •  {pct}%[/dim]"
)
```

In a real product this would be invisible to the customer. In this demo it's visible for transparency — you can see what the router decided on every turn.

**`show_escalation_message()`** — wraps the handoff message in a bold red panel so it's unmissable:

```python
Panel(
    Text(f"⚠  {message}", style="bold red"),
    title="[bold red][⚠ ESCALATED][/bold red]",
    border_style="red",
)
```

**`show_session_summary()`** — renders the end-of-session briefing as a formatted table using `Table.grid()`. Lead score is colour-coded (green for high, yellow for medium, red for low). Everything meaningful about the session is visible at a glance.

**`ui/timeline.py`** — the end-of-session stage tracker.

After every session, a visual timeline shows which stages ran, which were skipped, and whether an escalation occurred:

```
  ✓  Intent Detection          general_question (87%)
  ✓  FAQ Answered              3 exchange(s)
  ✓  Lead Qualified            Botox  Score: HIGH
  ─  Escalation                Not triggered
  ✓  Summary Generated         Saved to logs/session_004.json
```

Completed stages get a green `✓`. Escalation gets a red `⚠` with the reason. Skipped stages get a dim `○`. The data is pulled from `state["stages_completed"]`, so it reflects exactly what happened — not what was expected to happen.

### Result
The terminal reads like a product UI. A reviewer or interviewer running `python main.py` sees colour, structure, and clear information hierarchy from the first keystroke.

---

## 3. Typing Effect

### Problem
When an AI responds instantly, it doesn't feel like a conversation — it feels like a database query. The experience is flat. There's no sense that something is "thinking" and composing a reply.

### Why this way
A character-by-character typing animation with a preceding `"Aria is typing…"` indicator creates the illusion of a live conversation. The delay is configurable (`config.TYPING_DELAY = 0.016` seconds per character) and can be disabled entirely for automated tests (`TYPING_ENABLED = False`).

Critically, this uses `sys.stdout.write()` directly — not Rich's `Console.print()` — because Rich buffers output line-by-line. Character-by-character output requires bypassing that buffer and flushing after every character:

```python
for char in text:
    sys.stdout.write(char)
    sys.stdout.flush()
    time.sleep(effective_delay)
```

The `"Aria is typing…"` indicator is shown, held for 0.65 seconds, then erased with a carriage return before the actual response types out:

```python
sys.stdout.write("\n  \033[2m● Aria is typing…\033[0m")
sys.stdout.flush()
time.sleep(0.65)
sys.stdout.write("\r" + " " * 40 + "\r")  # erase it
```

### Where the code lives

**`ui/typing_effect.py`** — one function, `type_response(text, delay)`.

### Result
Every Aria response feels like a live reply. The `"● Aria is typing…"` dot appears, holds for a beat, then disappears as the text starts printing. At 0.016s per character, a typical 150-character response takes about 2.5 seconds to render — close enough to natural human typing speed.

---

## 4. Confidence Meter

### Problem
Confidence scores are meaningful data — but a raw number like `0.73` next to a response means nothing to someone reading a terminal. The confidence system needs to be visible and immediately interpretable.

### Why this way
After every Aria response, a small bar meter renders below the message showing:
- A filled `█` bar scaled to the confidence percentage
- The percentage as a number
- An escalation risk label: `LOW`, `MEDIUM`, or `HIGH`

The colouring maps directly to the same threshold used for actual escalation decisions (`config.ESCALATION_CONFIDENCE_THRESHOLD = 0.70`):

```python
if confidence >= 0.85:
    bar_color, risk_label, risk_color = "green", "LOW", "green"
elif confidence >= config.ESCALATION_CONFIDENCE_THRESHOLD:
    bar_color, risk_label, risk_color = "yellow", "MEDIUM", "yellow"
else:
    bar_color, risk_label, risk_color = "red", "HIGH", "bold red"
```

When the bar turns red, it means the system is on the edge of escalating. It's not cosmetic — it's a live diagnostic of the workflow's confidence state.

### Where the code lives

**`ui/confidence_meter.py`** — one class, `ConfidenceMeter`, one method, `display(confidence)`.

### Result
A response at 91% confidence renders as:
```
  Confidence ██████████████░░  91%   Escalation Risk: LOW
```

A response at 62% renders as:
```
  Confidence ██████████░░░░░░  62%   Escalation Risk: HIGH
```

At `HIGH`, the orchestrator in `main.py` will escalate on the next relevant trigger. The meter makes that visible before it happens.

---

## 5. Session Logging & Escalation Tracking

### Problem
A conversation that ends and leaves no record is useless to a business. The business owner needs to know what happened, why escalation triggered, what the lead looks like, and what to do next — even if they weren't watching the session live.

### Why this way
Every session is automatically saved to `logs/session_XXX.json` when the conversation ends. The file includes:

- Full conversation history (every message, both roles)
- Session metadata: timestamps, duration in minutes, business name
- Lead qualification data collected
- All SOP gaps identified (with frequency tracking across sessions)
- Escalation details: whether it happened, why, which trigger fired, at what stage
- The AI-generated summary: customer intent, sentiment arc, recommended next action

No manual saving. No prompts. It just happens.

### Where the code lives

**`utils/session_logger.py`** — handles all persistence.

The `save()` method builds the payload and writes it:

```python
payload = self._build_payload(state)
path = Path(config.LOG_DIR) / f"{self._session_id}.json"
with open(path, "w", encoding="utf-8") as f:
    json.dump(payload, f, indent=2, ensure_ascii=False)
```

Duration is calculated automatically from the timestamps stored in state:

```python
duration = round((t1 - t0).total_seconds() / 60, 2)
```

**Cross-session SOP gap tracking** — `_update_sop_gaps()` maintains a shared `sop_gaps.json` that accumulates across sessions:

```python
# Merge gaps — increment frequency if already seen
existing = {g["gap"]: i for i, g in enumerate(data[key])}
for gap in gaps:
    if gap in existing:
        data[key][existing[gap]]["frequency"] += 1
    else:
        data[key].append({"gap": gap, "frequency": 1})
```

If customers keep asking about something the SOP doesn't cover, the frequency counter increments each time. Over many sessions this becomes a product intelligence signal: *"Customers keep asking about parking — we should add that to the SOP."*

**`stages/escalation_handler.py`** maintains a parallel `logs/escalations.json` — a flat list of every escalation event across all sessions, each with the triggering message, AI confidence at that moment, which stage it happened in, and the lead data collected up to that point. This is the audit trail.

### Result

A completed session produces a file like this:

```json
{
  "session_id": "session_004",
  "business": "Bloom Aesthetics Clinic",
  "duration_minutes": 4.2,
  "stages_completed": ["intent_routing", "faq_answering", "lead_qualification", "summary"],
  "escalation_triggered": false,
  "lead_data": {
    "customer_type": "individual",
    "experience_level": "first-time",
    "service_interest": "Botox",
    "qualification_score": "high"
  },
  "conversation_summary": {
    "customer_intent": "First-time customer exploring Botox treatment options",
    "recommended_next_action": "Book free 30-minute consultation — strong buying intent",
    "notes": "Customer was curious and receptive. No hesitation. Would benefit from a personal consultation."
  },
  "chat_history": [...]
}
```

The business owner opens that file and knows exactly what happened, what this lead is worth, and what to do next — without reading a single message in the transcript.

---

## How These Features Connect

These five features are not decorative. They each serve the same underlying design principle:

> **Predictable behaviour over unrestricted generation. Fail safely rather than risk inaccurate responses.**

- **SOP support** is what makes the AI stay within known facts rather than inventing them.
- **Session logging** is what makes failures recoverable and auditable.
- **Escalation tracking** is what makes the handoff to a human accountable.
- **The confidence meter** is what makes the system's uncertainty legible in real time.
- **The UI** is what makes all of the above interpretable without reading code.

Every feature exists because a system that only works when conditions are perfect is not production-ready. These features are what happen when you design for the imperfect case.

---

*Closira AI Workflow — Additional Features Documentation*
