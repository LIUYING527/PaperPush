"""Offline publication checks. Run with Python 3.11: python -m unittest."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import fetch_papers as feed


def paper(key):
    return {'id': key, 'title': 'Example', 'abstract': 'Original abstract'}


class DailyEditionTests(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(contextlib.chdir(tmp))
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.enterContext(patch.object(feed.time, 'sleep'))
        self.enterContext(patch.object(feed, 'CATEGORIES', ['cs.AI', 'cs.LG']))
        self.enterContext(patch.object(feed, 'DEEPSEEK_API_KEY', 'offline-test'))
        self.fetch = self.enterContext(patch.object(feed, 'fetch_arxiv'))
        self.fetch.side_effect = [[paper('one')], [paper('two')]]
        self.post = self.enterContext(patch.object(feed.requests, 'post'))
        self.reply({'summary_zh': '摘要', 'summary_en': 'Summary',
                    'highlights_zh': ['亮点'], 'id': 'ignore-this'})
        self.out = Path('data') / f'{feed.date.today()}.json'

    def reply(self, result):
        self.post.return_value.json.return_value = {
            'choices': [{'message': {'content': json.dumps(result)}}]
        }

    def preserve_existing(self, count=1, error=SystemExit):
        self.out.parent.mkdir()
        original = json.dumps({'papers': [paper(str(i)) for i in range(count)]})
        self.out.write_text(original, encoding='utf-8')
        with self.assertRaises(error):
            feed.main()
        self.assertEqual(self.out.read_text(encoding='utf-8'), original)
        self.assertEqual(list(self.out.parent.iterdir()), [self.out])

    def test_empty_fetch_creates_no_file(self):
        self.fetch.side_effect = [TimeoutError(), []]
        with self.assertRaises(SystemExit):
            feed.main()
        self.assertFalse(self.out.exists())
        self.post.assert_not_called()

    def test_partial_source_failure_preserves_existing_before_api_cost(self):
        self.fetch.side_effect = [[paper('one'), paper('two')], TimeoutError()]
        self.preserve_existing()
        self.post.assert_not_called()

    def test_smaller_retry_preserves_existing(self):
        self.preserve_existing(count=3)
        self.post.assert_not_called()

    def test_missing_key_preserves_existing(self):
        with patch.object(feed, 'DEEPSEEK_API_KEY', ''):
            self.preserve_existing()
        self.post.assert_not_called()

    def test_summary_timeout_preserves_existing(self):
        self.post.side_effect = TimeoutError()
        self.preserve_existing()
        self.assertEqual(self.post.call_count, 1)

    def test_invalid_summary_shape_preserves_existing(self):
        self.reply({'summary_zh': '摘要', 'summary_en': 'text', 'highlights_zh': 'bad'})
        self.preserve_existing()

    def test_failure_while_writing_leaves_no_partial_file(self):
        with patch.object(feed.json, 'dump', side_effect=OSError('disk full')):
            self.preserve_existing(error=OSError)

    def test_first_issue_keeps_original_abstract_on_summary_failure(self):
        self.post.side_effect = [TimeoutError(), self.post.return_value]
        feed.main()
        first, second = json.loads(self.out.read_text(encoding='utf-8'))['papers']
        self.assertEqual(first['abstract'], 'Original abstract')
        self.assertEqual(first['summary_en'], 'Summary generation failed')
        self.assertEqual(second['summary_en'], 'Summary')

    def test_first_issue_without_key_keeps_metadata(self):
        with patch.object(feed, 'DEEPSEEK_API_KEY', ''):
            feed.main()
        self.assertEqual(json.loads(self.out.read_text(encoding='utf-8'))['count'], 2)
        self.post.assert_not_called()

    def test_successful_retry_replaces_edition_without_overwriting_arxiv_ids(self):
        self.out.parent.mkdir()
        self.out.write_text('{"papers": [{}]}', encoding='utf-8')
        feed.main()
        edition = json.loads(self.out.read_text(encoding='utf-8'))
        self.assertEqual(edition['count'], 2)
        self.assertEqual([p['id'] for p in edition['papers']], ['one', 'two'])
        self.assertEqual(edition['papers'][0]['summary_zh'], '摘要')
