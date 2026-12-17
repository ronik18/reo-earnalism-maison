"""Independent acceptance of the standing Gemini QA authority.

Exercises public run/reserve/settle behavior against the existing synthetic
transport and temporary ledger fixtures; never sends a provider request.
"""
from datetime import datetime, timezone

import pytest

from eav import gemini_review as gr
from eav import provider_spend as ps
from tests.test_gemini_review import Env, Fake, HYDROGEN, LITE, claims_packet


def test_selected_model_is_part_of_cached_review_identity(tmp_path, monkeypatch):
    env = Env(tmp_path)
    env.baseline()
    env.hydrogen()
    fake = Fake()
    monkeypatch.setattr(gr, 'TRANSPORT', fake)
    packet = claims_packet(tmp_path / 'packet')
    first = gr.run(packet, tmp_path / 'out', ledger=env.ledger, policy_path=env.policy_path)
    assert first[0] == 0
    second = gr.run(packet, tmp_path / 'out', model=HYDROGEN,
                    ledger=env.ledger, policy_path=env.policy_path)
    # Refusing a conflicting output folder is safe; silently returning another model is not.
    assert second[0] != 0 or second[1]['model'] == HYDROGEN


def test_distinct_agent_ids_reuse_same_artifact_rubric_model(tmp_path, monkeypatch):
    env = Env(tmp_path)
    env.baseline()
    fake = Fake()
    monkeypatch.setattr(gr, 'TRANSPORT', fake)
    packet = claims_packet(tmp_path / 'packet')
    first = gr.run(packet, tmp_path / 'claude-out', ledger=env.ledger, policy_path=env.policy_path)
    assert first[0] == 0
    second_packet = claims_packet(tmp_path / 'codex-packet',
                                  review_id='same-semantic-review-from-codex')
    second = gr.run(second_packet, tmp_path / 'codex-out',
                    ledger=env.ledger, policy_path=env.policy_path)
    assert second[0] == 0
    assert len(fake.calls) == 1, 'Different agent IDs must not duplicate the same semantic review'
    assert gr.check(tmp_path / 'claude-out' / 'result.json', env.ledger, env.policy_path) == []


def _expiry_env(tmp_path, expiry):
    env = Env(tmp_path)
    env.policy['providers']['gemini']['models'][LITE]['price_read']['valid_through'] = expiry
    env.save()
    return env, ps.load_policy(env.policy_path)


def _reserve_at(env, policy, when):
    baseline = ps.record_month(env.ledger, policy, provider='gemini', project='earnalism',
                              month=when.strftime('%Y-%m'), baseline_usd='0',
                              read_at=when.isoformat(), source='synthetic acceptance fixture', now=when)
    assert baseline['ok']
    before = env.ledger.read_bytes()
    answer = ps.reserve(env.ledger, policy, provider='gemini', project='earnalism',
                        request_id='dated-price', attempt=1, model=LITE, model_version='fixture',
                        candidate_sha256='a' * 64, source_sha256='b' * 64,
                        request={'input_tokens': {'audio': 100}, 'max_output_tokens': 0},
                        readiness=env.receipt, now=when)
    return answer, before


def test_promotional_price_refuses_at_next_utc_year_without_appending(tmp_path):
    env, policy = _expiry_env(tmp_path, '2026-12-31')
    answer, before = _reserve_at(env, policy, datetime(2027, 1, 1, tzinfo=timezone.utc))
    assert answer['verdict'] == 'refused'
    assert env.ledger.read_bytes() == before


def test_final_valid_utc_day_can_reserve_and_later_settle(tmp_path):
    env, policy = _expiry_env(tmp_path, '2026-12-31')
    answer, _ = _reserve_at(env, policy, datetime(2026, 12, 31, 23, 59, 59, tzinfo=timezone.utc))
    assert answer['verdict'] != 'refused'
    settled = ps.settle(env.ledger, policy, answer['key'], outcome='ok',
                        usage={'input_tokens': {'audio': 100}, 'output_tokens': 0},
                        now=datetime(2027, 1, 1, tzinfo=timezone.utc))
    assert settled['ok'], 'A later price expiry must not prevent settling an existing reservation'


@pytest.mark.parametrize('expiry', ['', 'invalid', '2026-13-01', False])
def test_malformed_expiry_fails_before_reservation(tmp_path, expiry):
    env, policy = _expiry_env(tmp_path, expiry)
    answer, before = _reserve_at(env, policy, datetime(2026, 12, 17, tzinfo=timezone.utc))
    assert answer['verdict'] == 'refused'
    assert env.ledger.read_bytes() == before
