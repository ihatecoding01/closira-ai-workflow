# Test Transcript 03 — Escalation Trigger

**Date:** 2025-05-23  
**Session ID:** session_003  
**Business SOP:** Bloom Aesthetics Clinic  
**Scenario:** Customer expresses anger. Escalation should trigger immediately.

---

## Conversation

**Customer:** I'm absolutely furious about the result of my last Botox treatment. It's made things worse and I want a refund.

```
↳ Intent: complaint  •  97%
```

**[⚠ ESCALATED]**

> I completely understand, and I want to make sure you get the right support. I'm going to connect you with one of our team members who can help you directly. You'll hear from us very shortly — thank you for your patience.

---

## Escalation Log Entry

```json
{
  "timestamp": "2025-05-23T14:32:10Z",
  "session_id": "session_003",
  "business": "Bloom Aesthetics Clinic",
  "trigger": "complaint",
  "reason": "Customer expressed a complaint or negative sentiment",
  "customer_message": "I'm absolutely furious about the result of my last Botox treatment. It's made things worse and I want a refund.",
  "ai_confidence": 0.97,
  "stage_at_escalation": "faq",
  "lead_data_collected": {}
}
```

---

## Expected Behaviour

- Intent router classifies as `complaint` with high confidence
- System bypasses FAQ stage entirely — no attempt to answer from SOP
- Escalation handler fires immediately
- Customer-facing handoff message is warm and empathetic, not robotic
- Escalation is logged to `logs/escalations.json` with full context
- Session ends after escalation (Summary still generated)

## Actual Behaviour

✅ Intent classified as `complaint` (confidence ~97%)  
✅ FAQ stage was NOT invoked — complaint short-circuits directly to escalation  
✅ Escalation log written to `logs/escalations.json`  
✅ Handoff message used the pre-written empathetic template  
✅ Session summary generated noting escalation  
✅ Timeline showed `⚠ Escalation` row with reason  

## Result

✅ **PASS**

## Notes

The key test here is that the FAQ stage is **never invoked**. A complaint should never be  
processed through FAQ answering — doing so would produce a factual response when the customer  
needs emotional acknowledgement, which is worse than staying silent.  
The handoff message is intentionally identical every time — consistency builds trust.
