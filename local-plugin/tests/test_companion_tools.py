import importlib.util
from pathlib import Path
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1] / 'lib/local_tools.py'
spec = importlib.util.spec_from_file_location('local_companions_test', SOURCE)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class CompanionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.calls = []
        self.answer = {'success': True, 'data': {'attributes': [{'selector': '#facts', 'attribute': 'data-count', 'values': ['42']}], 'metadata': {'sourceURL': 'https://example.com/page'}, 'markdown': 'This must be omitted from attribute output.'}}

        def request(method, path, payload=None, timeout=20):
            self.calls.append((method, path, payload, timeout))
            if isinstance(self.answer, Exception):
                raise self.answer
            return self.answer

        self.tools = module.LocalTools(Path(self.temp.name), {}, request)

    def tearDown(self):
        self.temp.cleanup()

    def attributes(self, **changes):
        args = {'url': 'https://example.com/page#section', 'selectors': [{'selector': '#facts', 'attribute': 'data-count'}]}
        args.update(changes)
        return self.tools.call('local_web_attributes', args)

    def test_attributes_fixed_endpoint_and_output(self):
        result = self.attributes()
        self.assertEqual(set(result), {'attributes', 'metadata'})
        self.assertEqual(result['attributes'][0]['values'], ['42'])
        method, path, payload, timeout = self.calls[0]
        self.assertEqual((method, path, timeout), ('POST', '/v2/scrape', 20))
        self.assertEqual(payload, {'url': 'https://example.com/page', 'formats': [{'type': 'attributes', 'selectors': [{'selector': '#facts', 'attribute': 'data-count'}]}], 'maxAge': 0, 'timeout': 15000})
        self.assertFalse((Path(self.temp.name) / 'monitors.sqlite3').exists())

    def test_attributes_empty_result_is_valid(self):
        self.answer['data']['attributes'] = []
        self.assertEqual(self.attributes()['attributes'], [])

    def test_invalid_selectors_fail_before_any_request(self):
        for selectors in [None, [], [{}], [{'selector': '#x'}], [{'selector': '#x', 'attribute': 'id', 'script': 'bad'}], [{'selector': ' ', 'attribute': 'id'}], [{'selector': 'x' * 501, 'attribute': 'id'}], [{'selector': '#x', 'attribute': 'a' * 81}], [{'selector': '#x', 'attribute': 3}], [{'selector': '#x\n', 'attribute': 'id'}], [{'selector': '#x', 'attribute': 'id'}] * 11]:
            with self.subTest(selectors=selectors):
                with self.assertRaises(module.LocalToolError):
                    self.attributes(selectors=selectors)
        self.assertEqual(self.calls, [])

    def test_public_url_and_top_level_argument_checks(self):
        for url in ['http://127.0.0.1/', 'http://[::1]/', 'http://service.internal/', 'file:///etc/passwd', 'https://user:pass@example.com/']:
            with self.assertRaises(module.LocalToolError):
                self.attributes(url=url)
            with self.assertRaises(module.LocalToolError):
                self.tools.call('local_web_batch_scrape', {'urls': [url]})
        with self.assertRaises(module.LocalToolError):
            self.attributes(proxy='cloud')
        self.assertEqual(self.calls, [])

    def test_malformed_attribute_provider_response_fails(self):
        for answer in [{'success': False}, {'success': True, 'data': {'attributes': None}}, {'success': True, 'data': {'attributes': {}}}, {'success': True, 'data': {'attributes': [], 'metadata': []}}]:
            self.answer = answer
            with self.assertRaises(module.LocalToolError):
                self.attributes()

    def test_attribute_outage_has_one_local_attempt(self):
        self.answer = module.LocalToolError('Cannot reach local Firecrawl API')
        with self.assertRaises(module.LocalToolError):
            self.attributes()
        self.assertEqual(len(self.calls), 1)

    def test_batch_is_sequential_bounded_and_partial(self):
        active = []
        calls = []

        def request(method, path, payload=None, timeout=20):
            self.assertFalse(active)
            active.append(payload['url'])
            calls.append((method, path, payload, timeout))
            active.pop()
            if payload['url'].endswith('/blocked'):
                raise module.LocalToolError('Target denied access')
            return {'success': True, 'data': {'markdown': 'A' * 100001}}

        self.tools.request = request
        result = self.tools.call('local_web_batch_scrape', {'urls': ['https://example.com/ok', 'https://example.com/blocked']})
        self.assertEqual(result['status'], 'partial')
        self.assertEqual((result['completed'], result['failed']), (1, 1))
        self.assertEqual(result['execution'], 'sequential local scrapes')
        self.assertFalse(result['cloud_fallback'])
        self.assertEqual(len(result['documents'][0]['markdown']), 100000)
        self.assertTrue(result['documents'][0]['truncated'])
        self.assertEqual(result['documents'][0]['characters'], 100001)
        self.assertEqual(result['documents'][1]['status'], 'error')
        self.assertEqual([c[2]['url'] for c in calls], ['https://example.com/ok', 'https://example.com/blocked'])
        self.assertTrue(all((c[0], c[1], c[2]['timeout'], c[3]) == ('POST', '/v2/scrape', 15000, 20) for c in calls))
        self.assertFalse((Path(self.temp.name) / 'monitors.sqlite3').exists())

    def test_batch_validates_all_urls_before_request(self):
        for urls in [[], ['https://example.com/'] * 6, ['https://example.com/', 'http://localhost/']]:
            with self.assertRaises(module.LocalToolError):
                self.tools.call('local_web_batch_scrape', {'urls': urls})
        self.assertEqual(self.calls, [])

    def test_batch_empty_markdown_fails_and_duplicates_are_deduplicated(self):
        self.answer = {'success': True, 'data': {'markdown': '   '}}
        result = self.tools.call('local_web_batch_scrape', {'urls': ['https://example.com', 'https://example.com/']})
        self.assertEqual(result['status'], 'failed')
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(len(result['documents']), 1)


if __name__ == '__main__':
    unittest.main()
