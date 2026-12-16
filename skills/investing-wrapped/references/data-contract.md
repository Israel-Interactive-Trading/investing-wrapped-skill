# Data contract for wrapped.py

Every file lives in the data folder passed with `--data`. Raw tool responses are accepted as they are. A response wrapped as `{"result": ...}`, or given as a JSON string, is unwrapped automatically. To keep large files small, you may keep only the fields listed below.

## summary.json

Response of `get_account_summary`. Fields used: `currency` and `net_liquidation`.

## positions.json

`{"positions": [...]}` from `get_account_positions`. Fields used for each item: `contract_description`, `contract_id`, `position`, `market_price`, `market_value`, `currency`, `unrealized_pnl` and `asset_class`.

## performance.json

Either the raw `get_pa_performance_all_periods` response, or this compact form. From the raw response the script picks the window with the most days in the target year: YTD while the year is running, 1Y after it has ended. The 1Y window is rolling, so a run in 2027 starts the series on the same date in 2026; the page then says from which date returns are shown.

```json
{"portfolio_measure": "TWR", "base_currency": "USD", "start_date": "20251231", "start_nav": 100000.0,
 "dates": ["20260101", "..."], "nav": [100120.5, "..."], "cps": [0.0012, "..."]}
```

`dates`, `nav` and `cps` are parallel arrays. `cps` holds cumulative returns as fractions.

## allocation.json

Raw `get_pa_allocation` with `type="ALL"`. Used: `allocations.SECTOR.long_positions.items[]` and `allocations.COUNTRY.long_positions.items[]`, with `id`, `name` and `nav` for each item. Cash items are ignored.

## trades_<PERIOD>.json

One file per `get_account_trades` period, named after the period exactly, for example `trades_LAST_QUARTER.json`. `plan` lists the periods to fetch. The file name tells the script which dates the file covers (UTC, relative to the run date), so a month with no trades can be told apart from a month with no data. If a file's trades fall outside the dates its name implies, the script trusts the trade dates instead. Duplicates across files are removed by `trade_id`. Each response is shaped `{"trades": [...]}`.

| Run date | Periods `plan` asks for |
|---|---|
| During 2026 | `YEAR_TO_DATE` |
| January to March 2027 | `FOUR_QUARTERS_AGO`, `THREE_QUARTERS_AGO`, `TWO_QUARTERS_AGO`, `LAST_QUARTER` (Q1 to Q4 2026), `YEAR_TO_DATE` (2027) |
| April to December 2027 | the quarters that still fall in 2026, and `YEAR_TO_DATE` (2027). Early 2026 quarters are no longer available. |
| 2028 or later | none: `plan` returns `unavailable` |

Trades after 2026 are never counted in the page. They are only used to roll today's positions back to 31 December 2026. Fields used for each trade: `trade_id`, `symbol`, `company_name`, `sec_type`, `side`, `size`, `price`, `formatted_price` (for the consistency check), `order_type`, `trade_time` (ISO, UTC), `exchange`, `commission`, `net_amount`, `realized_pnl`, `order_id` and `currency`.

## bench_QQQ.json, bench_SPY.json

Daily `get_price_history` responses. Used: `time[]` and `close[]`.

## contracts.json

Written by you: `{"SYMBOL": contract_id_or_null}` for the symbols that `plan` lists.

## snapshot.json

Raw batch `get_price_snapshot` response, keyed by `"<conid>@SMART"`, with `last.price` and `last.ts` in each entry.

## weekly_<SYMBOL>.json

Weekly `get_price_history` response with `include_corporate_actions=true`. Used: `time[]`, `close[]` and `corp_actions[]`. Splits adjust the sale quantity and price in the scenarios.

## earnings_search.json, earnings_<TICKER>.json

The `search_earnings_insights` response, `{"insights": [...]}`, with `ticker`, `title`, `reporting_date` and `created_at`. Optionally, `earnings_<TICKER>.json` holds `{"key_metrics": "..."}` from `get_earnings_insight`.

## Definitions the script applies

- **Order:** a unique `order_id` among executed rows. Rows with a `CRS:` trade id, zero-price option rows, and `OTHER` rows without an exchange are system events (expiries, assignments). They count in realized P&L but not as orders.
- **Realized P&L:** the sum of reported `realized_pnl`, with commissions already included.
- **Year-end position:** today's position minus the net trades made after the year ended.
- **Holding period:** FIFO on long stock lots. Opening inventory equals the year-end position minus the year's net trades, and it is sold before the year's purchases. Only sales inside the year count.
- **Best-timed buy:** a lot bought during the year that is still held today, compared to today's price.
- **Scenarios:** only long sales of symbols not held at the end of the year, compared to the last snapshot price and adjusted for splits. The gap is hypothetical.
- **Months without data:** months that no trade file covers are marked as "no data" on the page, not as zero activity, and are left out of the averages.
- **Returns:** TWR chaining, `R = (1 + cps_b) / (1 + cps_a) - 1`. The estimated net flow `Σ [NAV_t − NAV_(t−1) × (1 + r_t)]` is used only to decide whether the page mentions that money or securities moved in or out; the amount itself is never shown (it also catches transfers of securities, which are not deposits).
- **Benchmarks:** shown only for USD accounts with a TWR series. They compare the price change of QQQ and SPY from the same base date. Volatility uses the sample standard deviation × √252, and beta is Cov/Var against QQQ.
