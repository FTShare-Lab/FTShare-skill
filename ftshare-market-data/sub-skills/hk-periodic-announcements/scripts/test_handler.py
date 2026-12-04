from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

HANDLER = Path(__file__).with_name("handler.py")


def load_handler():
    spec = importlib.util.spec_from_file_location("hk_periodic_announcements_handler", HANDLER)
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

    def read(self):
        return json.dumps(self.payload).encode()


def test_report_type_and_stock_are_forwarded(monkeypatch, capsys):
    module = load_handler()
    requests = []

    def opened(request, timeout=30):
        requests.append(request)
        return Response({"code": 200, "message": "success",
                         "data": {"pageNum": 1, "pageSize": 20, "total": 1, "pages": 1,
                                  "records": [{"report_type": "semi_annual"}]}})

    monkeypatch.setenv("FTSHARE_API_KEY", "test-key")
    monkeypatch.setattr(sys, "argv",
                        ["handler.py", "--stock-code", "00700.HK", "--report-type", "semi_annual", "--page-size", "5"])
    monkeypatch.setattr(module, "safe_urlopen", opened)
    module.main()

    url = urlparse(requests[0].full_url)
    assert url.path.endswith("/api/v2/market/data/announcements/hk-periodic-announcements")
    query = parse_qs(url.query)
    assert query["stock_code"] == ["00700.HK"]
    assert query["report_type"] == ["semi_annual"]
    assert query["page_size"] == ["5"]
    payload = json.loads(capsys.readouterr().out)
    assert payload["data"]["records"][0]["report_type"] == "semi_annual"


def test_unknown_report_type_is_rejected(monkeypatch):
    module = load_handler()
    monkeypatch.setenv("FTSHARE_API_KEY", "test-key")
    monkeypatch.setattr(sys, "argv", ["handler.py", "--report-type", "monthly"])
    with pytest.raises(SystemExit) as excinfo:
        module.main()
    assert excinfo.value.code == 2