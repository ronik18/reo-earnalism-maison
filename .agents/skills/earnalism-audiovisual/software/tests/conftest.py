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
