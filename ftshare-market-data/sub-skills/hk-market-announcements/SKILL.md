---
name: hk-market-announcements
description: 查询港股全量公告列表（hk_market_announcements，GET /api/v2/market/data/announcements/hk-market-announcements）。用户问港股公告、某只港股最近发了什么公告、按公告分类或标题关键词查港股公告、要港交所原文链接时使用。支持 --keyword、--category、--stock-code、--start-date/--end-date、分页与 --all。
---

# 港股公告列表

接口：`GET /api/v2/market/data/announcements/hk-market-announcements`。在线文档：[《港股公告列表》](https://market.ft.tech/gateway/doc/p/tisql7mv)

## 1. 接口描述

| 项目 | 说明 |
|------|------|
| 接口名称 | 港股公告列表（hk_market_announcements） |
| 外部接口 | `GET /api/v2/market/data/announcements/hk-market-announcements` |
| 请求方式 | GET |
| 适用场景 | 按标题关键词、港交所分类、股票代码、公告日期筛选港股全量公告 |
| 数据范围 | 港交所公告，2007-06-25 起 |
| 单次限量 | 分页，`page_size` 默认 20、最大 500 |

## 2. 请求参数

| 参数名 | 类型 | 是否必填 | 描述 | 取值示例 | 备注 |
|--------|------|----------|------|----------|------|
| keyword | string | 否 | 标题关键词 | 业绩 | 只匹配简体标题，最长 60 字符 |
| category | string | 否 | 港交所分类，逗号多选 | 年报,ESG报告 | 支持 5 位分类码、完整简体名或短别名，最多 20 个；精确匹配，不做包含搜索 |
| stock_code | string | 否 | 港股主代码 | 00700.HK | 支持裸码（`00700`）、`.HK`、`.XHKG`、`HK:` 前缀 |
| start_date | string | 否 | 公告日期起点 | 20260101 | `YYYYMMDD`；单独提供时查询该单日 |
| end_date | string | 否 | 公告日期终点 | 20261231 | `YYYYMMDD`；不能单独提供，须与 `start_date` 成对使用 |
| page | integer | 否 | 页码 | 1 | 从 1 开始，默认 1 |
| page_size | integer | 否 | 每页条数 | 20 | 默认 20，最大 500 |

## 3. 响应说明

外层固定为 `code` / `message` / `data`；`data` 为分页对象：`pageNum` / `pageSize` / `total` / `pages` / `records`。

`records` 元素：

| 字段名 | 类型 | 说明 |
|--------|------|------|
| stock_code | string | 港股主代码，带 `.HK` |
| stock_name | string | 股票简称（简体） |
| announcement_title | string | 公告标题（简体） |
| announcement_time | string | 公告时间 `YYYY-MM-DD HH:MM:SS`，东八区 |
| categories | array | 港交所分类简体名称，一级在前、二级在后 |
| source_url | string / null | 港交所原文链接 |
| file_type | string / null | 文件类型，如 `PDF` |
| file_size | string / null | 文件大小，如 `940KB` |

## 4. 调用方式

```bash
# 某只港股最近公告
python <RUN_PY> hk-market-announcements --stock-code 00700.HK --page 1 --page-size 5

# 按日期范围查询
python <RUN_PY> hk-market-announcements --start-date 20260101 --end-date 20261231 --page 1 --page-size 5

# 按分类和关键词查询
python <RUN_PY> hk-market-announcements --category 年报 --keyword 报告 --page 1 --page-size 5

# 自动翻页取全量
python <RUN_PY> hk-market-announcements --stock-code 00700.HK --all
```

> `<RUN_PY>` 为主 `SKILL.md` 同级的 `run.py` 绝对路径。

## 5. 注意事项

- 不带 `stock_code` 时：不传日期默认近 1 年，显式日期跨度最长 1 年；带 `stock_code` 时不传日期查全部历史，显式日期不限跨度。
- 只传 `start_date` 为单日查询；只传 `end_date`、`end_date` 早于 `start_date` 均返回 400。
- `category` 只做精确匹配；短别名仅用于请求，响应中 `categories` 始终为分类简体名称。
- 无数据返回 200 和空 `records`；缺少原文文件时仍返回公告信息，`source_url` 是否可访问以港交所为准。
- `--all` 输出聚合结构 `{"records": [...], "pages": N, "total": M}`。