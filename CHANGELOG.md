# Changelog

## 1.1.3

- Data source: adds that the report does not replace the official account statements, and that the binding and accurate information is always in the Statements in the account management portal.
- Legal disclaimer: shown without the "הבהרה משפטית" heading (screen readers still announce it).

## 1.1.2

- Limits: two bullets, worded with legal (deposits, withdrawals and securities transfers; comparison with QQQ and SPY without dividends).
- Investor type: no "how we calculated" section.
- Volatility: counts trading days, and says so.
- Data source: the trading account is held at Interactive Brokers through and with the support of Inter-IL; the data is read through the official Interactive Brokers connector (MCP).
- Runs again on Python 3.9 to 3.11 (two lines of the page builder used quoting that only Python 3.12 accepts). The page itself is unchanged. The tests now run on Python 3.9 and 3.12 for every change.

## 1.1.1

- Earnings summaries: the chat copies the whole text and the page keeps whole sentences up to about 600 characters, so Claude and ChatGPT show the same text and no word is cut in the middle.

## 1.1.0

- `VERSION` file, so the install guide can tell whether the installed copy is the latest.
- Installation check: "בדוק התקנה Investing Wrapped" runs a short read-only check (code execution, connector, performance data, 2026 trades, file creation) and does not build the page.
- Install guide prompt for Claude and ChatGPT in `docs/INSTALL-PROMPT.md`.
- Wording reviewed with legal: data source, deposits and transfers, comparison without dividends; no estimated amount of money moved in or out.
- Link to the Inter-IL website (with campaign tags) on the cover, in the quick menu and on the "today" screen.

## 1.0.0 (draft)

- Full-year 2026 page also when run in 2027: the plan picks the connector periods that cover 2026 from the run date, rolls positions back to 31.12.2026 with later trades, and marks months without data instead of showing zero.
- Performance window chosen automatically (YTD during 2026, 1Y afterwards), with the start date shown on the page when the window starts after 1 January.
- One package for Claude and ChatGPT, with platform notes.
- Inter-IL contact details from `assets/brand/info.json`.
- Works without a system time-zone database. Tested on Python 3.9 to 3.13.
- End-to-end tests with a fake connector and a synthetic account.
- The page has no JavaScript: every chart is drawn in advance, and taps use plain HTML (open/close sections, pick a month, quick menu). It works the same on desktop, on phones and in chat apps' file viewers that block scripts. Charts you can explore by date with a slider underneath: swipe the date cards on a phone or drag the red bar on a computer, and a red line on the chart follows, a clock you can tap by hour, and a monthly grid you can tap by month.
- Quiet years: scenes for months, hours and weekdays show a short "שנה שקטה" message instead of empty charts.
