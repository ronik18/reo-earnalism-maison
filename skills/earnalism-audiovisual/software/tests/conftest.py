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
