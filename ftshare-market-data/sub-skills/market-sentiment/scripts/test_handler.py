from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

HANDLER = Path(__file__).with_name("handler.py")


def load_handler():
    spec = importlib.util.spec_from_file_location("market_sentiment_handler", HANDLER)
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


def test_trade_date_is_forwarded(monkeypatch, capsys):
    module = load_handler()
    requests = []

    def opened(request, timeout=30):
        requests.append(request)
        return Response({"code": 200, "message": "success", "data": {"trade_date": "2026-12-03"}})

    monkeypatch.setenv("FTSHARE_API_KEY", "test-key")
    monkeypatch.setattr(sys, "argv", ["handler.py", "--trade-date", "20261203"])
    monkeypatch.setattr(module, "safe_urlopen", opened)
    module.main()

    url = urlparse(requests[0].full_url)
    assert url.path.endswith("/api/v2/market/data/market-sentiment")
    assert parse_qs(url.query) == {"trade_date": ["20261203"]}
    payload = json.loads(capsys.readouterr().out)
    assert payload["data"]["trade_date"] == "2026-12-03"


def test_null_data_is_passed_through(monkeypatch, capsys):
    module = load_handler()
    monkeypatch.setenv("FTSHARE_API_KEY", "test-key")
    monkeypatch.setattr(sys, "argv", ["handler.py", "--trade-date", "20261205"])
    monkeypatch.setattr(
        module,
        "safe_urlopen",
        lambda request, timeout=30: Response({"code": 200, "message": "success", "data": None}),
    )
    module.main()
    payload = json.loads(capsys.readouterr().out)
    assert payload["data"] is None


def test_trade_date_required(monkeypatch):
    module = load_handler()
    monkeypatch.setenv("FTSHARE_API_KEY", "test-key")
    monkeypatch.setattr(sys, "argv", ["handler.py"])
    with pytest.raises(SystemExit) as excinfo:
        module.main()
    assert excinfo.value.code == 2