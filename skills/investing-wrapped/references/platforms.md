# Platform notes

The skill follows the open Agent Skills format (a folder with `SKILL.md`, `scripts/`, `references/` and `assets/`), so the same package works in Claude and ChatGPT. Only three things differ between platforms: how tools are named, how to turn on code execution, and how the page is delivered.

## Tool names

The Interactive Brokers connector exposes the same tools everywhere, but a platform may add a prefix, for example `Interactive Brokers.get_account_trades` or `mcp__ibkr__get_account_trades`. Match on the part after the last separator: `get_account_summary`, `get_account_positions`, `get_pa_performance_all_periods`, `get_pa_allocation`, `get_account_trades`, `search_contracts`, `get_price_history`, `get_price_snapshot`, `search_earnings_insights`, `get_earnings_insight`.

Never call tools that write: order instructions, alerts, watchlists or screeners.

## Claude (claude.ai, desktop and mobile apps)

- **Connector:** Customize > Connectors, search for "Interactive Brokers", then Connect and sign in on the IBKR screen.
- **Install:** in the sidebar, Plugins > Add > Upload plugin, and choose `investing-wrapped.zip` or `investing-wrapped.skill`. In the older layout: Customize > Skills > + > Create skill > Upload a skill. Make sure the skill is turned on.
- **Code execution:** Settings > Capabilities > "Code execution and file creation" must be on (called "Create and edit files" in the newer settings layout).
- **Delivery:** attach the HTML file, and optionally show it in the chat. Never use Publish or Share: they can open access through a link.
- **Claude Code and other local agents:** the skill folder can live in `~/.claude/skills/investing-wrapped/`. The connector is added as a custom MCP server: `https://api.ibkr.com/v1/api/mcp-public`.

## ChatGPT

- **Connector:** in the apps (connectors) directory, search for "Interactive Brokers", connect and sign in on the IBKR screen.
- **Install:** upload the zip in the browser at chatgpt.com: Plugins > Skills > Add > Upload from your computer. In the desktop app, Add opens Skill Creator instead of an upload dialog. Run the skill where it was installed: skills installed on the web and in the desktop app may not be shared.
- **Code execution:** the skill runs `python3` in ChatGPT's sandbox. If Python is not available in the chat, ask the user to start a new chat with the skill selected (type `@` and pick it) and the Interactive Brokers app enabled.
- **Delivery:** attach `Investing_Wrapped_2026.html` as a downloadable file. Do not paste the HTML into the chat.
- **Large tool results:** results arrive in the chat rather than as files. Save them with a Python snippet. Keep only the fields in `data-contract.md` if a response is long.

## Any other MCP client

Perplexity, Cursor, Windsurf and other MCP clients can connect to `https://api.ibkr.com/v1/api/mcp-public`. If the client supports Agent Skills and can run Python 3.9 or later, the skill works unchanged. The script uses only the Python standard library.
