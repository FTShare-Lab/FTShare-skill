from __future__ import annotations

import importlib.util
import json
import sys
import urllib.error
from io import BytesIO
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

HANDLER = Path(__file__).with_name("handler.py")


def load_handler():
    spec = importlib.util.spec_from_file_location("limit_ladder_daily_handler", HANDLER)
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


def page_payload(records, pages=1, total=None):
    return {
        "code": 200,
        "message": "success",
        "data": {
            "pageNum": 1,
            "pageSize": 50,
            "total": total if total is not None else len(records),
            "pages": pages,
            "records": records,
        },
    }


def run_main(module, monkeypatch, argv, opened):
    monkeypatch.setenv("FTSHARE_API_KEY", "test-key")
    monkeypatch.setattr(sys, "argv", ["handler.py", *argv])
    monkeypatch.setattr(module, "safe_urlopen", lambda request, timeout=30: opened(request))
    module.main()


def test_filters_and_pagination_are_forwarded(monkeypatch, capsys):
    module = load_handler()
    requests = []

    def opened(request):
        requests.append(request)
        return Response(page_payload([{"stock_code": "002579.SZ"}]))

    run_main(
        module,
        monkeypatch,
        ["--trade-date", "20261125", "--status", "limit_up", "--sort", "seal_amount_desc", "--page-size", "200"],
        opened,
    )
    query = parse_qs(urlparse(requests[0].full_url).query)
    assert urlparse(requests[0].full_url).path.endswith("/api/v2/market/data/limit-ladder/daily")
    assert query["trade_date"] == ["20261125"]
    assert query["status"] == ["limit_up"]
    assert query["sort"] == ["seal_amount_desc"]
    assert query["page_size"] == ["200"]
    payload = json.loads(capsys.readouterr().out)
    assert payload["data"]["records"][0]["stock_code"] == "002579.SZ"


def test_boolean_filters_serialize_as_true_false(monkeypatch):
    module = load_handler()
    requests = []

    def opened(request):
        requests.append(request)
        return Response(page_payload([]))

    run_main(module, monkeypatch, ["--trade-date", "20261125", "--include-st", "false", "--include-new", "false"], opened)
    query = parse_qs(urlparse(requests[0].full_url).query)
    assert query["include_st"] == ["false"]
    assert query["include_new"] == ["false"]


def test_all_aggregates_pages(monkeypatch, capsys):
    module = load_handler()
    pages = [page_payload([{"stock_code": "A"}], pages=2, total=2), page_payload([{"stock_code": "B"}], pages=2, total=2)]

    def opened(request):
        query = parse_qs(urlparse(request.full_url).query)
        return Response(pages[int(query["page"][0]) - 1])

    run_main(module, monkeypatch, ["--trade-date", "20261125", "--all"], opened)
    payload = json.loads(capsys.readouterr().out)
    assert [row["stock_code"] for row in payload["records"]] == ["A", "B"]
    assert payload["pages"] == 2


def test_page_size_above_limit_is_rejected(monkeypatch):
    module = load_handler()
    monkeypatch.setenv("FTSHARE_API_KEY", "test-key")
    monkeypatch.setattr(sys, "argv", ["handler.py", "--trade-date", "20261125", "--page-size", "201"])
    with pytest.raises(SystemExit) as excinfo:
        module.main()
    assert excinfo.value.code == 2


def test_http_error_exits(monkeypatch):
    module = load_handler()
    monkeypatch.setenv("FTSHARE_API_KEY", "test-key")
    monkeypatch.setattr(sys, "argv", ["handler.py", "--trade-date", "20261125"])

    def raise_http(request, timeout=30):
        raise urllib.error.HTTPError(request.full_url, 404, "Not Found", {}, BytesIO(b'{"code":404}'))

    monkeypatch.setattr(module, "safe_urlopen", raise_http)
    with pytest.raises(SystemExit) as excinfo:
        module.main()
    assert excinfo.value.code == 1