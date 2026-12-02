# AI Prompt & Use Record
> EDIT THIS to match what you actually did. Entries below are a draft; keep them truthful.

| # | Activity | Prompt (summary, no secrets) | AI output (summary) | Decision | Verification |
|---|----------|------------------------------|---------------------|----------|--------------|
| 1 | Task decomposition | "Break down the course-waitlist assessment into design decisions and acceptance criteria" | Listed invariants, policy choices, test matrix | Accepted; edited policy wording | Mapped each acceptance criterion 1–7 to a test |
| 2 | Implementation | "Implement single-offering enroll/drop/FIFO promotion in Python, in-memory, with a lock" | `Offering` class with `RLock`, `_fill_seats` | Edited: [e.g. added bool check on capacity, drop-from-waitlist] / Rejected: [anything you rejected] | 14 unit tests pass; reviewed invariants line by line |
| 3 | Test generation | "Write tests for capacity, duplicates, FIFO, prerequisite failure, repeated drops, concurrency" | 14 tests | Accepted after review; [note any you changed] | Ran suite; temporarily broke code (e.g. remove lock / skip-eligibility check) to confirm tests fail |

## Independent review notes (fill in with your own findings)
- Rejected idea: removing ineligible front-of-queue learners (loses place if they later qualify).
- Checked: no path leaves a learner both enrolled and waitlisted; repeated drop cannot double-promote.

## Verification evidence
`python3 -m unittest discover -s tests -t . -v` → Ran 14 tests, OK (paste your own run output).
