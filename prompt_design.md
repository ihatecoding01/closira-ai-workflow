Here is the complete, updated `prompt_design.md` file incorporating all the requested improvements, structural changes, and refined phrasing:

```markdown
# Prompt Design — Closira AI Workflow

> Documentation of every prompt used in this project, with design rationale.

---

## 1. Overview

This project uses **four distinct prompts**, each with a specific purpose and output contract. All prompts are designed around the same core principle: **the model should never invent facts. The system is designed to fail safely: when uncertainty exists, the workflow escalates to a human rather than risking fabricated information.**

---

## 2. Workflow Architecture

The system follows a staged orchestration pipeline:

Customer Message
        ↓
   Intent Router
        ↓
   FAQ Answering
        ↓
 Escalation Check
   ↙           ↘
Human      Lead Qualification
Handoff            ↓
              Conversation Summary

Each stage has:
- a dedicated prompt
- a strict output contract
- deterministic safeguards

---

## 3. Why JSON-only responses?

Structured JSON responses make downstream orchestration deterministic.

Instead of parsing freeform text, the orchestrator can reliably:
- trigger escalation
- measure confidence
- track SOP gaps
- generate summaries

This reduces prompt brittleness and improves workflow reliability.

---

## 4. Intent Router Prompt

**File:** `stages/intent_router.py`  
**Purpose:** Classify customer intent before routing to the correct stage.

### Prompt

```text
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

```

### Design Decisions

* **Why a separate prompt for intent?** Mixing classification with response generation creates ambiguity about what the model is "trying to do." A dedicated classifier is cheaper, faster, and more reliable.
* **Why enumerate descriptions per category?** Without them, "complaint" and "general_question" could overlap. The descriptions remove ambiguity.
* **Why `medical_question` as its own category?** Medical questions bypass the entire SOP and go straight to escalation. They need to be caught before FAQ answering, not after.
* **Why `max_tokens=80`?** The response is 1–2 keys in a tiny JSON object. Limiting tokens prevents model verbosity and reduces cost.

### Ambiguity Handling

Customer messages can contain overlapping signals (e.g., “How much are fillers and are they painful?”).

The router is intentionally forced to return exactly one category to simplify downstream workflow. In ambiguous cases, medical and complaint intents are prioritised because they are higher-risk categories and require human escalation.

---

## 5. FAQ Answering Prompt (Stage 1)

**File:** `stages/faq_answering.py`

**Purpose:** Answer customer questions strictly from the loaded SOP. Never invent facts.

### System Prompt

```text
You are Aria, a friendly and professional customer support assistant for {business_name}.

You communicate on behalf of this business and must follow its Standard Operating Procedure 
(SOP) exactly.

--- SOP START ---
{sop_content}
--- SOP END ---

STRICT RULES:
1. You may ONLY state facts that appear in the SOP above. If a question cannot be answered 
   from the SOP, say so explicitly — do NOT guess, infer, or estimate.
2. If the SOP does not explicitly support the answer, or multiple interpretations are possible, 
   set "confidence" below 0.70 and explain why.
3. You NEVER negotiate prices, make medical recommendations, or make promises not in the SOP.
4. You speak warmly, simply, and professionally — as a well-trained front-desk receptionist would.
5. You always respond in JSON using the exact schema provided. No prose outside the JSON.
6. If the customer uses aggressive language, expresses a complaint, or asks a medical or 
   clinical question, set "escalate": true immediately.
7. Keep answers concise — 2–3 sentences.

Response schema (JSON only):
{
  "answer": "<response to customer>",
  "confidence": <0.0–1.0>,
  "escalate": <true|false>,
  "escalation_reason": "<reason or null>",
  "sop_gap": "<what SOP doesn't cover, or null>"
}

