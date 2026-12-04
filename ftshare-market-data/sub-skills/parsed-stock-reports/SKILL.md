---
name: parsed-stock-reports
description: 查询、预览与下载已解析入库的 A 股个股研报（stock_reports / stock_reports_preview / stock_reports_download，GET /api/v3/market/data/stock-reports 及 /preview、/download）。用户问某段时间有哪些个股研报、某只股票的研报、研报摘要或正文预览、要研报 ZIP 解析包时使用。支持 --start-date/--end-date、--stock-code、--report-type、分页与 --all，以及 --preview、--download 配合 --download-url。
---

# 解析后个股研报

接口：`GET /api/v3/market/data/stock-reports`（列表）、`/preview`（预览）、`/download`（下载）。在线文档：[《解析后个股研报》](https://market.ft.tech/gateway/doc/p/md67yfpo)

## 1. 接口描述

| 项目 | 说明 |
|------|------|
| 接口名称 | 解析后个股研报（stock_reports / stock_reports_preview / stock_reports_download） |
| 外部接口 | `GET /api/v3/market/data/stock-reports`<br>`GET /api/v3/market/data/stock-reports/preview`<br>`GET /api/v3/market/data/stock-reports/download` |
| 请求方式 | GET |
| 适用场景 | 按披露日期范围查个股研报列表；按 `download_url` 看摘要/正文预览；按 `download_url` 下载 ZIP 解析包 |
| 数据范围 | 按披露日期范围查询，返回日期统一为 `YYYYMMDD` |
| 单次限量 | 列表分页，`page_size` 默认 20、最大 200 |

同一子 skill 三种模式：

1. **列表模式**（默认）：`--start-date`、`--end-date` 必填，其余筛选可选。
2. **预览模式**（`--preview`）：配合 `--download-url`，返回单篇研报摘要与正文预览。
3. **下载模式**（`--download`）：配合 `--download-url`，落盘 `{report_id}.zip`。

## 2. 请求参数

列表模式：

| 参数名 | 类型 | 是否必填 | 描述 | 取值示例 | 备注 |
|--------|------|----------|------|----------|------|
| start_date | string | 是 | 披露日期闭区间起点 | 20261101 | 严格 `YYYYMMDD` |
| end_date | string | 是 | 披露日期闭区间终点 | 20261203 | 严格 `YYYYMMDD`；不得早于起点，跨度不超过一年 |
| stock_code | string | 否 | 股票代码 | 000661.SZ | 支持裸六码、`.SH` / `.SZ` / `.BJ` 或 `.XSHG` / `.XSHE` / `.BJSE` |
| report_type | string | 否 | 研报类型 | stock | 当前只支持 `stock` |
| download_url | string | 否 | 解析包地址 | — | 精确匹配 |
| page | integer | 否 | 页码 | 1 | 从 1 开始，默认 1 |
| page_size | integer | 否 | 每页条数 | 20 | 默认 20，最大 200 |

预览 / 下载模式：

| 参数名 | 类型 | 是否必填 | 描述 | 备注 |
|--------|------|----------|------|------|
| download_url | string | 是 | 列表返回的解析包地址 | 原样传回即可；服务端接受 `http` / `https` URL 或列表返回的相对路径 |
| output_dir | string | 否 | 下载目录 | 默认当前目录；必须在当前工作目录内 |

## 3. 响应说明

列表 `data` 为分页对象：`pageNum` / `pageSize` / `total` / `pages` / `records`。

`records` 元素：

| 字段名 | 类型 | 说明 |
|--------|------|------|
| report_id | string | 研报唯一标识，同时作为下载文件名 |
| report_title | string | 研报标题 |
| stock_name | string | 股票名称 |
| stock_code | string | 股票代码，带 `.SH` / `.SZ` / `.BJ` 后缀 |
| org_name | string | 研究机构名称 |
| report_type | string | 固定为 `stock` |
| rating_raw | string / null | 评级原文（如 `买入`），不做枚举归一 |
| rating_action | string / null | 评级变动原文（如 `首次`、`维持`） |
| publish_date | string | 披露日期 `YYYYMMDD` |
| pdf_url | string | 原始 PDF 地址 |
| download_url | string | 解析包地址，预览与下载的定位参数 |

预览 `data` 为单条对象：保留列表全部字段，另加 `snippet`（摘要原文，可空）、`content_preview`（正文前 1000 字，Markdown）、`package_size_bytes`、`asset_count`。

下载返回 `application/zip`，文件名为 `{report_id}.zip`，支持 `ETag` / `If-None-Match` 条件下载（命中返回 304）。

## 4. 调用方式

```bash
# 列表：某段时间的研报
python <RUN_PY> parsed-stock-reports --start-date 20261101 --end-date 20261203 --page 1 --page-size 5

# 列表：某只股票的研报
python <RUN_PY> parsed-stock-reports --start-date 20260101 --end-date 20261203 --stock-code 000661.SZ

# 预览：先拿到 download_url
python <RUN_PY> parsed-stock-reports --preview --download-url "http://host/report.zip"

# 下载 ZIP
python <RUN_PY> parsed-stock-reports --download --download-url "http://host/report.zip" --output-dir download
```

> `<RUN_PY>` 为主 `SKILL.md` 同级的 `run.py` 绝对路径。

## 5. 注意事项

- 日期严格使用 `YYYYMMDD`；`end_date` 不能早于 `start_date`，单次跨度不超过一年。
- 预览与下载必须使用列表返回的 `download_url` 原样定位，无需再传其他参数。
- 找不到记录或解析包时返回 404，响应体为 `{"error": "..."}`。
- 下载文件名取自 `download_url` 中的研报标识（路径倒数第三段）；无法识别时用 `report.zip`。
- 输出文件必须落在当前工作目录内。
- `--all` 输出聚合结构 `{"records": [...], "pages": N, "total": M}`。