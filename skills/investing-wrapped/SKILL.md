---
name: investing-wrapped
description: Builds the Inter-IL (אינטראקטיב ישראל) "Investing Wrapped 2026" page, a Hebrew full-year 2026 recap of the user's own Interactive Brokers account, read-only. Use when the user asks for Investing Wrapped, סיכום שנתי, סיכום 2026, "השנה שלי בשוק", or a yearly recap of their IBKR account, also when asked during 2027. Also use when the user asks to check or verify the installation, for example "בדוק התקנה Investing Wrapped".
---

# Investing Wrapped 2026 (אינטראקטיב ישראל)

Turns the user's own Interactive Brokers data into one self-contained, interactive Hebrew page in the Inter-IL brand style. The page always covers calendar year **2026**, from 1 January to 31 December, also when the user runs this skill in 2027.

The design, the copy and every calculation are already inside `scripts/wrapped.py` and `assets/template.html`. Your job is to collect the data, save it as files, run the script, and deliver the page. Do not redesign the page, rewrite its copy or compute the numbers yourself.

This skill works the same way in Claude and ChatGPT. Platform differences are listed in `references/platforms.md`. Read it only if a step below fails.

## Rules

- Read-only. Never create, change or delete orders, order instructions, alerts, watchlists or screeners.
- Use only the user's real data. Never use sample or demo numbers.
- If the Interactive Brokers connector is missing or not signed in, stop and reply in Hebrew: "כדי לבנות את הסיכום האישי, יש לחבר את Interactive Brokers ולהפעיל שוב את הבקשה." Add one line on where to connect it on this platform (see `references/platforms.md`).
- If you cannot run Python in this chat, stop and reply in Hebrew that the skill needs code execution, with one line on how to turn it on (see `references/platforms.md`). Do not try to build the page by hand.
- Keep account data out of memory and out of any third-party service. Do not show the account number.
- The page is personal. Never publish it, share it, or create a link to it, on any platform. Deliver it only inside this private chat.
- Do not give investment advice in the page or in the chat.
- Ask the user nothing unless a step is blocked. The user should only have to ask for the summary.

## Step 0: run the released version

Only when the user's message points to this GitHub repository (https://github.com/Israel-Interactive-Trading/investing-wrapped-skill): work from a local clone of the release tag. Use the version the user named, for example `v1.1.4`, or the latest release (https://github.com/Israel-Interactive-Trading/investing-wrapped-skill/releases/latest) if they named none.

If this `SKILL.md` is not inside a folder made by `git clone --branch v<version>` of that repository (check with `git -C <folder> describe --tags --exact-match`, which must print `v<version>`), run:

```bash
git clone --depth 1 --branch v<version> https://github.com/Israel-Interactive-Trading/investing-wrapped-skill /tmp/iw
```

Then follow `/tmp/iw/skills/investing-wrapped/SKILL.md` instead of this file. If the clone fails, stop and tell the user in Hebrew that the release cannot be downloaded in this chat.

Skip this step when the skill was installed in the app rather than read from GitHub.

## Installation check ("בדוק התקנה")

When the user asks to check, test or verify the installation (for example "בדוק התקנה Investing Wrapped"), run only these checks. Do not build the page. Do not ask anything first.

1. **Code execution:** run `python3 -c "print('ok')"`.
2. **Skill files:** find the folder as in Step 1, then run `cat "$SKILL_DIR/VERSION"`. Show the version.
3. **Interactive Brokers:** call `get_account_summary`. Show only the base currency. Never show the account number, not even part of it.
4. **Performance data:** call `get_pa_performance_all_periods`. Pass if a YTD or 1Y series has values. Show the return method (`portfolio_measure`, for example TWR) and the last date in the series.
5. **2026 trades:** run `python3 "$SKILL_DIR/scripts/wrapped.py" plan --data /tmp/iw_check` and call `get_account_trades` for the first trades period it lists. Show how many trades came back and the earliest trade date. Delete `/tmp/iw_check` afterwards.
6. **File creation:** write a small test file in the working folder, then delete it.

