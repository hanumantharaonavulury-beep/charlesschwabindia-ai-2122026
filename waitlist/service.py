"""Enrollment, drop and FIFO waitlist promotion for ONE course offering.

In-memory store, guarded by a single lock. See DESIGN.md for invariants.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass
from enum import Enum
from typing import Dict, Iterable, List, Optional, Set


class Status(str, Enum):
    ENROLLED = "ENROLLED"
    WAITLISTED = "WAITLISTED"
    ALREADY_ENROLLED = "ALREADY_ENROLLED"
    ALREADY_WAITLISTED = "ALREADY_WAITLISTED"
    INELIGIBLE = "INELIGIBLE"
    DROPPED = "DROPPED"
    WITHDRAWN_FROM_WAITLIST = "WITHDRAWN_FROM_WAITLIST"
    NOT_ENROLLED = "NOT_ENROLLED"
    INVALID = "INVALID"


@dataclass(frozen=True)
class Result:
    status: Status
    learner_id: Optional[str] = None
    promoted: Optional[str] = None  # learner promoted as a side effect of a drop
    message: str = ""

    @property
    def ok(self) -> bool:
        return self.status in (
            Status.ENROLLED, Status.WAITLISTED, Status.DROPPED,
            Status.WITHDRAWN_FROM_WAITLIST,
        )


class Offering:
    def __init__(self, course_id: str, capacity: int,
                 prerequisites: Iterable[str] = ()):
        if not isinstance(capacity, int) or isinstance(capacity, bool) or capacity < 1:
            raise ValueError("capacity must be an integer >= 1")
        self.course_id = course_id
        self.capacity = capacity
        self.prerequisites: Set[str] = set(prerequisites)
        self._completed: Dict[str, Set[str]] = {}
        self._enrolled: Set[str] = set()
        self._waitlist: List[str] = []  # index 0 == front of queue
        self._lock = threading.RLock()

    # ---- learner records (stand-in for an external records system) ----
    def set_completed(self, learner_id: str, courses: Iterable[str]) -> None:
        """Update completed courses; a newly eligible learner may fill an open seat."""
        with self._lock:
            self._completed[learner_id] = set(courses)
            self._fill_seats()

    def _eligible(self, learner_id: str) -> bool:
        # Rule: ALL prerequisites must be completed.
        return self.prerequisites <= self._completed.get(learner_id, set())

    @staticmethod
    def _valid_id(learner_id) -> bool:
        return isinstance(learner_id, str) and learner_id.strip() != ""

    # ---- operations ----
    def enroll(self, learner_id: str) -> Result:
        if not self._valid_id(learner_id):
            return Result(Status.INVALID, None, message="learner_id must be a non-empty string")
        with self._lock:
            if learner_id in self._enrolled:
                return Result(Status.ALREADY_ENROLLED, learner_id)
            if learner_id in self._waitlist:
                return Result(Status.ALREADY_WAITLISTED, learner_id)
            if not self._eligible(learner_id):
                return Result(Status.INELIGIBLE, learner_id,
                              message="prerequisites not satisfied")
            if len(self._enrolled) < self.capacity:
                self._enrolled.add(learner_id)
                return Result(Status.ENROLLED, learner_id)
            self._waitlist.append(learner_id)
            return Result(Status.WAITLISTED, learner_id,
                          message=f"position {len(self._waitlist)}")

    def drop(self, learner_id: str) -> Result:
        if not self._valid_id(learner_id):
            return Result(Status.INVALID, None, message="learner_id must be a non-empty string")
        with self._lock:
            if learner_id in self._enrolled:
                self._enrolled.remove(learner_id)
                promoted = self._fill_seats()
                return Result(Status.DROPPED, learner_id,
                              promoted=promoted[0] if promoted else None)
            if learner_id in self._waitlist:
                self._waitlist.remove(learner_id)
                return Result(Status.WITHDRAWN_FROM_WAITLIST, learner_id)
            return Result(Status.NOT_ENROLLED, learner_id,
                          message="learner is neither enrolled nor waitlisted")

    def _fill_seats(self) -> List[str]:
        """Promote earliest ELIGIBLE waitlisted learners while seats are free.

        Ineligible learners are SKIPPED but KEEP their queue position.
        Caller must hold the lock.
        """
        promoted: List[str] = []
        while len(self._enrolled) < self.capacity:
            pick = next((l for l in self._waitlist if self._eligible(l)), None)
            if pick is None:
                break
            self._waitlist.remove(pick)
            self._enrolled.add(pick)
            promoted.append(pick)
        return promoted

    # ---- read-only snapshots ----
    def enrolled(self) -> Set[str]:
        with self._lock:
            return set(self._enrolled)

    def waitlist(self) -> List[str]:
        with self._lock:
            return list(self._waitlist)
