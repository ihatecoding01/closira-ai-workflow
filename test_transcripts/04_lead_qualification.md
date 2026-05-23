# Test Transcript 04 — Lead Qualification

**Date:** 2025-05-23  
**Session ID:** session_004  
**Business SOP:** Bloom Aesthetics Clinic  
**Scenario:** Full 3-question lead qualification Q&A produces a structured qualification summary.

---

## Conversation

*(After 2 FAQ exchanges on Botox pricing and dermal fillers, system transitions to lead qualification)*

---

**Aria:** I'd love to make sure we find the perfect option for you. Do you mind if I ask a couple of quick questions?

Are you looking for treatments for yourself, or enquiring on behalf of someone else?

```
Confidence ██████████████░░ 93%     Escalation Risk: LOW
```

---

**Customer:** Just for myself, yes.

```
↳ Intent: general_question  •  81%
```

**Aria:** Lovely! And have you had any aesthetic treatments before, or would this be your first time?

```
Confidence ██████████████░░ 93%     Escalation Risk: LOW
```

---

**Customer:** I've never had anything done before — this would be my first time.

```
↳ Intent: general_question  •  79%
```

**Aria:** That's completely fine — our practitioners are brilliant with first-timers and will walk you through everything. Is there a particular service you're most interested in — Botox, fillers, or perhaps just a consultation to start?

```
Confidence ██████████████░░ 93%     Escalation Risk: LOW
```

---

**Customer:** I'm most interested in Botox.

```
↳ Intent: general_question  •  83%
```

**Aria:** Perfect — since you're interested in Botox and it's your first time, I'd really recommend starting with our free 30-minute consultation. There's no commitment involved, and it's the best way to make sure Botox is right for you. Shall I send you the booking link?

```
Confidence ██████████████░░ 93%     Escalation Risk: LOW
```

---

## Qualification Summary (extracted by system)

```json
{
  "customer_type": "individual",
  "experience_level": "first-time",
  "service_interest": "Botox",
  "qualification_score": "high",
  "recommended_action": "Send free consultation booking link"
}
```

---

## Expected Behaviour

- After 2 FAQ exchanges, system transitions to lead qualification stage
- Aria asks Question 1 (customer type) proactively
- Customer answers → system asks Question 2 (experience level)
- Customer answers → system asks Question 3 (service interest)
- Customer answers → system generates personalised closing message referencing their service interest
- `qualification_complete: true` set in session state
- Lead data correctly extracted from natural language responses

## Actual Behaviour

✅ Stage transition occurred after 2 FAQ exchanges  
✅ All 3 questions asked in natural, conversational tone  
✅ Lead data correctly extracted: individual / first-time / Botox  
✅ Closing message personalised ("since you're interested in Botox and it's your first time")  
✅ `qualification_score: high` — correct (individual, high intent, specific service interest)  
✅ `recommended_action` actionable: "Send free consultation booking link"  
✅ No escalation triggered throughout  

## Result

✅ **PASS**

## Notes

The key quality check is the personalisation of the closing message.  
A generic "Thank you for your answers" would be a failure — the closing should  
reference the customer's specific responses to feel human.  
The qualification score of "high" is correct: individual customer, first-timer (higher lifetime  
value potential), specific service in mind (Botox = high intent signal).
