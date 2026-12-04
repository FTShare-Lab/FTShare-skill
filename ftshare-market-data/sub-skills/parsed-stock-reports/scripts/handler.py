#!/usr/bin/env python3
"""解析后个股研报：列表查询 / 单篇预览 / 下载 ZIP 解析包。

- 列表模式：按披露日期范围分页查询，可按股票代码、研报类型、download_url 筛选。
- 预览模式：--preview 配合 --download-url，返回摘要、正文预览与解析包规模。
- 下载模式：--download 配合 --download-url，落盘 {report_id}.zip。
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

SAFE_URLOPENER = urllib.request.build_opener()

BASE_URL = os.environ.get("FTSHARE_BASE_URL", "https://market.ft.tech/gateway").rstrip("/")
_REQUEST_HEADERS = {"FTSHARE_API_KEY": os.environ["FTSHARE_API_KEY"], "Content-Type": "application/json"} if os.environ.get("FTSHARE_API_KEY") else {}
ENDPOINT = "/api/v3/market/data/stock-reports"
PREVIEW_ENDPOINT = "/api/v3/market/data/stock-reports/preview"
DOWNLOAD_ENDPOINT = "/api/v3/market/data/stock-reports/download"
DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 200


def _require_api_key():
    key = os.environ.get("FTSHARE_API_KEY")
    if not key:
        print("FTSHARE_API_KEY environment variable is required", file=sys.stderr)
        raise SystemExit(2)
    return key


def safe_urlopen(req_or_url, timeout=30):
    if isinstance(req_or_url, urllib.request.Request):
        url = req_or_url.full_url
    else:
        url = str(req_or_url)
    parsed = urllib.parse.urlparse(url)
    base = urllib.parse.urlparse(BASE_URL)
    if parsed.scheme != base.scheme or parsed.netloc != base.netloc:
        print(f"Invalid URL for safe_urlopen: {url}", file=sys.stderr)
        sys.exit(1)
    if not isinstance(req_or_url, urllib.request.Request):
        req_or_url = urllib.request.Request(url, headers=_REQUEST_HEADERS, method="GET")
    for key, value in _REQUEST_HEADERS.items():
        req_or_url.add_unredirected_header(key, value)
    return SAFE_URLOPENER.open(req_or_url, timeout=timeout)


def build_params(args):
    params = {"page": args.page, "page_size": args.page_size}
    for name in ("stock_code", "start_date", "end_date", "report_type", "download_url"):
        value = getattr(args, name)
        if value is not None:
            params[name] = value
    return params


def fetch_json(endpoint, params):
    request = urllib.request.Request(
        BASE_URL + endpoint + "?" + urllib.parse.urlencode(params),
        headers={**_REQUEST_HEADERS, "X-Client-Name": "ft-claw"},
        method="GET",
    )
    try:
        with safe_urlopen(request) as response:
            return json.loads(response.read().decode())
    except urllib.error.HTTPError as error:
        print(f"HTTP {error.code}: {error.read().decode()}", file=sys.stderr)
        sys.exit(1)
    except urllib.error.URLError as error:
        print(f"请求失败: {error.reason}", file=sys.stderr)
        sys.exit(1)


def _zip_filename(download_url):
    path = urllib.parse.unquote(urllib.parse.urlparse(download_url).path)
    parts = [part for part in path.split("/") if part]
    name = f"{parts[-3]}.zip" if len(parts) >= 3 and parts[-1].lower().endswith(".zip") else "report.zip"
    if re.fullmatch(r"[A-Za-z0-9._-]+\.zip", name) is None:
        return "report.zip"
    return name


def _safe_output_path(directory, filename):
    root = os.path.realpath(os.getcwd())
    target = os.path.realpath(os.path.join(root, directory, filename))
    if not target.startswith(root + os.sep):
        print(f"输出路径必须位于当前工作目录内: {target}", file=sys.stderr)
        raise SystemExit(2)
    return target


def download_package(download_url, output_dir):
    target = _safe_output_path(output_dir, _zip_filename(download_url))
    os.makedirs(os.path.dirname(target), exist_ok=True)
    part = target + ".part"
    request = urllib.request.Request(
        BASE_URL + DOWNLOAD_ENDPOINT + "?" + urllib.parse.urlencode({"download_url": download_url}),
        headers={**_REQUEST_HEADERS, "X-Client-Name": "ft-claw"},
        method="GET",
    )
    try:
        with safe_urlopen(request, timeout=60) as response:
            with open(part, "wb") as handle:
                while True:
                    block = response.read(65536)
                    if not block:
                        break
                    handle.write(block)
    except urllib.error.HTTPError as error:
        _unlink(part)
        print(f"HTTP {error.code}: {error.read().decode(errors='replace')}", file=sys.stderr)
        raise SystemExit(1)
    except urllib.error.URLError as error:
        _unlink(part)
        print(f"请求失败: {error.reason}", file=sys.stderr)
        raise SystemExit(1)
    except BaseException:
        _unlink(part)
        raise
    os.replace(part, target)
    print(target)


def _unlink(path):
    try:
        os.unlink(path)
    except FileNotFoundError:
        pass


def main():
    _require_api_key()
    parser = argparse.ArgumentParser(description="解析后个股研报：列表 / 预览 / 下载")
    parser.add_argument("--stock-code", dest="stock_code", default=None, help="股票代码，支持裸六码、.SH/.SZ/.BJ 或长后缀")
    parser.add_argument("--start-date", dest="start_date", default=None, help="披露日期起点 YYYYMMDD（列表模式必填）")
    parser.add_argument("--end-date", dest="end_date", default=None, help="披露日期终点 YYYYMMDD，跨度不超过一年（列表模式必填）")
    parser.add_argument("--report-type", dest="report_type", default=None, help="研报类型，当前只支持 stock")
    parser.add_argument("--download-url", dest="download_url", default=None,
                        help="解析包地址；列表模式为精确匹配筛选，预览/下载模式为定位参数")
    parser.add_argument("--page", type=int, default=1, help="页码，从 1 开始，默认 1")
    parser.add_argument("--page-size", dest="page_size", type=int, default=DEFAULT_PAGE_SIZE,
                        help=f"每页条数，默认 {DEFAULT_PAGE_SIZE}，最大 {MAX_PAGE_SIZE}")
    parser.add_argument("--all", action="store_true", dest="fetch_all", help="自动翻页获取全部记录（列表模式）")
    parser.add_argument("--preview", action="store_true", help="预览模式，需配合 --download-url")
    parser.add_argument("--download", action="store_true", help="下载模式，需配合 --download-url")
    parser.add_argument("--output-dir", dest="output_dir", default=".", help="下载目录，默认当前目录；必须在当前工作目录内")
    args = parser.parse_args()

    if args.preview and args.download:
        print("--preview 与 --download 不能同时使用", file=sys.stderr)
        raise SystemExit(2)

    if args.preview or args.download:
        if args.download_url is None:
            print("--preview / --download 须配合 --download-url 使用", file=sys.stderr)
            raise SystemExit(2)
        if args.download:
            download_package(args.download_url, args.output_dir)
        else:
            payload = fetch_json(PREVIEW_ENDPOINT, {"download_url": args.download_url})
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        return

    if args.start_date is None or args.end_date is None:
        print("列表模式须同时提供 --start-date 与 --end-date", file=sys.stderr)
        raise SystemExit(2)
    if not 1 <= args.page_size <= MAX_PAGE_SIZE:
        print(f"--page-size 须在 1～{MAX_PAGE_SIZE} 之间", file=sys.stderr)
        raise SystemExit(2)

    params = build_params(args)
    if args.fetch_all:
        first = fetch_json(ENDPOINT, params)
        data = first.get("data") or {}
        records = list(data.get("records", []))
        total_pages = data.get("pages") or 1
        for page in range(2, total_pages + 1):
            page_data = fetch_json(ENDPOINT, {**params, "page": page})
            records.extend((page_data.get("data") or {}).get("records", []))
        result = {
            "records": records,
            "pages": total_pages,
            "total": data.get("total", len(records)),
        }
    else:
        result = fetch_json(ENDPOINT, params)

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()