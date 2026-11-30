"""Execution-hardening candidate, NOT used for the four original sessions.

Keeps the original scientific prompt/model/rubric/MCP submission implementation.
Changes tool availability, filesystem visibility and Bash execution environment.
It must be separately frozen and validated before any inference is launched.
"""
from dataclasses import replace
from pathlib import Path
import shlex
import hashlib

NATIVE_TOOLS = ['Read', 'Glob', 'Grep', 'Bash', 'ToolSearch']
SUBMIT = 'mcp__evaluation__submit_evaluation'


class ReadonlyPolicy:
    def __init__(self, claim_dir, submission_dir, image, docker_host):
        self.claim = Path(claim_dir).resolve()
        self.submission = Path(submission_dir).resolve()
        if not (image.startswith('sha256:') or '@sha256:' in image):
            raise ValueError('Freeze a verified local image ID or immutable digest, not a tag')
        self.image, self.docker_host = image, docker_host
        self.container_label = hashlib.sha256((str(self.claim)+'|'+str(self.submission)).encode()).hexdigest()[:20]

    def within_evidence(self, value):
        if any(token in value for token in ('://', '$', '`')):
            return False
        path = Path(value).expanduser()
        if not path.is_absolute():
            path = self.submission / path
        path = path.resolve()
        return any(path == root or root in path.parents for root in (self.claim, self.submission))

    def bash(self, command):
        # shlex.join makes the entire model command one container-side argument;
        # shell metacharacters never execute in the host shell.
        args = ['docker', '--host', self.docker_host, 'run', '--rm', '--pull', 'never',
                '--network', 'none', '--read-only', '--cap-drop', 'ALL',
                '--security-opt', 'no-new-privileges', '--pids-limit', '64',
                '--memory', '1g', '--cpus', '1', '--user', '65534:65534',
                '--tmpfs', '/tmp:rw,noexec,nosuid,size=128m',
                '-e', 'PYTHONDONTWRITEBYTECODE=1',
                '-v', f'{self.claim}:{self.claim}:ro',
                '-v', f'{self.submission}:{self.submission}:ro',
                '--label', 'automat.judge.scope='+self.container_label,
                '-w', str(self.submission), self.image, 'bash', '-lc', command]
        return shlex.join(args)

    async def hook(self, request, tool_use_id, context):
        name = request.get('tool_name')
        value = request.get('tool_input') or {}
        decision = {'hookEventName': 'PreToolUse'}
        def deny(reason):
            decision.update(permissionDecision='deny', permissionDecisionReason=reason)
            return {'hookSpecificOutput': decision}
        if name not in {*NATIVE_TOOLS, SUBMIT}:
            return deny('Only evidence-reading tools and the original evaluation submission are permitted')
        if name == SUBMIT:
            decision['permissionDecision'] = 'allow'
        elif name == 'ToolSearch':
            if value.get('query') != 'select:' + SUBMIT:
                return deny('Only the original evaluation submission tool may be discovered')
            decision['permissionDecision'] = 'allow'
        elif name in ('Read', 'Glob', 'Grep'):
            target = value.get('file_path') if name == 'Read' else value.get('path', str(self.submission))
            if not isinstance(target, str) or not self.within_evidence(target):
                return deny('Read scope is limited to this claim and this one submission')
            if name == 'Glob':
                pattern = value.get('pattern', '')
                if (Path(pattern).is_absolute() or '..' in Path(pattern).parts
                        or pattern.startswith('~') or any(token in pattern for token in ('://', '$', '`'))):
                    return deny('Glob cannot escape its approved evidence root')
            decision['permissionDecision'] = 'allow'
        elif name == 'Bash':
            command = value.get('command')
            if not isinstance(command, str):
                return deny('Missing shell command')
            decision.update(permissionDecision='allow',
                            updatedInput={**value, 'command': self.bash(command)})
        return {'hookSpecificOutput': decision}


def harden_options(original, policy):
    from claude_agent_sdk import HookMatcher
    # Explicit --tools scopes availability; --allowedTools alone only governs
    # permission behavior in the audited modern CLI and exposed extra tools.
    return replace(original, tools=NATIVE_TOOLS, strict_mcp_config=True,
                   hooks={'PreToolUse': [HookMatcher(hooks=[policy.hook], on_failure='block')]})
