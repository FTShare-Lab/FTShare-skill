from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

HANDLER = Path(__file__).with_name("handler.py")


def load_handler():
    spec = importlib.util.spec_from_file_location("limit_ladder_summary_handler", HANDLER)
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


def test_date_range_is_forwarded(monkeypatch, capsys):
    module = load_handler()
    requests = []

    def opened(request, timeout=30):
        requests.append(request)
        return Response({"code": 200, "message": "success", "data": [{"trade_date": 20261125}]})

    monkeypatch.setenv("FTSHARE_API_KEY", "test-key")
    monkeypatch.setattr(sys, "argv", ["handler.py", "--start-date", "20261119", "--end-date", "20261125"])
    monkeypatch.setattr(module, "safe_urlopen", opened)
    module.main()

    url = urlparse(requests[0].full_url)
    assert url.path.endswith("/api/v2/market/data/limit-ladder/summary")
    query = parse_qs(url.query)
    assert query["start_date"] == ["20261119"]
    assert query["end_date"] == ["20261125"]
    assert "page" not in query
    payload = json.loads(capsys.readouterr().out)
    assert payload["data"][0]["trade_date"] == 20261125


def test_both_dates_required(monkeypatch):
    module = load_handler()
    monkeypatch.setenv("FTSHARE_API_KEY", "test-key")
    monkeypatch.setattr(sys, "argv", ["handler.py", "--start-date", "20261119"])
    with pytest.raises(SystemExit) as excinfo:
        module.main()
    assert excinfo.value.code == 2