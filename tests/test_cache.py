import json
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

import requests

from get_holiday_cn.client import getHoliday


def response(url, **kwargs):
    year = int(url.rsplit('/', 1)[1].split('.')[0])
    days = [
        {'date': '2024-10-01', 'name': '国庆节', 'isOffDay': True},
        {'date': '2024-09-29', 'name': '国庆节', 'isOffDay': False},
    ] if year == 2024 else []
    return Mock(status_code=200, json=lambda: {'year': year, 'days': days})


class CacheTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.client = getHoliday()
        self.client.get_get_holiday_cn_path = lambda: directory.name + os.sep

    @patch('requests.get', side_effect=response)
    def test_read_only_then_writable(self, get):
        self.addCleanup(self.root.chmod, 0o700)
        self.root.chmod(0o500)
        if os.access(self.root, os.W_OK):
            self.skipTest('当前用户仍可写入只读目录')
        with self.assertLogs('get_holiday_cn.client', level='WARNING'):
            for day, kind, name in [('2024-10-01', 2, '国庆节'), ('2024-09-29', 3, '国庆节调休')]:
                result = self.client.assemble_holiday_data(day)
                self.assertEqual((result['code'], result['type']['type'], result['type']['status']), (0, kind, 0))
                self.assertEqual(result['holiday'], {'date': day, 'name': name, 'holiday': kind == 2})
        self.assertFalse((self.root / '2024.json').exists())
        self.root.chmod(0o700)
        expected = response('/2024.json').json()
        self.assertEqual(self.client.get_local_holiday_json(2024), expected['days'])
        self.assertEqual(json.loads((self.root / '2024.json').read_text(encoding='utf-8')), expected)
        get.reset_mock()
        self.assertEqual(self.client.get_local_holiday_json(2024), expected['days'])
        get.assert_not_called()

    def test_write_error_on_each_request_path(self):
        ok = response('/2024.json')
        for replies in ([ok], [Mock(status_code=503), ok], [requests.ReadTimeout(), ok]):
            with self.subTest(replies=replies), patch('requests.get', side_effect=replies), \
                    patch('builtins.open', side_effect=PermissionError), \
                    self.assertLogs('get_holiday_cn.client', level='WARNING'):
                self.assertEqual(self.client.get_local_holiday_json(2024), ok.json()['days'])
