"""No-network acceptance and sanitization regressions."""
import copy
import importlib.util
import json
from pathlib import Path
import unittest

SOURCE = Path(__file__).with_name('attribute-replay.py')
SPEC = importlib.util.spec_from_file_location('attribute_replay_under_test', SOURCE)
REPLAY = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(REPLAY)


def capture():
    responses = []
    for call in REPLAY.plan()['calls']:
        value = {'attributes': [{'selector': selector, 'attribute': attribute, 'values': values}
                                for selector, attribute, values in REPLAY.EXPECTED[call['request_id']]],
                 'metadata': {'url': REPLAY.TARGET, 'sourceURL': REPLAY.TARGET, 'statusCode': 200,
                              'language': 'en', 'og:title': REPLAY.TITLE, 'authorization': 'secret-sentinel'},
                 'rawHtml': 'secret-sentinel', 'unknown': 'secret-sentinel'}
        response = {'content': [{'type': 'text', 'text': json.dumps(value)}], 'structuredContent': None, 'isError': False}
        responses.append({**call, 'response': response})
    return {'responses': responses}


class AttributeReplayTests(unittest.TestCase):
    def test_plan_preserves_original_remote_tool_and_recorded_argument_hashes(self):
        calls = REPLAY.plan()['calls']
        self.assertEqual([call['request_id'] for call in calls], ['Q048', 'Q050'])
        self.assertEqual(calls[0]['arguments_sha256_canonical'], 'c0939ea67f6ee6890fb2105a49768c4849f2a2b693ae5fbecda95dc03853b49a')
        self.assertEqual(calls[1]['arguments_sha256_canonical'], '723f09160e07ee6e8d2f3901f888be66e81c8a69459c8d32adccd11b0cb3f28e')
        self.assertTrue(all(call['tool'] == REPLAY.TOOL for call in calls))

    def test_successful_capture_keeps_only_requested_public_attributes_and_allowlisted_metadata(self):
        result = REPLAY.sanitize_capture(capture())
        self.assertEqual(result['status'], 'passed')
        self.assertNotIn('secret-sentinel', json.dumps(result))
        self.assertFalse(result['network_used_by_this_utility'])

    def test_original_missing_head_values_are_a_failure(self):
        sample = capture()
        value = json.loads(sample['responses'][0]['response']['content'][0]['text'])
        value['attributes'][1]['values'] = []
        value['attributes'][2]['values'] = []
        sample['responses'][0]['response']['content'][0]['text'] = json.dumps(value)
        result = REPLAY.sanitize_capture(sample)
        self.assertEqual(result['status'], 'failed')
        self.assertFalse(result['records'][0]['checks']['attributes_exact'])

    def test_changed_arguments_or_translated_api_tool_cannot_be_reported_as_exact_success(self):
        for change in ('arguments', 'tool'):
            sample = capture()
            if change == 'arguments':
                sample['responses'][0]['arguments'] = {**sample['responses'][0]['arguments'], 'maxAge': 0}
            else:
                sample['responses'][0]['tool'] = 'translated_API_request'
            self.assertEqual(REPLAY.sanitize_capture(sample)['status'], 'failed')

    def test_structured_content_and_json_rpc_result_envelope_are_supported(self):
        sample = capture()
        original = sample['responses'][0]['response']
        original['structuredContent'] = json.loads(original['content'][0]['text'])
        original['content'] = []
        sample['responses'][0]['response'] = {'jsonrpc': '2.0', 'id': 1, 'result': original}
        self.assertEqual(REPLAY.sanitize_capture(sample)['status'], 'passed')

    def test_non_json_error_response_does_not_echo_raw_text(self):
        sample = capture()
        sample['responses'][0]['response'] = {'isError': True, 'content': [{'type': 'text', 'text': 'secret-sentinel'}]}
        result = REPLAY.sanitize_capture(sample)
        self.assertEqual(result['status'], 'failed')
        self.assertNotIn('secret-sentinel', json.dumps(result))

    def test_missing_duplicate_or_reordered_calls_fail_closed(self):
        for responses in [capture()['responses'][:1], list(reversed(capture()['responses'])),
                          [capture()['responses'][0], copy.deepcopy(capture()['responses'][0])]]:
            with self.assertRaises(REPLAY.ReplayError):
                REPLAY.sanitize_capture({'responses': responses})


if __name__ == '__main__':
    unittest.main()
