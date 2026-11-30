"""Unavailable providers cannot create hard tasks or consume scientific slots."""
import pytest

from harbor_master import ledger, tasks
from harbor_master.backends.base import TrialResult, Unreachable
from harbor_master.core import config as config_mod
from harbor_master.engine import Session
from harbor_master.engine.stages import stage_difficulty, stage_worker, trial
from harbor_master.engine.state import CellState


def result(error='', passed=False, cost=0.2):
    return TrialResult(passed, float(passed), 10, 2, cost, 1, error=error)


async def test_error_attempts_are_preserved_but_only_valid_trial_fills_slot(session):
    task = tasks.load_benchmark(session.benches['demo-bench'].path, 'demo-bench')[0]
    results = iter([result('provider temporarily unavailable'), result(passed=True)])
    async def run():
        return next(results)
    event = await trial(session, task, 'difficulty', 'a', 'm', 0, run)
    history = [e for e in session.ledger.events if e['type'] == 'trial']
    assert len(history) == 2 and history[0]['error'] and not history[1]['error']
    assert sum(e['cost'] for e in history) == pytest.approx(.4)
    assert ledger.duplicate_key(history[0]) is None
    assert session.ledger.trial(task.digest, 'a', '', 'm', 0) == event
    state = ledger.fold(history)[task.task_id]
    assert state.trials == state.passes == 1 and state.cost == pytest.approx(.4)


@pytest.mark.parametrize('stage', ['worker', 'difficulty'])
async def test_unresolved_infrastructure_never_records_a_pass_rate_or_worker_clearance(session, stage):
    task = tasks.load_benchmark(session.benches['demo-bench'].path, 'demo-bench')[0]
    task.has_solution = True
    async def broken(*args, **kwargs):
        return result('provider permission denied')
    session.backend.run_trial = broken
    fn = stage_worker if stage == 'worker' else stage_difficulty
    with pytest.raises(Unreachable):
        await fn(session, CellState(1, task=task), task, 0)
    assert not any(e['type'] == 'decision' and e.get('gate') in ('pass_rate', 'worker_solve')
                   for e in session.ledger.events)
    errors = [e for e in session.ledger.events if e['type'] == 'trial']
    assert errors and all(e['error'] and not e['valid_opportunity'] for e in errors)


async def test_valid_failed_trials_still_establish_difficulty(session):
    task = tasks.load_benchmark(session.benches['demo-bench'].path, 'demo-bench')[0]
    task.has_solution = True
    async def failed(*args, **kwargs):
        return result()
    session.backend.run_trial = failed
    assert await stage_difficulty(session, CellState(1, task=task), task, 0) == ('ok', '')
    decision = session.ledger.decision(task.digest, 'difficulty', 'pass_rate', session.protocol)
    assert decision['outcome'] == 'pass' and decision.get('passes', 0) == 0


async def test_next_run_retries_invalid_slot_but_reuses_valid_slots(session, workspace, ident):
    task = tasks.load_benchmark(session.benches['demo-bench'].path, 'demo-bench')[0]
    async def unavailable():
        return result('provider unavailable')
    first = await trial(session, task, 'difficulty', 'a', 'm', 0, unavailable)
    assert first['error'] and session.ledger.trial(task.digest, 'a', '', 'm', 0) is None
    session.ledger.reload()
    assert session.ledger.trial(task.digest, 'a', '', 'm', 0) is None
    async def available():
        return result(passed=True)
    valid = await trial(session, task, 'difficulty', 'a', 'm', 0, available)
    assert valid['passed'] and session.ledger.trial(task.digest, 'a', '', 'm', 0) == valid
    assert ledger.verify(workspace) == []


async def test_unexpected_chain_cancellation_cannot_keep_zero_trial_task(session):
    import asyncio
    task = tasks.load_benchmark(session.benches['demo-bench'].path, 'demo-bench')[0]
    task.has_solution = True
    async def cancelled(*args, **kwargs):
        raise asyncio.CancelledError
    session.backend.run_trial = cancelled
    with pytest.raises(asyncio.CancelledError):
        await stage_difficulty(session, CellState(1, task=task), task, 0)
    assert session.ledger.decision(task.digest, 'difficulty', 'pass_rate', session.protocol) is None


@pytest.mark.parametrize('stage,purpose,gate', [('worker', 'cheap_solve', 'worker_solve'), ('difficulty', 'difficulty', 'pass_rate')])
async def test_legacy_false_hardness_cache_requires_reaudit(session, stage, purpose, gate):
    task = tasks.load_benchmark(session.benches['demo-bench'].path, 'demo-bench')[0]
    task.has_solution = True
    session.record(task.benchmark, 'trial', task, purpose=purpose, agent='a', model='m', trial_index=0,
                   passed=False, error='provider unavailable', cost=.2)
    old = session.record(task.benchmark, 'decision', task, stage=stage, gate=gate, tier='code',
                         value='legacy false hardness', outcome='pass', trials=1)
    fn = stage_worker if stage == 'worker' else stage_difficulty
    with pytest.raises(Unreachable, match='re-audit'):
        await fn(session, CellState(1, task=task), task, 0)
    # The historical signed outcome is preserved; the new execution refuses it.
    assert session.ledger.decision(task.digest, stage, gate, session.protocol) == old