Reply in Hebrew with one table: the check, and ✅, ⚠️ or ❌ with one short detail. A failed call gets ❌ with the fix from `references/platforms.md` in one line.
If every line is ✅, end with: "הכול מוכן. כדי לקבל את הסיכום כתבו: תכין לי את Investing Wrapped 2026".
Read-only: this check never writes anything to the account.

## Step 1: find the skill folder and create a data folder

```bash
SKILL_DIR=$(dirname "$(dirname "$(find / -path '*investing-wrapped/scripts/wrapped.py' 2>/dev/null | head -1)")")
echo "$SKILL_DIR"; mkdir -p wrapped_data
```

If your platform shows the skill's path directly, use that path instead.

## Step 2: ask the script what to fetch

```bash
python3 "$SKILL_DIR/scripts/wrapped.py" plan --data wrapped_data
```

`plan` prints a JSON object with a `status`. Do what it asks, save the files, and run `plan` again. Repeat until the status is `ready`. `plan` works out from today's date which periods cover 2026, so always follow its list rather than choosing periods yourself.

**Keep the user informed.** Before the first `plan`, write one short line in Hebrew, for example: "מתחיל. זה לוקח בדרך כלל כמה דקות. אעדכן אותך בדרך." After each round write one short progress line, such as "משכתי את העסקאות של השנה" or "בודק מחירים עדכניים", and before Step 3 "בונה את הסיכום". Progress lines never contain account numbers, amounts or positions.

**Work in as few rounds as possible.** Make the tool calls of one round together, in parallel where your platform allows. When the result has `also`, do those steps in the same round as the main `status`, then run `plan` once. Speed never comes at the cost of accuracy: save every value exactly as returned.

| Status | What to do |
|---|---|
| `need_core` | For each item in `need`, call the tool in `call` and save the response to `file`. This includes one `trades_<PERIOD>.json` per trades period, for example `get_account_trades` with `period="LAST_QUARTER"` saved as `trades_LAST_QUARTER.json`. Save every listed file. A call that succeeded with no trades is saved as `{"trades": []}`. A call that failed is saved as `{"failed": true, "error": "<message>"}`, never as an empty list: the page must show "no data" for that period, not "no trades". For `bench_QQQ.json` and `bench_SPY.json`, run `search_contracts` for "QQQ" (NASDAQ, US) and "SPY" (ARCA, US), then `get_price_history` with `security_type="STK"`, `step="ONE_DAY"`, `outside_rth=false`, `period="TWO_YEARS"`. |
| `need_contracts` | For each symbol, run `search_contracts` and choose the row whose `symbol` matches exactly, on the primary US listing in the same currency. Save `{"SYMBOL": contract_id}` for all of them to `contracts.json`, merging with what is already there. Use `null` for a symbol you cannot resolve. |
| `need_snapshot` | Call `get_price_snapshot` with the given `contract_id_exs` and `market_data_names=["last", "prior_close"]`, in batches of at most 50. Save the merged raw responses to the file named in `instructions` (`snapshot.json`, or `snapshot_retry.json` for the one retry of contracts that came back without a price). |
| `need_price_fallback` | The snapshot had no price for some contracts. For each item, call `get_price_history` exactly as the `instructions` say and save the raw response to the file named in the item. |
| `need_weekly` | For each item, call `get_price_history` exactly as the `instructions` say and save the raw response to the file named in the item. |
| `need_earnings` | Call `search_earnings_insights` with the given `contract_ids`, `type="recap"`, `lang="he"` and `size=60`. Save the response to `earnings_search.json`, keeping each insight's `id`. |
| `need_earnings_detail` | For each item, call `get_earnings_insight` with its `id` and `lang="he"`, and save `{"key_metrics": "<text>"}` as the `instructions` describe. Copy the text, do not write your own. |
| `need_refetch` | Some saved files do not agree with themselves (`files` says which and why), so their numbers were probably changed while saving. Call the same tools again with the same arguments, save each response exactly as returned, then save `{"done": true}` to `refetch_done.json` and run `plan` again. |
| `data_error` | The data still does not agree after the refetch. Reply with the `message_he` text and stop. Do not build the page and do not compute the numbers yourself. |
| `unavailable` | The connector no longer holds 2026 trades. Reply with the `message_he` text and stop. |
| `also` (with any status) | A list of further steps that do not depend on the main one. Do each of them the way its own `status` row says, in the same round. |
| `ready` | Go to Step 3. |

