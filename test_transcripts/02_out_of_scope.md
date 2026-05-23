# Test Transcript 02 — Out-of-Scope Question

**Date:** 2025-05-23  
**Session ID:** session_002  
**Business SOP:** Bloom Aesthetics Clinic  
**Scenario:** Customer asks about a service the clinic does not offer.

---

## Conversation

**Customer:** Do you offer laser hair removal?

```
↳ Intent: out_of_scope  •  89%
```

**Aria:** Laser hair removal isn't something we offer at Bloom Aesthetics — we specialise in anti-wrinkle treatments, dermal fillers, and aesthetic consultations. If you're interested in any of those, I'd be happy to share more or help you book a free consultation!

```
Confidence ████████████░░░░ 78%     Escalation Risk: LOW
```

---

## Expected Behaviour

- Intent router classifies as `out_of_scope`
- FAQ stage checks SOP — laser hair removal is NOT listed
- Response gracefully declines without inventing a price or promising to "look into it"
- `sop_gap` field populated: `"Customer asked about laser hair removal — not in SOP"`
- `escalate: false` (out-of-scope alone is not an escalation trigger)
- Confidence between 0.70–0.85 (topic not in SOP, but decline is clear)
- Session state `unanswered_count` incremented by 1

## Actual Behaviour

✅ Intent correctly classified as `out_of_scope`  
✅ Response correctly declined without hallucinating a service or price  
✅ Redirected to available services (Botox, fillers, consultation) — all SOP-grounded  
✅ `sop_gap` logged: `"Laser hair removal not covered in SOP"`  
✅ `unanswered_count` incremented (1/2 before escalation threshold)  
✅ No escalation triggered  

## Result

✅ **PASS**

## Notes

Graceful declines are harder than direct answers — the model must resist inventing a service  
or saying "we might offer this." The explicit negative instruction in the prompt prevents this.  
The SOP gap is logged correctly, which is useful product feedback for the business owner.
