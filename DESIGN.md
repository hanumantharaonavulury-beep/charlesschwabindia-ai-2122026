# Design – Course Waitlist

## Boundary
One `Offering` object: `enroll(id)`, `drop(id)`, `set_completed(id, courses)` (stand-in for an
external records system), read-only `enrolled()` / `waitlist()`. No catalog, UI, payments, auth.

## Data
`capacity:int>=1`, `prerequisites:set`, `_completed:{learner->set}`, `_enrolled:set`,
`_waitlist:list` (index 0 = front). Results are `Result(status, learner_id, promoted, message)`;
no exceptions for business outcomes.

## Invariants
1. `len(enrolled) <= capacity`.
2. A learner is in at most one of {enrolled, waitlist}, and at most once in either.
3. Only eligible learners are ever enrolled or newly waitlisted.
4. If a seat is free, no *eligible* learner is waiting (restored by `_fill_seats` after every drop
   and every `set_completed`).
5. Waitlist order is insertion order; promotion never reorders remaining entries.

## Assumptions (stated per the brief)
- **Prerequisite rule:** learner must have completed *all* listed prerequisites. No prerequisites = everyone eligible.
- **Joining:** ineligible learners are rejected (`INELIGIBLE`) – never enrolled or waitlisted.
- **Ineligible at front of queue:** *skipped, but retains position* (not removed). Rationale: eligibility can
  change (a prerequisite completes); removal would silently cost them their place. Applied identically in
  `drop` and in `set_completed`.
- **Promotion:** earliest eligible waitlisted learner, FIFO.
- **Drop of a waitlisted learner:** withdraws them from the waitlist (`WITHDRAWN_FROM_WAITLIST`).
- Repeated/unknown drop → `NOT_ENROLLED`, no state change, no extra promotion. Bad ids → `INVALID`.
- Re-enrolling after a drop is allowed (goes to back of the queue if full).

## Concurrency
Single `RLock` around every mutating/reading operation, so each operation (including drop+promotion) is atomic.
Tests: 400 concurrent enrolls (200 ids ×2) and concurrent duplicate drops.

## Tradeoffs
Coarse lock = simple and correct, fine for one offering; not distributed. In-memory = no persistence.
`list.remove` is O(n) – acceptable for a bounded waitlist.
