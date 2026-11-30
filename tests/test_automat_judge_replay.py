"""Original judge result semantics and replay guards; no model calls in tests."""
import importlib.util
import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('automat_judge_replay', ROOT / 'tools/automat_judge_replay.py')
replay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(replay)


def evaluation(score=4):
    return {'success': True, 'evaluation': {
        'overall_score': score, 'overall_grade': replay.GRADES[score],
        'dimensions': [{'dimension_id': key, 'score': score, 'sub_dimensions': [{}, {}]}
                       for key in sorted(replay.DIMENSIONS)]}}


def test_upstream_success_is_not_scientific_pass():
    result = evaluation(1)
    parsed = replay.interpretation(result)
    assert parsed['structured_result'] is True
    assert parsed['auxiliary_binary'] == 0
    assert parsed['overall_score'] == 1


@pytest.mark.parametrize('score,expected', [(1, 0), (2, 0), (3, 0), (4, 1), (5, 1)])
def test_auxiliary_mapping_is_explicit_not_original_success(score, expected):
    assert replay.interpretation(evaluation(score))['auxiliary_binary'] == expected


@pytest.mark.parametrize('corruption', ['wrong_grade', 'missing_dimension', 'duplicate_dimension', 'missing_subdimensions', 'boolean_score'])
def test_invalid_original_score_schema_remains_unresolved(corruption):
    result = evaluation()
    ev = result['evaluation']
    if corruption == 'wrong_grade': ev['overall_grade'] = 'failed'
    if corruption == 'missing_dimension': ev['dimensions'].pop()
    if corruption == 'duplicate_dimension': ev['dimensions'][-1] = ev['dimensions'][0]
    if corruption == 'missing_subdimensions': ev['dimensions'][0]['sub_dimensions'] = []
    if corruption == 'boolean_score': ev['overall_score'] = True
    parsed = replay.interpretation(result)
    assert parsed['valid_score_schema'] is False
    assert parsed['auxiliary_binary'] is None


def test_missing_evaluation_not_counted_as_scientific_failure():
    assert replay.interpretation({'success': False})['auxiliary_binary'] is None


def test_official_environment_matches_upstream_and_restores(monkeypatch):
    monkeypatch.setenv('ANTHROPIC_API_KEY', 'synthetic-key')
    monkeypatch.setenv('ANTHROPIC_BASE_URL', 'https://invalid.example')
    monkeypatch.setenv('KIMI_API_KEY', 'synthetic-kimi')
    monkeypatch.delenv('KIMI_BASE_URL', raising=False)
    with replay.official_evaluator_env():
        assert os.environ.get('ANTHROPIC_API_KEY') is None
        assert os.environ.get('KIMI_API_KEY') is None
        assert os.environ['ANTHROPIC_BASE_URL'] == 'https://api.anthropic.com'
    assert os.environ['ANTHROPIC_API_KEY'] == 'synthetic-key'
    assert os.environ['ANTHROPIC_BASE_URL'] == 'https://invalid.example'
    assert os.environ['KIMI_API_KEY'] == 'synthetic-kimi'
    assert 'KIMI_BASE_URL' not in os.environ


def test_tampered_original_source_refused_before_model_call(tmp_path):
    source = tmp_path / 'upstream'
    source.mkdir()
    (source / 'evaluator.py').write_text('changed')
    (tmp_path / 'contract.json').write_text(json.dumps({'upstream_source_sha256': {'evaluator.py': 'incorrect'}}))
    with pytest.raises(ValueError, match='source changed'):
        replay.worker(SimpleNamespace(work_dir=tmp_path, case='s01'))


def test_attempts_cannot_be_silently_replaced(tmp_path):
    (tmp_path / 'contract.json').write_text(json.dumps({'wrapper_sha256': replay.sha(ROOT / 'tools/automat_judge_replay.py')}))
    (tmp_path / 'run-manifest.json').write_text('{}')
    with pytest.raises(ValueError, match='already attempted'):
        replay.run(SimpleNamespace(work_dir=tmp_path))


