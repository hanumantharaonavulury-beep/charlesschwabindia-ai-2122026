# Course Waitlist – single-offering enrollment slice

Python 3.9+, standard library only. In-memory store (the supplied repo was empty, so the
assessment's "minimal service" fallback is used).

## Run tests
```
python3 -m unittest discover -s tests -t . -v
```
###
## Use
```python
from waitlist import Offering
o = Offering("CS200", capacity=2, prerequisites=["CS100"])
o.set_completed("alice", ["CS100"])
o.enroll("alice")   # Result(status=ENROLLED)
o.drop("alice")     # Result(status=DROPPED, promoted=<next eligible or None>)
```

Files: `waitlist/service.py` (code), `tests/test_service.py`, `DESIGN.md`, `AI_USAGE.md`, `LIMITATIONS.md`.
