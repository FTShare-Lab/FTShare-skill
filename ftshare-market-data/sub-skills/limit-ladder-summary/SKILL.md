---
name: limit-ladder-summary
description: 查询日期范围内每个已发布交易日的连板天梯汇总（limit_ladder_summary，GET /api/v2/market/data/limit-ladder/summary）。用户问某段时间的涨停家数、炸板率、最高板、各板位分布、一二三板晋级率、昨日涨停股今日表现时使用。支持 --start-date、--end-date；不分页。
---

# 连板天梯汇总

接口：`GET /api/v2/market/data/limit-ladder/summary`。在线文档：[《连板天梯汇总》](https://market.ft.tech/gateway/doc/p/cefvvhkh)

## 1. 接口描述

| 项目 | 说明 |
|------|------|
| 接口名称 | 连板天梯汇总（limit_ladder_summary） |
| 外部接口 | `GET /api/v2/market/data/limit-ladder/summary` |
| 请求方式 | GET |
| 适用场景 | 按日期区间查看每日收盘封板数、炸板率、板位分布、最高板与晋级率、昨日涨停/高板股票今日表现 |
| 数据范围 | 沪深 A 股日度汇总，2024-01-02 起，每日 23:00 更新，按交易日升序返回 |
| 单次限量 | 不分页，一次返回区间内全部已发布交易日；建议区间不超过 366 个自然日 |

## 2. 请求参数

| 参数名 | 类型 | 是否必填 | 描述 | 取值示例 | 备注 |
|--------|------|----------|------|----------|------|
| start_date | string | 是 | 起始交易日期 | 20261119 | `YYYYMMDD`，兼容 `YYYY-MM-DD`；不得早于 `20240102` |
| end_date | string | 是 | 结束交易日期 | 20261125 | `YYYYMMDD`，兼容 `YYYY-MM-DD`；不得早于 `start_date`、不得晚于当前日期 |

## 3. 响应说明

外层固定为 `code` / `message` / `data`；`data` 为按交易日升序排列的汇总对象数组。

`data[]` 元素：

| 字段名 | 类型 | 说明 |
|--------|------|------|
| trade_date | integer | 交易日 `YYYYMMDD` |
| batch_id | string | 已发布批次标识，仅用于追溯 |
| version | string | 计算/发布时间（ISO 8601），不是行情时间 |
| limit_up_count | integer | 收盘封板股票数 |
| broken_count | integer | 收盘炸板股票数 |
| break_rate | number / null | 炸板率 = broken / (limit_up + broken)，比例单位（0～1） |
| board_counts | array | 封板股票的板位分布 `[{boards, count}]`；`boards=5` 表示 5 板及以上 |
| max_board | integer | 实际最高板数，不截断；无封板为 0 |
| max_board_stock_codes | array | 达到最高板的股票代码 |
| promotions | array | 昨日各板位晋级统计 `[{from_boards, base, promoted, excluded}]` |
| promotion_rate_2 | number / null | 1 板晋级 2 板比例，比例单位 |
| promotion_rate_3 | number / null | 2 板晋级 3 板比例，比例单位 |
| max_board_promotion | number / null | 昨日最高板继续晋级比例 |
| prev_limit_up_perf | number / null | 昨日封板股票今日涨跌幅等权均值，百分比单位 |
| prev_board_perf | number / null | 昨日 2 板及以上股票今日涨跌幅等权均值，百分比单位 |
| prev_base_missing | boolean / null | 缺少上一有效交易日完整基准时为 `true` |

## 4. 调用方式

```bash
# 查询最近一周的连板天梯汇总
python <RUN_PY> limit-ladder-summary --start-date 20261119 --end-date 20261125
```

> `<RUN_PY>` 为主 `SKILL.md` 同级的 `run.py` 绝对路径。

## 5. 注意事项

- 只返回已发布汇总的交易日；区间内未生成或未发布的日期不返回记录，也不补空对象；整个区间无已发布汇总时返回 404。
- 调用方通过某交易日是否存在记录区分「没有结果」和「指标为 0」。
- `break_rate`、晋级率为 0～1 比例；`prev_limit_up_perf`、`prev_board_perf` 为百分比。
- `promotions[].base` 是今日仍有行情、可参与晋级的昨日该板位股票数；`excluded` 单独计数且不进入分母。
- 缺少上一有效交易日完整明细基准时，晋级率与昨日表现字段为 `null` 且 `prev_base_missing=true`，不得把缺失展示为 0。
- 查询区间不宜过大，建议不超过 366 个自然日。