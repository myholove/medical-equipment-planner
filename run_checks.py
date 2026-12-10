"""Повторяемая проверка и запись фактического журнала."""
import io
import json
from pathlib import Path
import platform
import unittest
import streamlit, pandas, numpy, openpyxl

if __name__ == '__main__':
    root = Path(__file__).parent
    stream = io.StringIO()
    suite = unittest.defaultTestLoader.discover(str(root))
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    (root / 'test-results-lr3.txt').write_text(stream.getvalue(), encoding='utf-8')
    env = {'Python':platform.python_version(), 'Streamlit':streamlit.__version__,
           'pandas':pandas.__version__, 'numpy':numpy.__version__, 'openpyxl':openpyxl.__version__,
           'Tests':result.testsRun, 'Success':result.wasSuccessful()}
    (root / 'environment-lr3.json').write_text(json.dumps(env, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(env, ensure_ascii=False))
    raise SystemExit(0 if result.wasSuccessful() else 1)
