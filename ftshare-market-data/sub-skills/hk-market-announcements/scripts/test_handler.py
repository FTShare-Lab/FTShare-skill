from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

HANDLER = Path(__file__).with_name("handler.py")


def load_handler():
    spec = importlib.util.spec_from_file_location("hk_market_announcements_handler", HANDLER)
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


def page_payload(records):
    return {
        "code": 200,
        "message": "success",
        "data": {"pageNum": 1, "pageSize": 20, "total": len(records), "pages": 1, "records": records},
    }


def test_filters_are_forwarded(monkeypatch, capsys):
    module = load_handler()
    requests = []

    def opened(request, timeout=30):
        requests.append(request)
        return Response(page_payload([{"stock_code": "00700.HK"}]))

    monkeypatch.setenv("FTSHARE_API_KEY", "test-key")
    monkeypatch.setattr(
        sys,
        "argv",
        ["handler.py", "--keyword", "业绩", "--category", "年报", "--stock-code", "00700.HK",
         "--start-date", "20260101", "--end-date", "20261231"],
    )
    monkeypatch.setattr(module, "safe_urlopen", opened)
    module.main()

    url = urlparse(requests[0].full_url)
    assert url.path.endswith("/api/v2/market/data/announcements/hk-market-announcements")
    query = parse_qs(url.query)
    assert query["keyword"] == ["业绩"]
    assert query["category"] == ["年报"]
    assert query["stock_code"] == ["00700.HK"]
    assert query["start_date"] == ["20260101"]
    assert query["end_date"] == ["20261231"]
    payload = json.loads(capsys.readouterr().out)
    assert payload["data"]["records"][0]["stock_code"] == "00700.HK"


def test_all_aggregates_pages(monkeypatch, capsys):
    module = load_handler()
    pages = {
        1: {"code": 200, "message": "success", "data": {"pageNum": 1, "pageSize": 20, "total": 2, "pages": 2,
                                                        "records": [{"stock_code": "1.HK"}]}},
        2: {"code": 200, "message": "success", "data": {"pageNum": 2, "pageSize": 20, "total": 2, "pages": 2,
                                                        "records": [{"stock_code": "2.HK"}]}},
    }

    def opened(request, timeout=30):
        query = parse_qs(urlparse(request.full_url).query)
        return Response(pages[int(query["page"][0])])

    monkeypatch.setenv("FTSHARE_API_KEY", "test-key")
    monkeypatch.setattr(sys, "argv", ["handler.py", "--all"])
    monkeypatch.setattr(module, "safe_urlopen", opened)
    module.main()
    payload = json.loads(capsys.readouterr().out)
    assert [row["stock_code"] for row in payload["records"]] == ["1.HK", "2.HK"]


def test_end_date_alone_is_rejected(monkeypatch):
    module = load_handler()
    monkeypatch.setenv("FTSHARE_API_KEY", "test-key")
    monkeypatch.setattr(sys, "argv", ["handler.py", "--end-date", "20261231"])
    with pytest.raises(SystemExit) as excinfo:
        module.main()
    assert excinfo.value.code == 2


def test_page_size_above_500_is_rejected(monkeypatch):
    module = load_handler()
    monkeypatch.setenv("FTSHARE_API_KEY", "test-key")
    monkeypatch.setattr(sys, "argv", ["handler.py", "--page-size", "501"])
    with pytest.raises(SystemExit) as excinfo:
        module.main()
    assert excinfo.value.code == 2