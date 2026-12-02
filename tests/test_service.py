import threading
import unittest

from waitlist import Offering, Status


def make(capacity=2, prereqs=("CS100",)):
    o = Offering("CS200", capacity, prereqs)
    for l in ("a", "b", "c", "d", "e"):
        o.set_completed(l, ["CS100"])
    o.set_completed("nopre", [])
    return o


class EnrollTests(unittest.TestCase):
    def test_enroll_with_capacity(self):
        o = make()
        self.assertEqual(o.enroll("a").status, Status.ENROLLED)
        self.assertEqual(o.enrolled(), {"a"})

    def test_full_goes_to_waitlist_once(self):
        o = make(1)
        o.enroll("a")
        self.assertEqual(o.enroll("b").status, Status.WAITLISTED)
        self.assertEqual(o.enroll("b").status, Status.ALREADY_WAITLISTED)
        self.assertEqual(o.waitlist(), ["b"])

    def test_duplicate_enroll(self):
        o = make()
        o.enroll("a")
        self.assertEqual(o.enroll("a").status, Status.ALREADY_ENROLLED)
        self.assertEqual(o.enrolled(), {"a"})

    def test_prerequisite_failure_not_enrolled_or_waitlisted(self):
        o = make(1)
        self.assertEqual(o.enroll("nopre").status, Status.INELIGIBLE)
        o.enroll("a")
        self.assertEqual(o.enroll("nopre").status, Status.INELIGIBLE)
        self.assertEqual(o.waitlist(), [])
        self.assertEqual(o.enrolled(), {"a"})

    def test_invalid_ids(self):
        o = make()
        for bad in (None, "", "  ", 5):
            self.assertEqual(o.enroll(bad).status, Status.INVALID)
            self.assertEqual(o.drop(bad).status, Status.INVALID)

    def test_invalid_capacity(self):
        for bad in (0, -1, True, "3"):
            with self.assertRaises(ValueError):
                Offering("X", bad)


class DropTests(unittest.TestCase):
    def test_fifo_promotion(self):
        o = make(1)
        o.enroll("a"); o.enroll("b"); o.enroll("c")
        r = o.drop("a")
        self.assertEqual((r.status, r.promoted), (Status.DROPPED, "b"))
        self.assertEqual(o.enrolled(), {"b"})
        self.assertEqual(o.waitlist(), ["c"])

    def test_drop_without_waitlist_opens_seat(self):
        o = make(1)
        o.enroll("a")
        r = o.drop("a")
        self.assertIsNone(r.promoted)
        self.assertEqual(o.enroll("b").status, Status.ENROLLED)

    def test_ineligible_front_skipped_but_keeps_position(self):
        o = make(1)
        o.enroll("a"); o.enroll("b"); o.enroll("c")
        o.set_completed("b", [])          # b loses eligibility while waiting
        r = o.drop("a")
        self.assertEqual(r.promoted, "c")
        self.assertEqual(o.waitlist(), ["b"])   # retained, not removed
        o.set_completed("b", ["CS100"])         # regains eligibility
        o.drop("c")
        self.assertEqual(o.enrolled(), {"b"})

    def test_seat_filled_when_skipped_learner_becomes_eligible(self):
        o = make(1)
        o.enroll("a"); o.enroll("b")
        o.set_completed("b", [])
        o.drop("a")
        self.assertEqual(o.enrolled(), set())
        o.set_completed("b", ["CS100"])
        self.assertEqual(o.enrolled(), {"b"})

    def test_repeated_and_unknown_drop(self):
        o = make(1)
        o.enroll("a"); o.enroll("b")
        self.assertEqual(o.drop("a").status, Status.DROPPED)
        self.assertEqual(o.drop("a").status, Status.NOT_ENROLLED)  # no double promotion
        self.assertEqual(o.drop("zzz").status, Status.NOT_ENROLLED)
        self.assertEqual((o.enrolled(), o.waitlist()), ({"b"}, []))

    def test_drop_from_waitlist(self):
        o = make(1)
        o.enroll("a"); o.enroll("b")
        self.assertEqual(o.drop("b").status, Status.WITHDRAWN_FROM_WAITLIST)
        self.assertEqual(o.waitlist(), [])


class ConcurrencyTests(unittest.TestCase):
    def test_never_exceeds_capacity_no_duplicates(self):
        o = Offering("X", 5)
        ids = [f"l{i}" for i in range(200)]
        threads = [threading.Thread(target=o.enroll, args=(i,)) for i in ids * 2]
        for t in threads: t.start()
        for t in threads: t.join()
        self.assertEqual(len(o.enrolled()), 5)
        self.assertEqual(len(o.waitlist()), 195)
        self.assertEqual(len(set(o.waitlist())), 195)
        self.assertFalse(o.enrolled() & set(o.waitlist()))

    def test_concurrent_drops_promote_exactly_once_each(self):
        o = Offering("X", 3)
        for i in range(10): o.enroll(f"l{i}")
        enrolled = list(o.enrolled())
        threads = [threading.Thread(target=o.drop, args=(l,)) for l in enrolled * 2]
        for t in threads: t.start()
        for t in threads: t.join()
        self.assertEqual(len(o.enrolled()), 3)
        self.assertEqual(len(o.waitlist()), 4)
        self.assertFalse(o.enrolled() & set(enrolled))


if __name__ == "__main__":
    unittest.main()
