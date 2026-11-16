#!/usr/bin/env python3
"""Prepare exact remote attribute calls and sanitize their captured MCP results.

This utility never opens a network connection or invokes a tool. An authorized
connector caller executes the emitted plan after deployment, then supplies a
capture containing the actual tool name, arguments and response for each call.
"""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
LEDGER = ROOT.parents[1] / 'docs/verification/exact-replay-2026-11-16/supplied-complete-test-requests.json'
TOOL = 'mcp__codex_apps__dharmesh_firecrawl_local_web_attributes'
IDS = ('Q048', 'Q050')
TARGET = 'https://docs.python.org/3/tutorial/appetite.html'
TITLE = '1. Whetting Your Appetite'
NEXT = 'https://docs.python.org/3/tutorial/interpreter.html'
EXPECTED = {
    'Q048': [('html', 'lang', ['en']), ('meta[property="og:title"]', 'content', [TITLE]),
             ('link[rel="canonical"]', 'href', [TARGET])],
    'Q050': [('html', 'lang', ['en']), ('a[accesskey="N"]', 'href', [NEXT]),
             ('meta[property="og:title"]', 'content', [TITLE])],
}
MAX_CAPTURE = 2 * 1024 * 1024


class ReplayError(Exception):
    """Constant error codes only; do not echo untrusted captured content."""


def digest(value):
    encoded = json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()
    return hashlib.sha256(encoded).hexdigest()


def plan(ledger_path=LEDGER):
    ledger = json.loads(Path(ledger_path).read_text())
    catalogue = {item['request_id']: item for item in ledger['request_catalogue']}
    calls = []
    for identifier in IDS:
        item = catalogue[identifier]
        arguments = item['arguments']
        if item.get('provider') != 'local' or item.get('replay_tool_name') != TOOL:
            raise ReplayError('ledger_tool_mismatch')
        expected_selectors = [{'selector': selector, 'attribute': attribute}
                              for selector, attribute, _ in EXPECTED[identifier]]
        if arguments != {'url': TARGET, 'selectors': expected_selectors}:
            raise ReplayError('ledger_arguments_mismatch')
        if digest(arguments) != item['arguments_sha256_canonical']:
            raise ReplayError('ledger_hash_mismatch')
        calls.append({'request_id': identifier, 'tool': TOOL, 'arguments': arguments,
                      'arguments_sha256_canonical': item['arguments_sha256_canonical']})
    return {'version': 1, 'execution': 'Original remote MCP tool calls; no API translation.',
            'network_used_by_this_utility': False, 'calls': calls}


def payload(response):
    if not isinstance(response, dict):
        raise ReplayError('invalid_tool_response')
    if isinstance(response.get('result'), dict):
        response = response['result']
    structured = response.get('structuredContent')
    if isinstance(structured, dict):
        return response, structured
    for block in response.get('content', []):
        if isinstance(block, dict) and block.get('type') == 'text':
            try:
                value = json.loads(block.get('text', ''))
            except (ValueError, TypeError):
                continue
            if isinstance(value, dict):
                return response, value
    raise ReplayError('missing_json_tool_payload')


def sanitize_capture(capture, original_plan=None):
    original_plan = original_plan or plan()
    calls = {call['request_id']: call for call in original_plan['calls']}
    records = capture.get('responses') if isinstance(capture, dict) else None
    if not isinstance(records, list) or len(records) != len(IDS):
        raise ReplayError('capture_requires_two_original_calls')
    if [record.get('request_id') for record in records if isinstance(record, dict)] != list(IDS):
        raise ReplayError('capture_ids_or_order_mismatch')
    sanitized = []
    for record in records:
        identifier = record['request_id']
        original = calls[identifier]
        checks = {
            'original_tool_name': record.get('tool') == original['tool'],
            'original_argument_hash': digest(record.get('arguments')) == original['arguments_sha256_canonical'],
        }
        result = {'request_id': identifier, 'tool': record.get('tool') if record.get('tool') == TOOL else 'unexpected_tool',
                  'arguments': original['arguments'], 'arguments_sha256_canonical': original['arguments_sha256_canonical'],
                  'checks': checks}
        try:
            envelope, value = payload(record.get('response'))
            document = value.get('data') if isinstance(value.get('data'), dict) else value
            metadata = document.get('metadata') if isinstance(document.get('metadata'), dict) else {}
            attributes = document.get('attributes')
            clean_attributes = []
            if isinstance(attributes, list) and len(attributes) <= 10:
                for field in attributes:
                    if not isinstance(field, dict):
                        continue
                    key = (field.get('selector'), field.get('attribute'))
                    permitted = {(selector, attribute) for selector, attribute, _ in EXPECTED[identifier]}
                    values = field.get('values')
                    if key in permitted and isinstance(values, list) and len(values) <= 10 and all(
                            isinstance(item, str) and len(item) <= 2048 for item in values):
                        clean_attributes.append({'selector': key[0], 'attribute': key[1], 'values': values})
            expected = [{'selector': selector, 'attribute': attribute, 'values': values}
                        for selector, attribute, values in EXPECTED[identifier]]
            checks.update(attribute_contract=isinstance(attributes, list) and len(attributes) == len(expected),
                          tool_not_error=envelope.get('isError') is not True,
                          target_http_200=metadata.get('statusCode') == 200,
                          target_url_unchanged=metadata.get('url') == TARGET,
                          attributes_exact=clean_attributes == expected,
                          head_matches_metadata=metadata.get('og:title') == TITLE)
            result['attributes'] = clean_attributes
            result['metadata'] = {key: metadata[key] for key in
                                  ('statusCode', 'url', 'sourceURL', 'language', 'og:title')
                                  if key in metadata and isinstance(metadata[key], (str, int))}
        except ReplayError as exc:
            result['code'] = str(exc)
            checks['valid_response_shape'] = False
        result['status'] = 'passed' if all(checks.values()) else 'failed'
        sanitized.append(result)
    return {'version': 1, 'timestamp_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
            'scope': 'Exact Q048/Q050 remote-tool acceptance; no API translation or performance claim.',
            'status': 'passed' if all(record['status'] == 'passed' for record in sanitized) else 'failed',
            'network_used_by_this_utility': False, 'records': sanitized}


def read_capture(path):
    if path == '-':
        raw = sys.stdin.buffer.read(MAX_CAPTURE + 1)
    else:
        with Path(path).open('rb') as source:
            raw = source.read(MAX_CAPTURE + 1)
    if len(raw) > MAX_CAPTURE:
        raise ReplayError('capture_size_limit')
    return json.loads(raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='operation', required=True)
    prepare = commands.add_parser('plan', help='Emit original tool names, arguments and verified hashes; no network')
    prepare.add_argument('--output')
    sanitize = commands.add_parser('sanitize', help='Validate and sanitize captured remote-tool responses; no network')
    sanitize.add_argument('--input', required=True, help='Capture JSON path or - for stdin')
    sanitize.add_argument('--output', required=True)
    args = parser.parse_args()
    if args.operation == 'plan':
        result = plan()
        text = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
        if args.output:
            Path(args.output).write_text(text)
        else:
            print(text, end='')
        return 0
    result = sanitize_capture(read_capture(args.input))
    Path(args.output).write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'scope': 'exact-attribute-replay', 'status': result['status'], 'calls': len(result['records'])}))
    return 0 if result['status'] == 'passed' else 1


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ReplayError, OSError, ValueError, KeyError, TypeError):
        print('Exact attribute replay validation failed; no network was used.', file=sys.stderr)
        raise SystemExit(1)
