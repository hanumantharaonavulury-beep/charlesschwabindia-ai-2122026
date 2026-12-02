# Limitations / follow-ups
- In-memory only; state lost on restart. A DB version needs row lock / `SELECT … FOR UPDATE` on the offering, or a unique constraint on (offering, learner).
- Single process; the lock does not protect multiple workers.
- Eligibility is a snapshot from `set_completed`; no integration with a real records system.
- A skipped-but-waiting learner could wait indefinitely; no notification or expiry.
- Free seat + only-ineligible waitlist: a new eligible enrollee takes the seat directly (invariant 4 allows it).
- Single offering only; no multi-term, holds, or promotion-acceptance windows.
