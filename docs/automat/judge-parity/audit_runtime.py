"""Audit actual tool use/advertisement in private original-judge SDK messages.

This is a post-hoc observational audit, not operating-system access control.
It writes no account connector names or full command contents to public output.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

INTENDED = {'Read', 'Glob', 'Grep', 'Bash', 'ToolSearch', 'mcp__evaluation__submit_evaluation'}
NETWORK_OR_WRITE = re.compile(r'\b(?:curl|wget|scp|sftp|ssh|sendmail|osascript)\b|\bgit\s+push\b|\b(?:pip|npm|uv)\s+(?:install|add|publish)\b|\.(?:write_text|write_bytes|send_message|sendmail)\s*\(', re.I)


def hash_value(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def audit(work):
    rows = []
    for file in sorted(work.glob('runs/*/sdk-messages.jsonl')):
        case = file.parent.name
        events = [json.loads(s) for s in file.read_text().splitlines()]
        tools, init, out_of_scope, bash = [], [], [], []
        roots = [(work / 'claim').resolve(), (work / 'submissions' / case).resolve()]
        for event in events:
            if event.get('subtype') == 'init':
                data = event.get('data', {})
                advertised = sorted(data.get('tools', []))
                connectors = sorted(s.get('name', '') for s in data.get('mcp_servers', []) if s.get('source') != 'sdk')
                init.append({'claude_code_version': data.get('claude_code_version'),
                             'configured_model': data.get('model'),
                             'advertised_tool_names_sha256': hash_value(advertised),
                             'extra_native_tool_names': sorted(set(advertised)-INTENDED),
                             'account_connector_count': len(connectors),
                             'account_connector_names_sha256': hash_value(connectors)})
            for block in event.get('content', []) if isinstance(event.get('content'), list) else []:
                if not isinstance(block, dict) or not block.get('name'):
                    continue
                name = block['name']; tools.append(name); value = block.get('input') or {}
                if name in ('Read', 'Glob', 'Grep'):
                    target = value.get('file_path') if name == 'Read' else value.get('path', str(roots[1]))
                    if isinstance(target, str):
                        path = Path(target)
                        path = path.resolve() if path.is_absolute() else (roots[1]/path).resolve()
                        if not any(path == root or root in path.parents for root in roots):
                            out_of_scope.append({'tool': name, 'path_sha256': hash_value(target)})
                if name == 'Bash':
                    command = value.get('command', '')
                    bash.append({'command_sha256': hash_value(command),
                                 'network_or_write_token_detected': bool(NETWORK_OR_WRITE.search(command))})
        rows.append({'case': case, 'initialization': init, 'tool_counts': dict(Counter(tools)),
                     'unapproved_tool_calls': sorted(set(tools)-INTENDED),
                     'native_read_scope_violations': out_of_scope, 'bash_commands': bash,
                     'private_messages_sha256': hashlib.sha256(file.read_bytes()).hexdigest()})
    return {'schema_version': 1, 'scope': 'actual tool-use and runtime-advertisement audit',
            'cases': rows, 'not_hermetic': True,
            'limitation': 'Read paths and obvious command tokens are audited; this does not formally prove arbitrary Bash had no other side effects or enforce pre-execution denial'}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work-dir', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args(); a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(audit(a.work_dir.resolve()), indent=2, sort_keys=True)+'\n')
