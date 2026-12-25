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


# Only the pre-existing synthetic CLI fixtures and their consumers receive
# test-only classification. Unlisted suites keep the production default.
_LEGACY_FIXTURES = frozenset("""
test_adherence test_adopt test_analytics test_benchmark test_bookseries test_calibrate test_cast
test_checkline test_choose_apply test_choose_cli test_choose_decide test_choose_evidence
test_choose_policy test_choose_request test_chunks test_claims test_cli test_cliptouch
test_colab_cli_job test_colab_jobs test_compose test_critique_loop test_defectmap test_edit
test_eleven_import test_episodes test_evolve test_exchange test_expressive test_facegate
test_film test_film_colab test_film_consumers test_film_jobs test_film_score_cli
test_filmestimate test_fix_guard test_glide test_hosted test_identitygate test_langedit
test_langtext test_make test_make_cli test_make_golden test_make_inputs_flow
test_make_langs_flow test_make_narration_flow test_make_p6_closing test_make_p6_quote
test_make_p6_reprice test_make_pilot test_make_pilot_text test_make_review_flow
test_make_sources test_makeinputs test_makequote test_makereview test_makestate
test_media_resume test_mediastore test_mix test_modal_kinds test_modal_ledger
test_modal_requests test_modal_run test_monthplan test_motiongate test_narration_bundle
test_narrbudget test_narrloop test_orchestrate test_p3_characterization test_p4_characterization
test_p5_characterization test_packaging test_pilot_fixture test_qc test_quality
test_rebase_source test_redo_units test_reel test_reel_still test_reference_gates test_refsheets
test_retention test_retouch test_retouch_fill test_rubric_items test_runpod test_scene_voice_cli
test_season test_series test_seriespack test_sheets_job test_shotlint_reference test_shotplan
test_shotscore_flow test_sketch test_sketch_reveal test_social test_soundcues test_sourcerights
test_spendcheck test_title_literals test_touchup test_treatment test_voicecheck
test_voicecheck_eleven
""".split())


@pytest.fixture(scope="module", autouse=True)
def _label_private_source_fixtures(request):
    """Existing synthetic CLI fixtures exercise the older, noncommercial pipeline.

    Classify only temporary exports that carry no use classification. Don't mock
    any guard, trusted pin, ledger or production check. Keep the real defaults
    for tests of asset policy, including unmarked production inputs.
    """
    from pathlib import Path
    from tempfile import gettempdir

    if request.module.__name__.split(".")[-1] not in _LEGACY_FIXTURES:
        yield
        return
    from eav import cli
    validate = cli._validate_export
    temp = Path(gettempdir()).resolve()

    def classified(path):
        data = validate(path)
        root = Path(path).resolve()
        if (root.is_relative_to(temp) and not root.is_relative_to(Path(__file__).resolve().parents[1])
                and not {"commercial", "private_test", "rights_preflight"}.intersection(data)):
            return dict(data, private_test=True)
        return data

    # Class and module fixtures can create their records before a function
    # fixture runs. Keep this temporary classification scoped to their module.
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(cli, "_validate_export", classified)
        yield
