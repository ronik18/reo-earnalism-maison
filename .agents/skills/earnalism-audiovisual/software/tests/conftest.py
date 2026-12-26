"""The no-spend guard applies to every test_make* module (design: no network, no spend in the make tests)."""
import pytest

from tests._makeharness import network_blocked


@pytest.fixture(autouse=True)
def _no_network_in_make_tests(request):
    if request.module.__name__.rsplit(".", 1)[-1].startswith("test_make"):
        with network_blocked():
            yield
    else:
        yield


class _NoR2:
    """The R2 object API opener every test gets unless it binds its own fake (tests.test_modal_requests.FakeR2):
    in a session whose proxy adds the R2 credential, modal_requests.default_opener reaches the real private bucket."""

    def open(self, req, timeout=None):
        raise AssertionError(f"a test reached R2: {req.get_method()} {req.full_url}; bind "
                             "tests.test_modal_requests.FakeR2 to modal_requests.default_opener")


@pytest.fixture(autouse=True)
def _no_real_r2(monkeypatch):
    from eav import modal_requests
    monkeypatch.setattr(modal_requests, "default_opener", lambda: _NoR2())
    yield


@pytest.fixture(autouse=True)
def _no_real_provider_ledger(monkeypatch, tmp_path_factory):
    """`modal-request --backend runpod` counts the pilot envelope on the provider ledger. No test may reach the real
    docs/media-studio/spend/provider-ledger.jsonl: every test gets an empty temporary one (refuses, no receipt) unless
    it points the variables at a seeded one (tests/test_runpod_envelope.py `seed_envelope`)."""
    d = tmp_path_factory.mktemp("provider-ledger")
    monkeypatch.setenv("EAV_PROVIDER_LEDGER", str(d / "provider-ledger.jsonl"))
    yield


@pytest.fixture(autouse=True)
def _no_leaked_stop_timers():
    """A test that runs a job notebook's clock cell arms its hard stop: a daemon threading.Timer for the job's reserved
    seconds, whose function is the cell's `_hard_stop`. Left alive it fires inside whatever test the same worker is
    running once the suite has taken that long, prints into that test's captured output and calls its fake runtime
    (seen in CI as "could not record the session seconds" inside an unrelated test). Cancel every such timer after
    each test; a timer of any other name is left alone."""
    yield
    import threading
    for t in threading.enumerate():
        if isinstance(t, threading.Timer) and getattr(getattr(t, "function", None), "__name__", "") == "_hard_stop":
            t.cancel()
