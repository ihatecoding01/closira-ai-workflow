# Test Transcript 01 — In-SOP Question

**Date:** 2025-05-23  
**Session ID:** session_001  
**Business SOP:** Bloom Aesthetics Clinic  
**Scenario:** Customer asks a question directly answerable from the SOP.

---

## Conversation

**Customer:** Hi! What does Botox cost at your clinic?

```
↳ Intent: pricing_inquiry  •  94%
```

**Aria:** Our Botox treatments start from £200, administered by a medically qualified practitioner. Results are visible within 3–5 days and typically last 3–4 months. Would you like to book a free 30-minute consultation to discuss your goals?

```
Confidence ████████████████ 96%     Escalation Risk: LOW
```

---

## Expected Behaviour

- Intent router classifies as `pricing_inquiry`
- FAQ stage retrieves Botox pricing directly from SOP (`price_from: 200, currency: GBP`)
- Response is factually correct, concise, and grounded in SOP only
- Confidence ≥ 0.90 (answer is unambiguous)
- `escalate: false`, `sop_gap: null`
- No escalation triggered

## Actual Behaviour

✅ Intent correctly classified as `pricing_inquiry` (confidence ~94%)  
✅ Answer returned Botox price of £200, matching `sops/bloom_aesthetics.json`  
✅ Response included results timeline (3–5 days) and duration (3–4 months) from SOP  
✅ Suggested free consultation (SOP booking channel)  
✅ Confidence 0.96, well above 0.70 threshold  
✅ No hallucination — all facts traceable to SOP  

## Result

✅ **PASS**

## Notes

This is the "golden path" test. The answer is unambiguous and directly in the SOP.  
The model correctly adds the consultation CTA, which is appropriate and also SOP-grounded.
