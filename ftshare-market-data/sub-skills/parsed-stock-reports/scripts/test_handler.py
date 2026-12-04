from __future__ import annotations

import importlib.util
import json
import sys
from io import BytesIO
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

HANDLER = Path(__file__).with_name("handler.py")
REPORT_URL = "http://host/ftshare-stock-reports/stock-reports/0c0e4fcd-7a1f-4919-a806-4aa92a315b33/r2/80fad0f4.zip"


def load_handler():
    spec = importlib.util.spec_from_file_location("parsed_stock_reports_handler", HANDLER)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class Response:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return None

    def read(self, *args):
        if isinstance(self.payload, bytes):
            data, self.payload = self.payload, b""
            return data
        return json.dumps(self.payload).encode()


def test_list_query_contains_documented_params(monkeypatch, capsys):
    module = load_handler()
    requests = []

    def opened(request, timeout=30):
        requests.append(request)
        return Response({"code": 200, "message": "success",
                         "data": {"pageNum": 1, "pageSize": 20, "total": 1, "pages": 1, "records": [{"report_id": "r1"}]}})

    monkeypatch.setenv("FTSHARE_API_KEY", "test-key")
    monkeypatch.setattr(sys, "argv",
                        ["handler.py", "--start-date", "20261101", "--end-date", "20261203",
                         "--stock-code", "000661.SZ", "--report-type", "stock"])
    monkeypatch.setattr(module, "safe_urlopen", opened)
    module.main()

    url = urlparse(requests[0].full_url)
    assert url.path.endswith("/api/v3/market/data/stock-reports")
    query = parse_qs(url.query)
    assert query["start_date"] == ["20261101"]
    assert query["end_date"] == ["20261203"]
    assert query["stock_code"] == ["000661.SZ"]
    assert query["report_type"] == ["stock"]
    assert json.loads(capsys.readouterr().out)["data"]["records"][0]["report_id"] == "r1"


def test_preview_uses_preview_endpoint(monkeypatch, capsys):
    module = load_handler()
    requests = []

    def opened(request, timeout=30):
        requests.append(request)
        return Response({"code": 200, "message": "success",
                         "data": {"report_id": "r1", "snippet": None, "content_preview": "…"}})

    monkeypatch.setenv("FTSHARE_API_KEY", "test-key")
    monkeypatch.setattr(sys, "argv", ["handler.py", "--preview", "--download-url", REPORT_URL])
    monkeypatch.setattr(module, "safe_urlopen", opened)
    module.main()

    url = urlparse(requests[0].full_url)
    assert url.path.endswith("/api/v3/market/data/stock-reports/preview")
    assert parse_qs(url.query) == {"download_url": [REPORT_URL]}
    assert json.loads(capsys.readouterr().out)["data"]["report_id"] == "r1"


def test_download_writes_report_id_zip(monkeypatch, tmp_path, capsys):
    module = load_handler()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("FTSHARE_API_KEY", "test-key")
    monkeypatch.setattr(sys, "argv", ["handler.py", "--download", "--download-url", REPORT_URL])
    monkeypatch.setattr(module, "safe_urlopen", lambda request, timeout=30: Response(b"PK\x03\x04zip-bytes"))
    module.main()

    target = tmp_path / "0c0e4fcd-7a1f-4919-a806-4aa92a315b33.zip"
    assert target.read_bytes() == b"PK\x03\x04zip-bytes"
    assert capsys.readouterr().out.strip() == str(target)


def test_download_rejects_output_outside_cwd(monkeypatch):
    module = load_handler()
    monkeypatch.setenv("FTSHARE_API_KEY", "test-key")
    monkeypatch.setattr(sys, "argv",
                        ["handler.py", "--download", "--download-url", REPORT_URL, "--output-dir", "../escape"])
    monkeypatch.setattr(module, "safe_urlopen", lambda request, timeout=30: Response(b"data"))
    with pytest.raises(SystemExit) as excinfo:
        module.main()
    assert excinfo.value.code == 2


def test_list_requires_both_dates(monkeypatch):
    module = load_handler()
    monkeypatch.setenv("FTSHARE_API_KEY", "test-key")
    monkeypatch.setattr(sys, "argv", ["handler.py", "--start-date", "20261101"])
    with pytest.raises(SystemExit) as excinfo:
        module.main()
    assert excinfo.value.code == 2


def test_zip_filename_falls_back_when_url_unrecognized():
    module = load_handler()
    assert module._zip_filename("http://host/file.zip") == "report.zip"
    assert module._zip_filename(REPORT_URL) == "0c0e4fcd-7a1f-4919-a806-4aa92a315b33.zip"