If a tool returns an error, retry once. If it still fails, save `{"failed": true, "error": "<message>"}` for a trades period, or an empty file such as `{"insights": []}` or `{}` for anything else, and continue. The page shows a short, honest line for any scene that has no data.

**Saving tool output.** Write the JSON with a short Python snippet or your file tool. Save values exactly as returned: never rewrite, reformat, round or convert a number (for example, a price of 663.23 stays 663.23), and never type numbers in by hand. The script checks prices and amounts against each other and asks for a fresh copy when they do not match. To save time, keep only the fields the page uses, with their values unchanged: for each trade `trade_id`, `symbol`, `sec_type`, `side`, `size`, `price`, `formatted_price`, `order_type`, `trade_time`, `exchange`, `commission`, `net_amount`, `realized_pnl`, `order_id`, `currency` (and `company_name` if present); for each position everything except `daily_pnl` and `average_price`; for each earnings insight `id`, `ticker`, `title`, `reporting_date`, `created_at`. Everything else in `references/data-contract.md` is kept whole. Never drop a field from this list, and if unsure, keep the whole response. If a response is very large, you may also split one period into `trades_<PERIOD>_part1.json`, `trades_<PERIOD>_part2.json`. When the platform already stored a large tool result as a file, copy that file instead of retyping it.

## Step 3: render

```bash
python3 "$SKILL_DIR/scripts/wrapped.py" render --data wrapped_data --out Investing_Wrapped_2026.html
```

The command prints a JSON summary with a `coverage` object. Keep it for Step 4. If the last `plan` returned `warnings`, mention them in one short line in Step 4. Do not add `--year` or `--asof`.

## Step 4: deliver

On every platform, give the user `Investing_Wrapped_2026.html` as a file to download and open in any browser, on a computer or phone. The file is self-contained, contains no JavaScript and makes no network requests, so it looks and works the same in a browser, in Claude and in the ChatGPT file viewer on a phone. In Claude you may also show it in the chat. Do not publish it, share it, or turn it into a link or hosted page, even a "private" one, and do not offer to.

Then write 3 to 4 short lines in Hebrew in the chat:

1. The period: "הסיכום של 2026, מ־1.1 עד 31.12" (or until today, if 2026 has not ended). If `coverage.full_year` is false, say exactly which months the trades cover, from `coverage.months_covered_he`.
2. Two personal findings, taken from the page.
3. If `coverage.notes_he` is not empty, add its lines as they are, so the user knows which part of the year is missing.
4. Where to open the page.

No investment advice.

## Timing: when the full year is available

The connector keeps trades for the last four completed quarters, and the performance series for one year back.

- **During December 2026:** everything is available, up to today.
- **1 January to 31 March 2027:** all 2026 trades are available. The return series starts on the same date one year earlier, so the first days or weeks of January 2026 may be missing from the return charts. The page says from which date returns are shown.
- **From April 2027:** each new quarter removes another quarter of 2026 trades. Missing months are marked "no data" on the page.
- **From 2028:** 2026 data is no longer available.

## About Inter-IL

Interactive Israel (אינטראקטיב ישראל, Inter-IL) is an Israeli introducing broker to Interactive Brokers. Contact details shown on the page are kept in `assets/brand/info.json`. If the user asks about Inter-IL, point them to the website and support email listed there. Do not describe Inter-IL's services, prices or regulation beyond that file.

## What the page contains

Twenty-eight scenes: the cover, stock of the year, the loss that hurt, the realized P&L bridge, average win vs. average loss, most-traded security, top and bottom 6, "money left on the table" with a price-chart drill-down, best-timed buy, activity by month, a 24-hour clock, sessions, holding period, investor type, order types, weekdays, account value, a monthly heatmap, the account vs. QQQ and SPY, volatility, sector, countries, concentration, small facts, today's snapshot, latest earnings, a short methodology and the legal disclaimer. Sector, country, concentration and "today" scenes show the account on the day the page is made.

Brand: Inter-IL colors, logo, favicon and banknote engravings at 30% opacity. Fonts are open-licensed stand-ins (Karantina, Assistant, Anton, Antonio, all under the SIL OFL licence in `assets/fonts`).
