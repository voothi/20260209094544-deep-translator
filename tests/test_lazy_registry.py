import subprocess
import sys
import pytest

def run_in_fresh_process(code: str):
    res = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert res.returncode == 0, f"Code failed with stderr:\n{res.stderr}\n\nStdout:\n{res.stdout}"

def test_no_eager_imports_on_package_load():
    code = """
import sys
import deep_translator
engines = ["google", "pons", "linguee", "mymemory", "yandex", "microsoft", "qcri", "deepl", "libre", "papago", "chatgpt", "tencent", "baidu", "detection"]
for engine in engines:
    assert f"deep_translator.{engine}" not in sys.modules, f"{engine} was eagerly imported"
"""
    run_in_fresh_process(code)

def test_single_engine_import_only_loads_that_engine():
    code = """
import sys
from deep_translator import GoogleTranslator
assert "deep_translator.google" in sys.modules
other_engines = ["pons", "linguee", "mymemory", "yandex", "microsoft", "qcri", "deepl", "libre", "papago", "chatgpt", "tencent", "baidu", "detection"]
for engine in other_engines:
    assert f"deep_translator.{engine}" not in sys.modules, f"{engine} was imported"
"""
    run_in_fresh_process(code)

def test_requests_not_imported_for_google_translator():
    code = """
import sys
from deep_translator import GoogleTranslator
assert "requests" not in sys.modules
"""
    run_in_fresh_process(code)

def test_dir_does_not_trigger_imports():
    code = """
import sys
import deep_translator
names = dir(deep_translator)
# Ensure all __all__ names are listed
for name in deep_translator.__all__:
    assert name in names

engines = ["google", "pons", "linguee", "mymemory", "yandex", "microsoft", "qcri", "deepl", "libre", "papago", "chatgpt", "tencent", "baidu", "detection"]
for engine in engines:
    assert f"deep_translator.{engine}" not in sys.modules
"""
    run_in_fresh_process(code)

def test_star_import_exposes_all_names():
    code = """
from deep_translator import *
# Just reference them to check they are in scope
_ = GoogleTranslator
_ = PonsTranslator
_ = LingueeTranslator
_ = MyMemoryTranslator
_ = YandexTranslator
_ = MicrosoftTranslator
_ = QcriTranslator
_ = DeeplTranslator
_ = LibreTranslator
_ = PapagoTranslator
_ = ChatGptTranslator
_ = TencentTranslator
_ = BaiduTranslator
_ = single_detection
_ = batch_detection
"""
    run_in_fresh_process(code)

def test_baidu_translator_imports_requests():
    code = """
import sys
from deep_translator import BaiduTranslator
assert "deep_translator.baidu" in sys.modules
assert "requests" in sys.modules
"""
    run_in_fresh_process(code)

def test_detection_imports_requests():
    code = """
import sys
from deep_translator import single_detection
assert "deep_translator.detection" in sys.modules
assert "requests" in sys.modules
"""
    run_in_fresh_process(code)

def test_nonexistent_name_raises_attribute_error():
    with pytest.raises(AttributeError):
        import deep_translator
        _ = deep_translator.NonexistentName

def test_repeated_access_cached():
    import deep_translator
    g1 = deep_translator.GoogleTranslator
    g2 = deep_translator.GoogleTranslator
    assert g1 is g2

def test_google_passthrough_does_not_import_requests_or_bs4():
    code = """
import sys
from deep_translator import GoogleTranslator
translator = GoogleTranslator(source="en", target="en")
assert translator.translate("hello") == "hello"
assert "requests" not in sys.modules
assert "bs4" not in sys.modules
"""
    run_in_fresh_process(code)

def test_google_json_client_api_does_not_import_requests_or_bs4():
    code = """
import sys
from unittest.mock import MagicMock, patch
from deep_translator import GoogleTranslator

with patch("urllib.request.build_opener") as mock_build_opener:
    mock_opener = MagicMock()
    mock_build_opener.return_value = mock_opener
    mock_resp = MagicMock()
    mock_resp.status = 200
    mock_resp.headers = None
    mock_resp.url = "https://clients5.google.com/translate_a/t"
    mock_resp.read.return_value = b'["Hola mundo"]'
    mock_opener.open.return_value = mock_resp

    translator = GoogleTranslator(source="en", target="es")
    assert translator.translate("Hello world") == "Hola mundo"

assert "requests" not in sys.modules
assert "bs4" not in sys.modules
"""
    run_in_fresh_process(code)

def test_google_html_fallback_lazily_imports_bs4_and_parses():
    code = """
import sys
from unittest.mock import MagicMock, patch
from deep_translator import GoogleTranslator

assert "bs4" not in sys.modules
with patch("urllib.request.build_opener") as mock_build_opener:
    mock_opener = MagicMock()
    mock_build_opener.return_value = mock_opener
    mock_resp = MagicMock()
    mock_resp.status = 200
    mock_resp.headers = None
    mock_resp.url = "https://translate.google.com/m"
    mock_resp.read.return_value = b'<div class="t0">Hola mundo</div>'
    mock_opener.open.return_value = mock_resp

    translator = GoogleTranslator(source="en", target="es")
    assert translator.translate("Hello world") == "Hola mundo"

assert "bs4" in sys.modules
assert "requests" not in sys.modules
"""
    run_in_fresh_process(code)
