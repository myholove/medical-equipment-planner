"""Проверка реального консольного процесса во временном каталоге."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from file_io import scenario_bytes, export_xlsx
from validation import export_csv
from test_planner import row


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.out = self.root / 'plan.json'

    def run_cli(self, source, *extra):
        return subprocess.run([sys.executable, str(Path(__file__).with_name('cli.py')),
                               str(source), '--output', str(self.out), *extra],
                              capture_output=True, encoding='utf-8', env={**__import__('os').environ, 'PYTHONIOENCODING':'utf-8'})

    def test_json_budget_restored(self):
        source = self.root / 'input.json'
        source.write_bytes(scenario_bytes([row()], '2.20', 'Технический тест'))
        result = self.run_cli(source)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(self.out.read_text(encoding='utf-8'))['spent'], 220)

    def test_csv_budget_override(self):
        source = self.root / 'input.csv'
        source.write_bytes(export_csv([row()]))
        self.assertEqual(self.run_cli(source, '--budget', '1.50').returncode, 0)
        self.assertEqual(json.loads(self.out.read_text(encoding='utf-8'))['spent'], 110)

    def test_xlsx_input(self):
        source = self.root / 'input.xlsx'
        source.write_bytes(export_xlsx([row()]))
        result = self.run_cli(source, '--budget', '2.20')
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_table_without_budget_rejected(self):
        source = self.root / 'input.csv'
        source.write_bytes(export_csv([row()]))
        self.assertEqual(self.run_cli(source).returncode, 2)
        self.assertFalse(self.out.exists())

    def test_existing_result_not_overwritten(self):
        source = self.root / 'input.json'
        source.write_bytes(scenario_bytes([row()], '2.20', 'Тест'))
        self.out.write_text('keep', encoding='utf-8')
        self.assertEqual(self.run_cli(source).returncode, 2)
        self.assertEqual(self.out.read_text(encoding='utf-8'), 'keep')

    def test_bad_json_does_not_create_output(self):
        source = self.root / 'input.json'
        source.write_text('{broken', encoding='utf-8')
        self.assertEqual(self.run_cli(source).returncode, 2)
        self.assertFalse(self.out.exists())

    def test_missing_input(self):
        self.assertEqual(self.run_cli(self.root / 'missing.csv').returncode, 2)
        self.assertFalse(self.out.exists())
