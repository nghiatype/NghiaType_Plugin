"""Exercise the actual Cross-check guard without FontLab or Qt."""
import ast
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock

SOURCE = Path(__file__).resolve().parents[1] / 'NghiaType.py'

class KernMissingFeature(TestCase):
    def setup_case(self, layout, text=None):
        tree = ast.parse(SOURCE.read_text(encoding='utf-8'))
        names = ('run_ot_crosscheck', 'show_ot_crosscheck_unavailable', 'safe_ot_crosscheck')
        nodes = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name in names]
        font = SimpleNamespace(features=layout)
        ns = dict(fontlab=SimpleNamespace(CurrentFont=lambda: font),
                  read_qt_value=lambda obj, key, default=None: getattr(obj, key, default),
                  _nt_tr=lambda s: s, _nt_ui=lambda widget, name, *args: getattr(widget, name)(*args))
        exec(compile(ast.Module(body=nodes, type_ignores=[]), str(SOURCE), 'exec'), ns)
        host = Mock()
        host.native_metrics = {'ot_classes': Mock(), 'differences': Mock()}
        reader, backend, native, audit = Mock(), Mock(), Mock(), Mock()
        reader.read_kern.return_value = text
        host.get_ot_crosscheck_cores.return_value = (backend, native, reader, audit)
        for name in names:
            setattr(host, name, ns[name].__get__(host))
        return host, reader, backend, audit

    def assert_unavailable(self, layout, text, expected):
        host, reader, backend, audit = self.setup_case(layout, text)
        host.safe_ot_crosscheck(host.run_ot_crosscheck)
        self.assertIsNone(host.ot_crosscheck_report)
        self.assertIsNone(host.ot_crosscheck_source_kern)
        self.assertEqual(host.ot_crosscheck_rows, {})
        self.assertIn(expected, host.ot_crosscheck_error)
        host.ot_audit_to_sync.setEnabled.assert_called_with(False)
        host.ot_sync_build_button.setEnabled.assert_called_with(False)
        host.ot_audit_notes.setPlainText.assert_called_once_with(host.ot_crosscheck_error)
        host.reset_ot_sync_preview.assert_called_once()
        host.record_event.assert_called_once_with('Kerning Studio', 'Cross-check', 'Review', host.ot_crosscheck_error)
        backend.scan_native.assert_not_called()
        audit.compare_kerning.assert_not_called()
        reader.parse_classes.assert_not_called()
        reader.write_kern.assert_not_called()

    def test_absent_layout(self):
        self.assert_unavailable(None, None, 'data is unavailable')

    def test_missing_kern(self):
        self.assert_unavailable({'liga': 'sub f i by fi;'}, None, 'No OpenType kern feature')

    def test_blank_kern(self):
        for text in (None, '', ' \n '):
            with self.subTest(text=text):
                self.assert_unavailable({'kern': text}, text, 'has no text')

    def test_nonempty_kern_continues_to_existing_parser(self):
        host, reader, backend, audit = self.setup_case({'kern': 'pos A V -80;'}, 'pos A V -80;')
        reader.parse_classes.side_effect = ValueError('reached parser')
        with self.assertRaisesRegex(ValueError, 'reached parser'):
            host.run_ot_crosscheck()
        reader.parse_classes.assert_called_once_with('pos A V -80;')
        self.assertIs(host.ot_crosscheck_error, False)
