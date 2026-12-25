#!/usr/bin/env python3
"""apify-data-mcp: a stdlib-only MCP server (stdio, JSON-RPC 2.0) whose tools run five pay-per-event Apify actors
(SEC 13D/13G, Form 4 insider clusters, 8-K events, Telegram channels, US building permits) and return the dataset rows.
You pay Apify's per-event price on YOUR Apify account: set APIFY_TOKEN. Nothing else is needed."""
from __future__ import annotations
import json, os, sys, urllib.error, urllib.parse, urllib.request

VERSION = "0.1.1"
OWNER = "johnveds15"
EMAIL_NOTE = "secContactEmail: your own contact email, required by the SEC's fair-access policy (sent only to sec.gov)."

def _sec(desc, extra=None):
    props = {"secContactEmail": {"type": "string", "description": EMAIL_NOTE},
             "lookbackDays": {"type": "integer", "minimum": 1, "maximum": 30, "description": "Days of EDGAR indices to sweep back from today."},
             "maxFilings": {"type": "integer", "minimum": 1, "maximum": 5000, "description": "Max filings parsed. This is the cost cap: each parsed filing is billed."},
             "maxItems": {"type": "integer", "minimum": 1, "maximum": 500, "default": 50, "description": "Max rows returned. Does not cap cost; use maxFilings for that."}}
    props.update(extra or {})
    return {"type": "object", "properties": props, "required": ["secContactEmail"]}

TOOLS = {
 "sec_13d_13g_stakes": {"actor": "sec-13d-13g-ownership-stakes",
   "description": "Who just crossed 5% of a US public company, and why. Call for activist (13D) or passive (13G) ownership stakes filed in the last N days. Returns one row per reporting person: percent, shares, voting power, issuer CUSIP/tickers, Item 4 purpose text, isActivist. Billed per filing parsed.",
   "schema": _sec("", {"schedules": {"type": "array", "items": {"type": "string", "enum": ["13D", "13G"]}, "description": "Empty = both."}})},
 "sec_form4_insider_clusters": {"actor": "sec-form4-insider-clusters",
   "description": "Stocks where 3+ distinct insiders bought in the same window, from SEC Form 4. Call for insider-buying signals. Each cluster has the 10b5-1 flag, officer titles, ten-percent-owner status and footnote text. Billed per filing parsed.",
   "schema": _sec("", {"windowDays": {"type": "integer", "description": "Rolling window in which insiders must all buy."}})},
 "sec_8k_material_events": {"actor": "sec-8k-material-events",
   "description": "Recent SEC 8-K filings with item codes (2.02 earnings, 5.02 officer change, 1.05 cyber, 4.02 restatement), typed exhibit links, severity score and tickers. Call to monitor material corporate events. Billed per filing parsed.",
   "schema": _sec("", {"tickers": {"type": "array", "items": {"type": "string"}, "description": "Only these tickers."}})},
 "telegram_channel_posts": {"actor": "telegram-channel-scraper",
   "description": "Read posts from public Telegram channels with no login: text, date, views, reactions, forwards, links, hashtags. Optional keyword search inside the channels. Billed per post delivered.",
   "schema": {"type": "object", "properties": {"channels": {"type": "array", "items": {"type": "string"}, "description": "Public channels, e.g. durov or https://t.me/durov."},
       "maxMessagesPerChannel": {"type": "integer", "default": 50}, "keywords": {"type": "array", "items": {"type": "string"}}}, "required": ["channels"]}},
 "us_building_permits": {"actor": "us-building-permit-leads",
   "description": "New US building permits (contractor leads) from NYC, Los Angeles, Chicago, San Francisco, Austin, Seattle, tagged by trade (roofing, solar, HVAC, pool, ADU). Billed per permit.",
   "schema": {"type": "object", "properties": {"cities": {"type": "array", "items": {"type": "string", "enum": ["nyc", "los-angeles", "chicago", "san-francisco", "austin", "seattle"]}},
       "lookbackDays": {"type": "integer", "minimum": 1, "maximum": 90}, "trades": {"type": "array", "items": {"type": "string"}},
       "maxItems": {"type": "integer", "minimum": 1, "default": 50, "description": "Max permits fetched. This is the cost cap: each permit is billed."}}, "required": ["cities"]}},
}

def run_actor(tool: str, args: dict, token: str, opener=urllib.request.urlopen) -> list:
    spec = TOOLS[tool]
    body = {k: v for k, v in args.items() if k != "maxItems"}
    limit = int(args.get("maxItems") or args.get("maxMessagesPerChannel") or 50)
    if tool == "us_building_permits":
        body["maxResults"] = limit  # billed per permit; the actor's own default is 1000
    q = urllib.parse.urlencode({"limit": limit, "format": "json"})
    url = f"https://api.apify.com/v2/acts/{OWNER}~{spec['actor']}/run-sync-get-dataset-items?{q}"
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json", "Authorization": f"Bearer {token}"})
    with opener(req, timeout=290) as r:
        return json.loads(r.read().decode())

def handle(msg: dict, token: str | None, opener=urllib.request.urlopen):
    m, i = msg.get("method"), msg.get("id")
    if i is None:
        return None
    def ok(res): return {"jsonrpc": "2.0", "id": i, "result": res}
    if m == "initialize":
        return ok({"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "apify-data-mcp", "version": VERSION}})
    if m == "ping":
        return ok({})
    if m == "tools/list":
        return ok({"tools": [{"name": n, "description": t["description"], "inputSchema": t["schema"]} for n, t in TOOLS.items()]})
    if m == "tools/call":
        p = msg.get("params", {}); name = p.get("name")
        if name not in TOOLS:
            return {"jsonrpc": "2.0", "id": i, "error": {"code": -32602, "message": f"unknown tool {name}"}}
        if not token:
            return ok({"isError": True, "content": [{"type": "text", "text": "APIFY_TOKEN is not set. Create a token at https://console.apify.com/settings/integrations and set it in the server's env."}]})
        try:
            rows = run_actor(name, p.get("arguments") or {}, token, opener)
            return ok({"content": [{"type": "text", "text": json.dumps(rows, ensure_ascii=False)}]})
        except urllib.error.HTTPError as e:
            return ok({"isError": True, "content": [{"type": "text", "text": f"Apify HTTP {e.code}: {e.read().decode()[:300]}"}]})
        except Exception as e:
            return ok({"isError": True, "content": [{"type": "text", "text": f"FAILED: {e}"}]})
    return {"jsonrpc": "2.0", "id": i, "error": {"code": -32601, "message": f"method not found: {m}"}}

def main():
    token = os.environ.get("APIFY_TOKEN")
    for line in sys.stdin:
        if not line.strip():
            continue
        r = handle(json.loads(line), token)
        if r is not None:
            sys.stdout.write(json.dumps(r) + "\n"); sys.stdout.flush()

if __name__ == "__main__":
    main()
