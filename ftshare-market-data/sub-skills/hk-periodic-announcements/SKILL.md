---
name: hk-periodic-announcements
description: 查询港股定期公告列表，覆盖年报、中期/半年度报告与季报（hk_periodic_announcements，GET /api/v2/market/data/announcements/hk-periodic-announcements）。用户问某只港股的年报/中期报告/季报、要定期报告原文链接时使用。支持 --report-type、--keyword、--stock-code、--start-date/--end-date、分页与 --all。
---

# 港股定期公告列表

接口：`GET /api/v2/market/data/announcements/hk-periodic-announcements`。在线文档：[《港股定期公告列表》](https://market.ft.tech/gateway/doc/p/cek5eg8i)

## 1. 接口描述

| 项目 | 说明 |
|------|------|
| 接口名称 | 港股定期公告列表（hk_periodic_announcements） |
| 外部接口 | `GET /api/v2/market/data/announcements/hk-periodic-announcements` |
| 请求方式 | GET |
| 适用场景 | 查询港股年报、中期/半年度报告、季度报告，可按股票、报告类型、关键词、日期筛选 |
| 数据范围 | 港交所定期公告，2013-01-02 起 |
| 单次限量 | 分页，`page_size` 默认 20、最大 500 |

## 2. 请求参数

| 参数名 | 类型 | 是否必填 | 描述 | 取值示例 | 备注 |
|--------|------|----------|------|----------|------|
| keyword | string | 否 | 标题关键词 | 中期报告 | 只匹配简体标题，最长 60 字符 |
| report_type | string | 否 | 报告类型 | semi_annual | `annual` 年报 / `semi_annual` 中期报告 / `quarterly` 季报；不传为三类全部 |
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
| report_type | string | `annual` / `semi_annual` / `quarterly` |
| announcement_title | string | 公告标题（简体） |
| announcement_time | string | 公告时间 `YYYY-MM-DD HH:MM:SS`，东八区 |
| categories | array | 港交所分类简体名称，一级在前、二级在后 |
| source_url | string / null | 港交所原文链接 |
| file_type | string / null | 文件类型，如 `PDF` |
| file_size | string / null | 文件大小，如 `5MB` |

## 4. 调用方式

```bash
# 某只港股的全部中期报告
python <RUN_PY> hk-periodic-announcements --stock-code 00700.HK --report-type semi_annual --page 1 --page-size 5

# 近一年全部定期公告
python <RUN_PY> hk-periodic-announcements --start-date 20260101 --end-date 20261231 --page 1 --page-size 5

# 近一年全部年报
python <RUN_PY> hk-periodic-announcements --report-type annual --start-date 20260101 --end-date 20261231

# 自动翻页取全量
python <RUN_PY> hk-periodic-announcements --stock-code 00700.HK --report-type semi_annual --all
```

> `<RUN_PY>` 为主 `SKILL.md` 同级的 `run.py` 绝对路径。

## 5. 注意事项

- 指定 `report_type` 时，响应记录的 `report_type` 等于请求值；不传时，同一公告涉及多个报告类型按 `annual > semi_annual > quarterly` 取第一个。
- 不带 `stock_code` 时：不传日期默认近 1 年，显式日期跨度最长 1 年；带 `stock_code` 时不传日期查全部历史，显式日期不限跨度。
- 只传 `start_date` 为单日查询；只传 `end_date`、`end_date` 早于 `start_date`、未知 `report_type` 均返回 400。
- 无数据返回 200 和空 `records`。
- `--all` 输出聚合结构 `{"records": [...], "pages": N, "total": M}`。