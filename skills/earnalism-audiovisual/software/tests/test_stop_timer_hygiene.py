"""The suite's own hygiene: a notebook hard-stop timer armed by one test never survives into the next (tests/conftest.py)."""
import threading


def _live(name):
    return [t for t in threading.enumerate() if isinstance(t, threading.Timer) and t.is_alive()
            and getattr(getattr(t, "function", None), "__name__", "") == name and not t.finished.is_set()]


def _hard_stop():
    raise AssertionError("a leaked hard-stop timer fired")


def _other():
    pass


KEPT = []


def test_1_a_test_arms_a_hard_stop_and_another_timer():
    for fn in (_hard_stop, _other):
        t = threading.Timer(3600, fn)
        t.daemon = True
        t.start()
        if fn is _other:
            KEPT.append(t)
    assert len(_live("_hard_stop")) >= 1


def test_2_the_hard_stop_is_cancelled_and_the_other_timer_is_left_alone():
    assert _live("_hard_stop") == []
    assert KEPT and not KEPT[0].finished.is_set()
    KEPT[0].cancel()
