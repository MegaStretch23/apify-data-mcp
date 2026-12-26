# apify-data-mcp

A small MCP server (Python standard library only, stdio) that gives an AI agent five data tools. Each tool runs a pay-per-event Apify actor and returns the rows.

| tool | what it returns | actor |
|---|---|---|
| `sec_13d_13g_stakes` | who crossed 5% of a US public company: percent, shares, Item 4 purpose, activist flag | [sec-13d-13g-ownership-stakes](https://apify.com/johnveds15/sec-13d-13g-ownership-stakes?utm_source=github&utm_campaign=mcp) |
| `sec_form4_insider_clusters` | stocks where 3+ insiders bought in one window, 10b5-1 flag, titles | [sec-form4-insider-clusters](https://apify.com/johnveds15/sec-form4-insider-clusters?utm_source=github&utm_campaign=mcp) |
| `sec_8k_material_events` | 8-K filings with item codes, severity, exhibit links | [sec-8k-material-events](https://apify.com/johnveds15/sec-8k-material-events?utm_source=github&utm_campaign=mcp) |
| `telegram_channel_posts` | posts from public Telegram channels, no login | [telegram-channel-scraper](https://apify.com/johnveds15/telegram-channel-scraper?utm_source=github&utm_campaign=mcp) |
| `us_building_permits` | new permits in 6 US cities, tagged by trade | [us-building-permit-leads](https://apify.com/johnveds15/us-building-permit-leads?utm_source=github&utm_campaign=mcp) |

## Try it on Glama
[![MegaStretch23/apify-data-mcp MCP server](https://glama.ai/mcp/servers/MegaStretch23/apify-data-mcp/badges/score.svg)](https://glama.ai/mcp/servers/MegaStretch23/apify-data-mcp)

The [Glama listing](https://glama.ai/mcp/servers/MegaStretch23/apify-data-mcp) shows the server's tools and quality score. You can also try a server with [MCP Inspector](https://glama.ai/mcp/inspector).

## Cost
You pay Apify's per-event price on your own Apify account (for example Telegram posts are $0.002 each). Cost caps: `maxItems` on building permits (default 50), `maxMessagesPerChannel` on Telegram (default 50) and `maxFilings` on the SEC tools (each parsed filing is billed). Apify's free plan credit covers trial runs.

## Setup
1. Make an Apify API token: https://console.apify.com/settings/integrations
2. Add the server to your MCP client (Claude Desktop, Claude Code, Cursor...):

```json
{"mcpServers": {"apify-data": {"command": "python3", "args": ["/path/to/apify_data_mcp.py"], "env": {"APIFY_TOKEN": "your-token"}}}}
```

The SEC tools need `secContactEmail` (your own address; the SEC requires every automated client to identify itself).

## Example
Call `telegram_channel_posts` with `{"channels": ["telegram"], "maxMessagesPerChannel": 2}`. Real row from a run:

```json
{"channel": "telegram", "messageId": 460, "url": "https://t.me/telegram/460", "date": "2026-08-26T19:12:34+00:00", "views": 2680000, "text": "For all the info from today's update ..."}
```

Free sample datasets of the SEC and permit output: https://huggingface.co/JohnVeds15

## Tests
`python -m pytest` (9 tests, no network). MIT license.

## Apify Store examples

Open a saved example to see its input fields and filters before setting up the MCP server.

- [8-K cyber, restatement and delisting alerts](https://apify.com/johnveds15/sec-8k-material-events/examples/8k-cyber-restatement-delisting?utm_source=github&utm_medium=readme&utm_campaign=mcp-examples) shows how to narrow SEC 8-K filings to those event types.
- [Insider cluster buying from SEC Form 4](https://apify.com/johnveds15/sec-form4-insider-clusters/examples/insider-cluster-buying?utm_source=github&utm_medium=readme&utm_campaign=mcp-examples) shows how to look for groups of insiders buying shares.
- [Roofing permit leads in six US cities](https://apify.com/johnveds15/us-building-permit-leads/examples/roofing-permit-leads?utm_source=github&utm_medium=readme&utm_campaign=mcp-examples) shows how to filter building permits by trade.
