---
name: market-sentiment
description: 查询指定交易日的市场情绪汇总（market_sentiment，GET /api/v2/market/data/market-sentiment）。用户问某日涨停/跌停家数、最高连板高度、板位分布、2 板/3 板/最高板晋级率、炸板率、昨日涨停/连板/炸板股今日平均涨跌幅时使用。支持 --trade-date；单日一条记录。
---

# 市场情绪

接口：`GET /api/v2/market/data/market-sentiment`。在线文档：[《市场情绪》](https://market.ft.tech/gateway/doc/p/9g43i6ex)

## 1. 接口描述

| 项目 | 说明 |
|------|------|
| 接口名称 | 市场情绪（market_sentiment） |
| 外部接口 | `GET /api/v2/market/data/market-sentiment` |
| 请求方式 | GET |
| 适用场景 | 按交易日查看涨跌停家数、连板分布、晋级率、炸板率及昨日涨停股表现 |
| 数据范围 | 2024-01-02 起，按交易日查询 |
| 单次限量 | 单个交易日返回一行宽表，无分页 |

## 2. 请求参数

| 参数名 | 类型 | 是否必填 | 描述 | 取值示例 | 备注 |
|--------|------|----------|------|----------|------|
| trade_date | string | 是 | 交易日期 | 20261203 | `YYYYMMDD`；最早 `20240102`；缺失或格式非法返回参数错误 |

## 3. 响应说明

外层固定为 `code` / `message` / `data`；`data` 为单个交易日汇总对象，无数据时为 `null`。

`data` 对象：

| 字段名 | 类型 | 说明 |
|--------|------|------|
| trade_date | string | 交易日 `YYYY-MM-DD` |
| limit_up_count | integer | 涨停家数（非 ST 且收盘封单 > 0，含北交所） |
| limit_down_count | integer | 跌停家数（非 ST 且跌停封单 > 0） |
| max_boards | integer | 非北交所、非 ST 涨停股票的最高连板数 |
| board_1 ~ board_5 | integer | 1～5 板家数；`board_5` 为 5 板及以上 |
| board_4_plus | integer | 4 板及以上家数 = `board_4` + `board_5` |
| promo_rate_2 | number / null | 2 板晋级率 = 当日 2 板家数 / 上一交易日 1 板家数 |
| promo_rate_3 | number / null | 3 板晋级率 = 当日 3 板家数 / 上一交易日 2 板家数 |
| promo_rate_max | number / null | 最高板晋级率 = 当日 4 板及以上 / 上一交易日 3 板及以上 |
| break_rate | number / null | 炸板率 = 炸板家数 /（涨停家数 + 炸板家数） |
| prev_zt_perf | number / null | 昨日涨停股票今日平均涨跌幅，单位 % |
| prev_lb_perf | number / null | 昨日连板股票今日平均涨跌幅，单位 % |
| prev_break_perf | number / null | 昨日炸板股票今日平均涨跌幅，单位 % |

## 4. 调用方式

```bash
python <RUN_PY> market-sentiment --trade-date 20261203
```

> `<RUN_PY>` 为主 `SKILL.md` 同级的 `run.py` 绝对路径。

## 5. 注意事项

- 非交易日、未来日期、早于 2024-01-02 或当日数据尚未生成时，返回 `200` 且 `data` 为 `null`，不是报错，也不是「情绪为零」；命令行工具始终原样输出完整信封。
- 涨停/跌停家数统计口径含北交所；但 `max_boards` 只统计非北交所、非 ST 涨停股票。
- 北交所股票按实际连板数计入对应板位。
- 晋级率、炸板率为 0～1 小数，例如 `0.164384` 表示 16.4384%；缺少上一交易日基准或样本时为 `null`。
- `prev_zt_perf`、`prev_lb_perf`、`prev_break_perf` 为百分比单位，例如 `1.2562` 表示 1.2562%。