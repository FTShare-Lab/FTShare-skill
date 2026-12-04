from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

HANDLER = Path(__file__).with_name("handler.py")
REPORT_URL = "http://host/ftshare-industry-reports/industry-reports/8cbe24d8-d6fb-48eb-bd70-e7cd24cd31e6/r1/43256612.zip"


def load_handler():
    spec = importlib.util.spec_from_file_location("parsed_industry_reports_handler", HANDLER)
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


def test_sw_codes_are_forwarded(monkeypatch, capsys):
    module = load_handler()
    requests = []

    def opened(request, timeout=30):
        requests.append(request)
        return Response({"code": 200, "message": "success",
                         "data": {"pageNum": 1, "pageSize": 20, "total": 1, "pages": 1, "records": [{"report_id": "r1"}]}})

    monkeypatch.setenv("FTSHARE_API_KEY", "test-key")
    monkeypatch.setattr(sys, "argv",
                        ["handler.py", "--start-date", "20261101", "--end-date", "20261203",
                         "--sw-l1-code", "110000", "--sw-l2-code", "110700"])
    monkeypatch.setattr(module, "safe_urlopen", opened)
    module.main()

    url = urlparse(requests[0].full_url)
    assert url.path.endswith("/api/v3/market/data/industry-reports")
    query = parse_qs(url.query)
    assert query["sw_l1_code"] == ["110000"]
    assert query["sw_l2_code"] == ["110700"]
    assert json.loads(capsys.readouterr().out)["data"]["records"][0]["report_id"] == "r1"


def test_preview_returns_relevant_stocks(monkeypatch, capsys):
    module = load_handler()
    requests = []

    def opened(request, timeout=30):
        requests.append(request)
        return Response({"code": 200, "message": "success",
                         "data": {"report_id": "r1", "relevant_stocks": {"600000": {"stock_name": "浦发银行"}}}})

    monkeypatch.setenv("FTSHARE_API_KEY", "test-key")
    monkeypatch.setattr(sys, "argv", ["handler.py", "--preview", "--download-url", REPORT_URL])
    monkeypatch.setattr(module, "safe_urlopen", opened)
    module.main()

    url = urlparse(requests[0].full_url)
    assert url.path.endswith("/api/v3/market/data/industry-reports/preview")
    assert parse_qs(url.query) == {"download_url": [REPORT_URL]}
    assert json.loads(capsys.readouterr().out)["data"]["relevant_stocks"] == {"600000": {"stock_name": "浦发银行"}}


def test_download_writes_report_id_zip(monkeypatch, tmp_path, capsys):
    module = load_handler()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("FTSHARE_API_KEY", "test-key")
    monkeypatch.setattr(sys, "argv", ["handler.py", "--download", "--download-url", REPORT_URL])
    monkeypatch.setattr(module, "safe_urlopen", lambda request, timeout=30: Response(b"zip"))
    module.main()

    target = tmp_path / "8cbe24d8-d6fb-48eb-bd70-e7cd24cd31e6.zip"
    assert target.read_bytes() == b"zip"
    assert capsys.readouterr().out.strip() == str(target)


def test_preview_requires_download_url(monkeypatch):
    module = load_handler()
    monkeypatch.setenv("FTSHARE_API_KEY", "test-key")
    monkeypatch.setattr(sys, "argv", ["handler.py", "--preview"])
    with pytest.raises(SystemExit) as excinfo:
        module.main()
    assert excinfo.value.code == 2


def test_preview_and_download_are_mutually_exclusive(monkeypatch):
    module = load_handler()
    monkeypatch.setenv("FTSHARE_API_KEY", "test-key")
    monkeypatch.setattr(sys, "argv", ["handler.py", "--preview", "--download", "--download-url", REPORT_URL])
    with pytest.raises(SystemExit) as excinfo:
        module.main()
    assert excinfo.value.code == 2