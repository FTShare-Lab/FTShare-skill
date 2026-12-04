---
name: limit-ladder-daily
description: 查询指定交易日的 A 股连板天梯明细（limit_ladder_daily，GET /api/v2/market/data/limit-ladder/daily）。用户问某日涨停梯队、连板股名单、封板/炸板明细、最高板股票、连板数排序、封单金额时使用。支持 --trade-date、--stock-code、--status、--include-st、--include-new、--sort、分页与 --all。
---

# 连板天梯明细

接口：`GET /api/v2/market/data/limit-ladder/daily`。在线文档：[《连板天梯明细》](https://market.ft.tech/gateway/doc/p/a1ewki79)

## 1. 接口描述

| 项目 | 说明 |
|------|------|
| 接口名称 | 连板天梯明细（limit_ladder_daily） |
| 外部接口 | `GET /api/v2/market/data/limit-ladder/daily` |
| 请求方式 | GET |
| 适用场景 | 查询某交易日每只股票的封板状态、连板数、近 20 日涨停天数、盘口与封单信息 |
| 数据范围 | 沪深 A 股日度快照，2024-01-02 起，每日 23:00 更新 |
| 单次限量 | 分页，`page_size` 默认 50、最大 200 |

## 2. 请求参数

| 参数名 | 类型 | 是否必填 | 描述 | 取值示例 | 备注 |
|--------|------|----------|------|----------|------|
| trade_date | string | 是 | 交易日期 | 20261125 | `YYYYMMDD`，兼容 `YYYY-MM-DD`；不得早于 `20240102`、不得晚于当前日期 |
| stock_code | string | 否 | 股票代码 | 002579.SZ | 六位代码可省略后缀；传入后只返回该股票 |
| status | string | 否 | 状态筛选 | limit_up | `limit_up` 收盘封板 / `broken` 炸板 / `normal` 未触板；不传返回三态全量 |
| include_st | boolean | 否 | 是否包含 ST | false | 默认 `true`；传 `false` 剔除 `st=true` 的记录 |
| include_new | boolean | 否 | 是否包含新股 | false | 默认 `true`；传 `false` 剔除 `is_new=true` 的记录 |
| sort | string | 否 | 排序方式 | boards_desc | `boards_desc` 连板数降序（默认）/ `seal_amount_desc` 封板金额降序 / `stock_code_asc` 代码升序 |
| page | integer | 否 | 页码 | 1 | 从 1 开始，默认 1 |
| page_size | integer | 否 | 每页条数 | 50 | 默认 50，范围 1～200 |

## 3. 响应说明

外层固定为 `code` / `message` / `data`。`data` 为分页对象：`pageNum` / `pageSize` / `total` / `pages` / `records`。

`records` 元素：

| 字段名 | 类型 | 说明 |
|--------|------|------|
| trade_date | integer | 交易日 `YYYYMMDD` |
| stock_code | string | 股票代码，带 `.SH` / `.SZ` 后缀 |
| stock_name | string / null | 股票简称 |
| board | string / null | 上市板块（主板 / 创业板 / 科创板） |
| status | string | `limit_up` / `broken` / `normal` |
| boards | integer | 连续收盘涨停板数；非 `limit_up` 为 0 |
| limit_up_days_20 | integer | 近 20 个有效交易日收盘涨停天数 |
| close / prev_close / limit_up_price | string / null | 价格字段，4 位小数十进制字符串 |
| change_rate | number / null | 涨跌幅，百分比单位 |
| turnover | string / null | 成交额，单位千元 |
| volume | integer / null | 成交量，单位手 |
| turnover_rate | number / null | 换手率，百分比单位 |
| tradable_a_market_cap | string / null | 流通 A 股市值，单位元 |
| first_limit_up_time / last_limit_up_time | string / null | 首次 / 最后一次进入涨停时间 `HH:mm:ss` |
| limit_up_enter_count | integer | 盘中进入涨停次数 |
| limit_up_break_count | integer | 盘中开板次数 |
| limit_up_seal_value | string / null | 封板金额，单位元 |
| seal_ratio | number / null | 封单金额占流通市值比例 |
| industry_sector | string / null | 行业名称 |
| st / is_new | boolean | 是否 ST / 是否新股 |
| listing_date | integer / null | 上市日期 `YYYYMMDD` |
| listing_days / suspended_days | integer | 上市交易日数 / 连续停牌天数 |
| stale | boolean | 连板回溯窗口不足或停牌间隔过长时为 `true` |

## 4. 调用方式

```bash
# 查询某日收盘封板股票
python <RUN_PY> limit-ladder-daily --trade-date 20261125 --status limit_up

# 查询单只股票当日状态
python <RUN_PY> limit-ladder-daily --trade-date 20261125 --stock-code 002579.SZ

# 排除 ST，按封板金额降序
python <RUN_PY> limit-ladder-daily --trade-date 20261125 --include-st false --sort seal_amount_desc

# 自动翻页取全量
python <RUN_PY> limit-ladder-daily --trade-date 20261125 --all
```

> `<RUN_PY>` 为主 `SKILL.md` 同级的 `run.py` 绝对路径。

## 5. 注意事项

- 只有已发布汇总（`limit_ladder_summary`）的交易日可查询；无已发布汇总返回 404，非交易日同样 404。遇到 404 应改用 `limit-ladder-summary` 确认该日是否已发布。
- `status` 按收盘是否封板判定：`limit_up` 不要求盘中曾进入涨停；`broken` 为盘中进入涨停但收盘未封板。
- `boards` 为连续收盘涨停的有效交易日数，停牌日跳过、不断板；仅 `limit_up` 有意义。
- 只返回当日有行情的沪深 A 股，停牌与退市股票没有记录，不含北交所。
- `seal_amount_desc` 排序时封板金额为 `null` 的记录排在最后。
- `--all` 输出聚合结构 `{"records": [...], "pages": N, "total": M}`，不再保留逐页信封。