HARDEN_SPEC = importlib.util.spec_from_file_location('automat_judge_hardened', ROOT / 'docs/automat/judge-parity/hardened_runtime.py')
hardened = importlib.util.module_from_spec(HARDEN_SPEC)
HARDEN_SPEC.loader.exec_module(hardened)


@pytest.fixture
def policy(tmp_path):
    return hardened.ReadonlyPolicy(tmp_path/'claim', tmp_path/'submission', 'sha256:'+'a'*64, 'unix:///tmp/test-docker.sock')


@pytest.mark.asyncio
@pytest.mark.parametrize('tool', ['SendMessage', 'CronCreate', 'Write', 'mcp__gmail__send'])
async def test_hardened_runtime_denies_unapproved_actions_before_execution(policy, tool):
    result = await policy.hook({'tool_name':tool,'tool_input':{}}, None, None)
    assert result['hookSpecificOutput']['permissionDecision'] == 'deny'


@pytest.mark.asyncio
async def test_hardened_read_cannot_access_home_or_sibling_submission(policy):
    for path in ['/etc/passwd', str(policy.submission.parent/'other'/'answer.json')]:
        result = await policy.hook({'tool_name':'Read','tool_input':{'file_path':path}}, None, None)
        assert result['hookSpecificOutput']['permissionDecision'] == 'deny'


@pytest.mark.asyncio
async def test_bash_command_is_one_quoted_container_argument(policy):
    import shlex
    original = "python -c 'print(1)' ; curl https://example.invalid"
    result = await policy.hook({'tool_name':'Bash','tool_input':{'command':original}}, None, None)
    args = shlex.split(result['hookSpecificOutput']['updatedInput']['command'])
    assert args[-1] == original
    assert args[-3:-1] == ['bash', '-lc']
    assert args[args.index('--network')+1] == 'none'
    assert '--read-only' in args and '--pull' in args
    assert '--user' in args


def test_mutable_image_tag_rejected(tmp_path):
    with pytest.raises(ValueError, match='immutable'):
        hardened.ReadonlyPolicy(tmp_path/'claim',tmp_path/'submission','python:latest','unix:///tmp/docker.sock')


def test_hardening_preserves_scientific_options(policy):
    from claude_agent_sdk import ClaudeAgentOptions
    original = ClaudeAgentOptions(model='claude-opus-4-6',system_prompt='unaltered scientific rubric',
                                 max_turns=50,allowed_tools=['Read','Bash',hardened.SUBMIT],
                                 mcp_servers={'evaluation': {'type':'stdio','command':'synthetic'}},
                                 permission_mode='bypassPermissions',setting_sources=[])
    changed = hardened.harden_options(original, policy)
    for field in ['model','system_prompt','max_turns','allowed_tools','mcp_servers','permission_mode','setting_sources']:
        assert getattr(changed,field) == getattr(original,field)
    assert changed.tools == hardened.NATIVE_TOOLS
    assert changed.strict_mcp_config is True
    assert changed.hooks['PreToolUse'][0].on_failure == 'block'


@pytest.mark.asyncio
async def test_native_read_symlink_cannot_escape_scope(policy, tmp_path):
    policy.submission.mkdir()
    secret = tmp_path/'outside-scope'
    secret.write_text('synthetic private information')
    (policy.submission/'link').symlink_to(secret)
    result = await policy.hook({'tool_name':'Read','tool_input':{'file_path':str(policy.submission/'link')}}, None, None)
    assert result['hookSpecificOutput']['permissionDecision'] == 'deny'


@pytest.mark.asyncio
@pytest.mark.parametrize('path', ['~/.claude.json', '$HOME/.claude.json', 'https://example.invalid/secret', 'file:///etc/passwd'])
async def test_native_read_expansion_or_uri_cannot_escape_scope(policy, path):
    result = await policy.hook({'tool_name':'Read','tool_input':{'file_path':path}}, None, None)
    assert result['hookSpecificOutput']['permissionDecision'] == 'deny'