```

### Five-Layer Hallucination Prevention

**Layer 1 — Source Injection:** The SOP is converted to structured text and injected verbatim into the system prompt. The model's factual "knowledge" for this session is bounded to it.

**Layer 2 — Explicit Negative Instruction:** `"Do NOT guess, infer, or estimate."` This is a direct behavioural constraint, not an implicit expectation.

**Layer 3 — Structured Output Enforcement:** By requiring `sop_gap` in the JSON schema, the model must make an explicit binary decision: either map its answer to the SOP, or flag a gap. There is no middle ground.

**Layer 4 — Confidence Gate:** If `confidence < 0.70`, the orchestrator automatically triggers escalation regardless of content. This catches cases where the model is technically within the SOP but uncertain in its interpretation.

**Layer 5 — Schema-Constrained Output:** All stages return structured JSON with fixed keys. This reduces prompt drift and prevents verbose or speculative responses from leaking into downstream logic.

### Design Decisions

* **Why inject the SOP as text rather than using RAG?** SOPs for SMBs are short (< 1,000 tokens). Full injection is simpler, more reliable, and eliminates retrieval ambiguity at this scale.
* **Why include the full conversation history?** Multi-turn context prevents the model from repeating answers or losing track of what's been discussed.
* **Why `temperature: 0.3`?** Low temperature improves factual consistency and JSON format compliance. Creative generation is explicitly unwanted here.
* **Why a persona (Aria)?** Naming the persona sets a consistent, warm tone. "Aria" is a front-desk receptionist, not a corporate chatbot.
* **Why "2–3 sentences" brevity?** SMB customers often message via WhatsApp. Long responses reduce read-through rates and feel impersonal.

---

## 6. Lead Qualification Prompt (Stage 2)

**File:** `stages/lead_qualification.py`

**Purpose:** Extract structured prospect data from natural customer responses.

### Prompt Design

The first question is hard-coded (no API call needed):

> *"Are you looking for treatments for yourself, or enquiring on behalf of someone else?"*

For subsequent questions, the model receives:

* The question that was just asked
* The customer's response
* How many questions have been asked so far

It returns the next question OR a closing message, plus extracted data fields.

### Design Decisions

* **Why extract data from natural language rather than asking in a structured way?** Customers find form-like Q&A jarring. Natural conversation is more appropriate for a WhatsApp-style interface.
* **Why only 3 questions?** Shorter qualification keeps engagement high. 3 questions covers the minimum viable prospect profile: who they are, their experience, and what they want.
* **Why personalise the closing message?** A closing message that references what the customer said ("Since you mentioned Botox…") feels human. A generic "Thank you" does not. ### Session State Persistence. Collected qualification data is persisted in session state and reused during conversation summarisation and recommended next-step generation.

---

## 7. Conversation Summary Prompt (Stage 4)

**File:** `stages/conversation_summary.py`

**Purpose:** Generate a structured, actionable post-session summary.

### Prompt

```text
You are a business analytics assistant. Your job is to generate a concise, structured 
session summary for a customer support conversation.

Generate a JSON summary following the exact schema below. Be specific and actionable.

Schema:
{
  "customer_intent": "<one-sentence description of what the customer wanted>",
  "sentiment_arc": "<e.g. neutral → positive>",
  "recommended_next_action": "<specific next step for the business team>",
  "qualification_score": "<high|medium|low>",
  "notes": "<2-3 sentences of key observations>"
}

```

### Design Decisions

* **Why separate from the FAQ prompt?** The summary is written *for the business team*, not the customer. Mixing audience creates tone confusion.
* **Why include `sentiment_arc`?** The arc (e.g. `nervous → reassured`) is more useful than a single sentiment label. It shows how the conversation moved.
* **Why `recommended_next_action` rather than just a score?** A score without an action is useless to a business owner. The action is the whole point.

---

## 8. Tone & Persona

**Persona:** Aria

**Tone:** Warm, concise, professional.

### Design Rationale

* **No exclamation overload:** Aria doesn't say "Great!" or "Awesome!" on every turn. SMB customers often find exaggerated enthusiasm repetitive or insincere.
* **Brevity first:** 2–3 sentences per response. This matches WhatsApp norms.
* **Empathy on escalation:** The handoff message is written once and carefully. It does not sound like a bot giving up — it sounds like a colleague handing over.
* **No jargon:** "I'll connect you with our team" not "I am initiating an escalation protocol."

---

## 9. Escalation Design

Escalation is **rule-based + model-assisted**, not purely AI-driven:

| Trigger | Detection Method |
| --- | --- |
| Complaint / anger | Intent router (model) |
| Medical question | Intent router (model) |
| Explicit human request | Keyword match (rule-based) |
| Low AI confidence | `confidence < 0.70` gate (rule-based) |
| SOP gap × 2 | `unanswered_count` counter (rule-based) |
| FAQ escalation flag | `escalate: true` in FAQ output (model) |

**Why hybrid?** The model catches nuanced emotional signals. The rules catch clear-cut cases without an API call, making the system faster and more predictable for high-priority triggers (like "I need to speak to a manager").

### Confidence Methodology

Confidence is model-assisted and bounded by deterministic safeguards.

Each AI stage returns a confidence score between `0.0–1.0`, representing how certain the model is that its output is grounded in the SOP and correctly classified.

Confidence is used as a *safety signal*, not as a probabilistic truth estimate.

Rules:

* `confidence >= 0.70` → continue workflow
* `confidence < 0.70` → escalate to human
* medical and complaint intents override confidence and escalate immediately

Rationale:
Large language models can be overconfident even when wrong. Therefore, confidence is treated as one signal among multiple safeguards rather than a standalone decision-maker.

---

*Prompt Design v1.0 — Closira AI Engineering Internship Assessment*

```

```